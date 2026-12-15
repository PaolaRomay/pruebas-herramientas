"""Paso 6c de f02b · Corregir la salida sintética con las restricciones de negocio DECLARADAS.

MOSTLY AI no aprende las reglas entre fechas ni entre tablas (f02: 210 a 20 833 violaciones). Este paso supone que el
usuario le declara al sistema sus reglas de negocio, como declara la ley o la entidad principal, y que cada regla
trae cómo se corrige. Las de acá son las mismas reglas que mide la validación (son las reglas del negocio, no un
atajo para pasar el chequeo): la pregunta es cuánto cuesta en utilidad y en privacidad hacerlas cumplir.

Correcciones (en este orden, por base):
  - categorías «_RARE_» (MOSTLY AI reemplaza así las categorías poco frecuentes): se sortean entre los demás valores
    de la misma columna, con su frecuencia;
  - fechas invertidas en la misma fila (fin < inicio): se intercambian;
  - fecha hija fuera del intervalo del padre (receta antes de su consulta, UCI fuera de la internación, observación
    fuera de su encuentro): se lleva dentro, conservando la duración cuando la hay;
  - datos derivados (código postal desde el departamento / provincia, localidad igual a su región generalizada,
    marca de muerte en el hospital, día de muerte, estadía en UCI): se recalculan desde el dato del que dependen;
  - nacimiento después de la primera consulta / encuentro: el nacimiento se adelanta a esa fecha;
  - edad < 18 en una base de adultos: se sube la edad ancla lo justo;
  - diagnóstico imposible (de mujer en hombre, embarazo fuera de 15–45 años): se borra la fila (es una hoja: no rompe
    la integridad).
Trabaja sobre una copia de la base sintética de otro flujo (parámetro «de»), para no volver a sintetizar.
Salida: corregir.json (filas corregidas por regla).
"""
import time

import numpy as np
import pandas as pd

from . import comun
from .sintetizar import cargar
from .validar import definiciones

DIA = pd.Timedelta(days=1)


# ------------------------------------------------------------------ lectura y escritura

def es_texto(serie):
    return serie.dtype == object or pd.api.types.is_string_dtype(serie)


def leer(ctx, tablas):
    eng = comun.motor(ctx.db_anon, comun.PUERTO_ANON)
    d, formatos = {}, {}
    with eng.connect() as c:
        for t, (esq, pk, fks, cols, filtro) in tablas.items():
            df = pd.read_sql(f"select {', '.join(cols)} from {esq}.{t}", c)
            tipos = dict(c.exec_driver_sql("select column_name, data_type from information_schema.columns "
                                           f"where table_schema = '{esq}' and table_name = '{t}'").fetchall())
            for col in df.columns:   # fecha en la base, aunque venga toda vacía
                if tipos.get(col, "").startswith(("date", "timestamp")):
                    df[col] = pd.to_datetime(df[col])
            for col in df.columns:   # fechas guardadas como texto -> fecha (y se recuerda el formato)
                v = df[col].dropna()
                if es_texto(df[col]) and len(v) and v.astype(str).str.match(r"^\d{4}-\d{2}-\d{2}").all():
                    formatos[(t, col)] = "%Y-%m-%d" if v.astype(str).str.len().max() == 10 else "%Y-%m-%d %H:%M:%S"
                    df[col] = pd.to_datetime(df[col].replace("", None), utc=True).dt.tz_localize(None)
            d[t] = df
    return d, formatos


def reescribir(ctx, tablas, d, cambiadas, formatos):
    sub = {t: tablas[t] for t in cambiadas}
    comun.psql_anon(ctx.db_anon, "\n".join(f"truncate {tablas[t][0]}.{t};" for t in cambiadas))
    for t in cambiadas:
        for col in d[t].columns:
            if pd.api.types.is_datetime64_any_dtype(d[t][col]) and (t, col) not in formatos:
                formatos[(t, col)] = "%Y-%m-%d %H:%M:%S"
    cargar(ctx, sub, {t: d[t] for t in cambiadas}, formatos, renumerar=False)


# ------------------------------------------------------------------ correcciones genéricas

def raras(d, n):
    rng = np.random.default_rng(1)
    for t, df in d.items():
        for c in df.columns:
            if es_texto(df[c]):
                m = df[c] == "_RARE_"
                if m.any():
                    resto = df.loc[~m & df[c].notna(), c]
                    if len(resto):
                        df.loc[m, c] = rng.choice(resto.to_numpy(dtype=object), m.sum())
                    n[f"{t}.{c}: categoría _RARE_ sorteada"] = int(m.sum())


def intercambiar(df, ini, fin, n, nombre):
    m = df[fin].notna() & df[ini].notna() & (df[fin] < df[ini])
    df.loc[m, [ini, fin]] = df.loc[m, [fin, ini]].to_numpy()
    n[nombre] = int(m.sum())


# ------------------------------------------------------------------ por base

def clinica(ctx, d, n):
    D = comun.modulo("pruebas/espanol/_bases/datos_pais.py")
    C = comun.modulo("pruebas/espanol/_bases/conjuntos_es.py")
    pais = ctx.perfil["pais"]
    reg = C.REGION[pais]
    p, c, dx, r = d["paciente"], d["consulta"], d["diagnostico"], d["receta"]
    raras(d, n)
    # localidad generalizada a su región (como en el posproceso) y código postal con el prefijo de la región
    gen = any(x["columna"] == "localidad" and "generalizada" in x["clase"] for x in comun.leer_csv(ctx.ruta("reglas.csv")))
    if gen:
        m = p.localidad != p[reg]
        p.loc[m, "localidad"] = p.loc[m, reg]
        n["localidad = su región generalizada"] = int(m.sum())
    pref = {k: v[2] for k, v in (D.DEPARTAMENTOS_UY if pais == "uy" else D.PROVINCIAS_ES).items()}
    cp = p.codigo_postal.astype(str)
    esperado = p[reg].map(pref)
    m = esperado.notna() & p.codigo_postal.notna() & ~pd.Series([a.startswith(b) if isinstance(b, str) else True
                                                                for a, b in zip(cp, esperado)], index=p.index)
    p.loc[m, "codigo_postal"] = [b + a[len(b):] for a, b in zip(cp[m], esperado[m])]
    n["código postal con el prefijo de su región"] = int(m.sum())
    # recetas: fin >= inicio; inicio desde el día de su consulta (corriendo también el fin)
    intercambiar(r, "fecha_inicio", "fecha_fin", n, "receta: fin < inicio (intercambiadas)")
    dia = r.id_consulta.map(c.set_index("id_consulta").fecha_hora.dt.normalize())
    m = dia.notna() & (r.fecha_inicio < dia)
    corr = (dia - r.fecha_inicio).where(m)
    r.loc[m, "fecha_inicio"] = r.loc[m, "fecha_inicio"] + corr[m]
    r.loc[m, "fecha_fin"] = r.loc[m, "fecha_fin"] + corr[m]
    n["receta antes de su consulta (corrida)"] = int(m.sum())
    # nacimiento no posterior a la primera consulta
    primera = c.groupby("paciente_id").fecha_hora.min().dt.normalize()
    pr = p.id_paciente.map(primera)
    m = pr.notna() & (p.fecha_nacimiento > pr)
    p.loc[m, "fecha_nacimiento"] = pr[m]
    n["nacimiento después de la primera consulta (adelantado)"] = int(m.sum())
    # diagnósticos imposibles: se borran
    z = dx.merge(c[["id_consulta", "paciente_id", "fecha_hora"]], left_on="consulta_id", right_on="id_consulta",
                 how="left").merge(p[["id_paciente", "sexo", "fecha_nacimiento"]], left_on="paciente_id",
                                   right_on="id_paciente", how="left")
    sexo = ((z.sexo == "M") & z.codigo_cie10.isin(D.SOLO_MUJERES)) | ((z.sexo == "F") & z.codigo_cie10.isin(D.SOLO_HOMBRES))
    edad = (z.fecha_hora - z.fecha_nacimiento).dt.days / 365.25
    emb = z.codigo_cie10.isin(D.EMBARAZO) & ~edad.between(15, 45)
    n["diagnóstico del otro sexo (borrado)"] = int(sexo.sum())
    n["embarazo fuera de 15–45 años (borrado)"] = int((emb & ~sexo).sum())
    d["diagnostico"] = dx[~(sexo | emb).to_numpy()].reset_index(drop=True)
    return ["paciente", "receta", "diagnostico"]


def mimic(ctx, d, n):
    p, a, i = d["patients"], d["admissions"], d["icustays"]
    raras(d, n)
    intercambiar(a, "admittime", "dischtime", n, "internación: alta < ingreso (intercambiadas)")
    intercambiar(a, "edregtime", "edouttime", n, "emergencia: salida < registro (intercambiadas)")
    m = a.deathtime.notna() & ((a.deathtime < a.admittime) | (a.deathtime > a.dischtime))
    a.loc[m, "deathtime"] = a.loc[m, "deathtime"].clip(a.loc[m, "admittime"], a.loc[m, "dischtime"])
    n["muerte fuera de la internación (llevada dentro)"] = int(m.sum())
    # una sola muerte por paciente (la última) y dod = día de esa muerte
    ult = a[a.deathtime.notna()].sort_values("deathtime").groupby("subject_id").tail(1).index
    m = a.deathtime.notna() & ~a.index.isin(ult)
    a.loc[m, "deathtime"] = pd.NaT
    n["muertes de más del mismo paciente (borradas)"] = int(m.sum())
    flag = a.deathtime.notna().astype(int)
    n["hospital_expire_flag = hay muerte (recalculado)"] = int((a.hospital_expire_flag != flag).sum())
    a["hospital_expire_flag"] = flag
    dia = a[a.deathtime.notna()].set_index("subject_id").deathtime.dt.normalize()
    nuevo = pd.to_datetime(p.subject_id.map(dia.to_dict()))
    m = nuevo.notna() & (pd.to_datetime(p.dod) != nuevo)
    p.loc[m, "dod"] = nuevo[m]
    n["dod = día de la muerte (recalculado)"] = int(m.sum())
    # edad en cada internación >= 18: se sube la edad ancla lo justo
    z = a.merge(p[["subject_id", "anchor_age", "anchor_year"]], on="subject_id")
    falta = (18 - (z.anchor_age + (z.admittime.dt.year - z.anchor_year))).groupby(z.subject_id).max()
    falta = p.subject_id.map(falta).fillna(0)
    m = falta > 0
    p.loc[m, "anchor_age"] = p.loc[m, "anchor_age"] + falta[m]
    n["edad < 18 en una internación (edad ancla subida)"] = int(m.sum())
    # UCI: salida >= entrada, dentro de su internación, estadía recalculada
    intercambiar(i, "intime", "outtime", n, "UCI: salida < entrada (intercambiadas)")
    ad = pd.to_datetime(i.hadm_id.map(a.set_index("hadm_id").admittime.to_dict()))
    di = pd.to_datetime(i.hadm_id.map(a.set_index("hadm_id").dischtime.to_dict()))
    m = ad.notna() & ((i.intime < ad - DIA) | (i.outtime > di + DIA))
    i.loc[m, "intime"] = i.loc[m, "intime"].clip(ad[m], di[m])
    i.loc[m, "outtime"] = i.loc[m, "outtime"].clip(i.loc[m, "intime"], di[m])
    n["UCI fuera de su internación (llevada dentro)"] = int(m.sum())
    los = (i.outtime - i.intime).dt.total_seconds() / 86400
    n["estadía UCI = salida - entrada (recalculada)"] = int(((los - i.los).abs() > 0.01).sum())
    i["los"] = los
    return ["patients", "admissions", "icustays"]


def synthea(ctx, d, n):
    p, e, c, o = d["patients"], d["encounters"], d["conditions"], d["observations"]
    raras(d, n)
    intercambiar(e, "start", "stop", n, "encuentro: fin < inicio (intercambiadas)")
    primera = e.groupby("patient").start.min().dt.normalize()
    pr = p.id.map(primera)
    m = pr.notna() & (p.birthdate > pr)
    p.loc[m, "birthdate"] = pr[m]
    n["nacimiento después del primer encuentro (adelantado)"] = int(m.sum())
    ultima = p.id.map(e.groupby("patient").start.max().dt.normalize())
    m = p.deathdate.notna() & ultima.notna() & (ultima > p.deathdate + DIA)
    p.loc[m, "deathdate"] = ultima[m]
    n["muerte antes del último encuentro (atrasada)"] = int(m.sum())
    m = p.deathdate.notna() & (p.deathdate < p.birthdate)
    p.loc[m, "deathdate"] = p.loc[m, "birthdate"]
    n["muerte antes del nacimiento"] = int(m.sum())
    intercambiar(c, "start", "stop", n, "condición: fin < inicio (intercambiadas)")
    ini = o.encounter.map(e.set_index("id").start)
    fin = o.encounter.map(e.set_index("id").stop)
    m = ini.notna() & ((o.date < ini - DIA) | (o.date > fin + DIA))
    o.loc[m, "date"] = o.loc[m, "date"].clip(ini[m], fin[m])
    n["observación fuera de su encuentro (llevada dentro)"] = int(m.sum())
    return ["patients", "encounters", "conditions", "observations"]


# ------------------------------------------------------------------ paso

def ejecutar(ctx, params):
    t0 = time.time()
    de = comun.Contexto(params["de"], ctx.base, ctx.perfil).db_anon
    comun.psql_anon("postgres", f"drop database if exists {ctx.db_anon} with (force); "
                                f"create database {ctx.db_anon} template {de};")
    tablas = definiciones(ctx)["tablas"]
    d, formatos = leer(ctx, tablas)
    filas_antes = {t: len(x) for t, x in d.items()}
    n = {}
    cambiadas = {"clinica": clinica, "mimic": mimic, "synthea": synthea}[ctx.perfil["evaluacion"]](ctx, d, n)
    cambiadas = sorted(set(cambiadas) | {t for k in n if n[k] and "_RARE_" in k for t in [k.split(".")[0]]})
    reescribir(ctx, tablas, d, cambiadas, formatos)
    res = {"base_de": de, "base_destino": ctx.db_anon, "correcciones": n,
           "filas_corregidas": sum(n.values()), "tablas_reescritas": cambiadas,
           "filas_antes": filas_antes, "filas_despues": {t: len(x) for t, x in d.items()},
           "segundos": round(time.time() - t0, 1)}
    comun.escribir_json(ctx.ruta("corregir.json"), res)
    return {"correcciones": {k: v for k, v in n.items() if v}, "segundos": res["segundos"]}
