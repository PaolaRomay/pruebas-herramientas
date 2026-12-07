"""Definiciones comunes de las etapas 6 y 7 (síntesis, validación y utilidad) sobre clinica_uy y clinica_es.

Las tablas siguen el formato de pruebas/salud/D2-mostlyai/d2_mostly_salud.py (esquema, pk, [(fk, padre, contexto)],
columnas, filtro), para reusar su entrenamiento con MOSTLY AI y sus funciones de integridad y copias exactas.
Conjunto de entrenamiento: el subconjunto C1u / C1e (`clinica_<pais>_c1_espanol`, 162 pacientes, sin los de control),
igual que en MIMIC y Synthea se entrenó con los subconjuntos de C1m / C1s. Control (Anonymeter): los 410 pacientes de
control de la base entera.
"""
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import datos_pais as D  # noqa: E402

DOC = {"uy": "cedula", "es": "dni_nie"}
REGION = {"uy": "departamento", "es": "provincia"}
FECHAS = ("fecha_nacimiento", "fecha_hora", "fecha_inicio", "fecha_fin")
CONTROL = "hashtext('control' || {k}::text) % 5 = 0"


def tablas(pais):
    return {
        "paciente": ("public", "id_paciente", [], ["id_paciente", "sexo", "fecha_nacimiento", "nombre",
                                                     "primer_apellido", DOC[pais], REGION[pais], "localidad",
                                                     "codigo_postal", "cod_prestador", "nacionalidad",
                                                     "estado_civil"], None),
        "consulta": ("public", "id_consulta", [("paciente_id", "paciente", True)],
                     ["id_consulta", "paciente_id", "fecha_hora", "centro", "motivo"], None),
        "diagnostico": ("public", "id_diagnostico", [("consulta_id", "consulta", True)],
                        ["id_diagnostico", "consulta_id", "codigo_cie10", "principal"], None),
        "receta": ("public", "id_receta", [("id_consulta", "consulta", True)],
                   ["id_receta", "id_consulta", "medicamento", "dosis", "frecuencia", "fecha_inicio", "fecha_fin"], None),
    }


def filtros_control():
    k = CONTROL.format(k="paciente_id")
    cons = f"select id_consulta from public.consulta where {k}"
    return {"paciente": CONTROL.format(k="id_paciente"), "consulta": k, "diagnostico": f"consulta_id in ({cons})",
            "receta": f"id_consulta in ({cons})"}


def normalizar(d):
    """Fechas a datetime64 sin zona, textos sin espacios a los lados."""
    for df in d.values():
        for c in df.columns:
            if c in FECHAS:
                df[c] = pd.to_datetime(df[c], utc=True, errors="coerce").dt.tz_localize(None).astype("datetime64[ns]")
            elif df[c].dtype == object or str(df[c].dtype).startswith(("string", "str")):
                df[c] = df[c].astype(object).where(df[c].isna(), df[c].astype(str).str.strip())
    return d


def leer_parquet(carpeta, pais):
    return normalizar({t: pd.read_parquet(Path(carpeta) / f"{t}.parquet") for t in tablas(pais)})


def leer_pg(puerto, db, pais, solo_control=False):
    import sqlalchemy as sa
    eng = sa.create_engine(f"postgresql+psycopg2://postgres:postgres@127.0.0.1:{puerto}/{db}")
    fc = filtros_control()
    d = {}
    with eng.connect() as c:
        for t, (esq, pk, fks, cols, filtro) in tablas(pais).items():
            where = f" where {fc[t]}" if solo_control else ""
            d[t] = pd.read_sql(sa.text(f"select {', '.join(cols)} from {esq}.{t}{where}"), c)
    return normalizar(d)


# ------------------------------------------------------------------ reglas y chequeos propios del país

def plano(t):
    return str(t).lower().translate(str.maketrans("áéíóúüñàèìòùç", "aeiouunaeiouc"))


def reglas(pais, d, localidad_generalizada=False, sin_valor_no_cuenta=False):
    """Violaciones de reglas de negocio (conteos). Con localidad_generalizada, una localidad igual a su departamento /
    provincia no cuenta como error (la anonimización la generalizó a propósito). Con sin_valor_no_cuenta, una regla
    que no se puede evaluar porque un dato quedó sin valor o en «*» (generalización de ARX) no cuenta como violada."""
    p, c, dx, r = d["paciente"], d["consulta"], d["diagnostico"], d["receta"]
    out = {"receta: fin >= inicio": int((r.fecha_fin < r.fecha_inicio).sum())}
    x = c.merge(p[["id_paciente", "fecha_nacimiento", "sexo"]], left_on="paciente_id", right_on="id_paciente")
    out["consulta después del nacimiento"] = int((x.fecha_hora.dt.normalize() < x.fecha_nacimiento).sum())
    y = r.merge(c[["id_consulta", "fecha_hora"]], on="id_consulta")
    out["receta desde su consulta"] = int((y.fecha_inicio < y.fecha_hora.dt.normalize()).sum())
    z = dx.merge(x[["id_consulta", "sexo", "fecha_hora", "fecha_nacimiento"]], left_on="consulta_id",
                 right_on="id_consulta")
    out["diagnóstico de mujer en hombre o al revés"] = int(
        ((z.sexo == "M") & z.codigo_cie10.isin(D.SOLO_MUJERES)).sum() +
        ((z.sexo == "F") & z.codigo_cie10.isin(D.SOLO_HOMBRES)).sum())
    edad = (z.fecha_hora - z.fecha_nacimiento).dt.days / 365.25
    fuera = ~edad.between(15, 45) & (edad.notna() if sin_valor_no_cuenta else True)
    out["embarazo fuera de 15–45 años"] = int((z.codigo_cie10.isin(D.EMBARAZO) & fuera).sum())
    reg = REGION[pais]
    if pais == "uy":
        locs = {dep: {plano(l) for l in v[1]} for dep, v in D.DEPARTAMENTOS_UY.items()}
        pref = {dep: v[2] for dep, v in D.DEPARTAMENTOS_UY.items()}
    else:
        locs = {pr: {plano(l) for l in v[1]} for pr, v in D.PROVINCIAS_ES.items()}
        pref = {pr: v[2] for pr, v in D.PROVINCIAS_ES.items()}
    sv = lambda *xs: sin_valor_no_cuenta and any(pd.isna(x) or x == "*" for x in xs)  # noqa: E731
    loc_ok = [plano(re.sub(r"\s*\(.*\)$", "", str(l))) in locs.get(g, set()) or (localidad_generalizada and l == g)
              or sv(g, l) for g, l in zip(p[reg], p.localidad)]
    out[f"localidad fuera de su {reg}"] = int(len(p) - sum(loc_ok))
    cp_ok = [str(cp).startswith(pref.get(g, "#")) or sv(g, cp) for g, cp in zip(p[reg], p.codigo_postal)]
    out[f"código postal que no corresponde a{'l' if pais == 'uy' else ' la'} {reg}"] = int(len(p) - sum(cp_ok))
    return out


def chequeos_pais(pais, d, real, cat_cie):
    """Lo nuevo de la etapa 6: documentos, acentos, catálogo CIE-10, copias de identificadores."""
    p, pr = d["paciente"], real["paciente"]
    valido = D.cedula_valida if pais == "uy" else D.dni_nie_valido
    doc = p[DOC[pais]].dropna().astype(str)
    nom = p.nombre.dropna().astype(str)
    con_tilde = lambda s: s.str.contains(r"[áéíóúñÁÉÍÓÚÑü]").mean()  # noqa: E731
    pares_reales = set(zip(pr.nombre, pr.primer_apellido))
    dx = d["diagnostico"].codigo_cie10.dropna()
    return {
        "documentos_validos_pct": round(100 * doc.map(valido).mean(), 1) if len(doc) else None,
        "documentos_copiados_de_reales_pct": round(100 * doc.isin(set(pr[DOC[pais]].astype(str))).mean(), 1) if len(doc) else None,
        "documentos_distintos_pct": round(100 * doc.nunique() / len(doc), 1) if len(doc) else None,
        "nombres_con_tilde_o_enie_pct": round(100 * con_tilde(nom), 1) if len(nom) else None,
        "nombres_con_tilde_o_enie_pct_real": round(100 * con_tilde(pr.nombre.astype(str)), 1),
        "texto_mal_codificado (Ã, �)": int(sum(p[c].astype(str).str.contains("Ã|�").sum() for c in
                                                ("nombre", "primer_apellido", "localidad"))),
        "nombre_y_apellido_de_un_paciente_real_pct": round(100 * pd.Series(
            [(a, b) in pares_reales for a, b in zip(p.nombre, p.primer_apellido)]).mean(), 1),
        "cie10_en_el_catalogo_pct": round(100 * dx.isin(cat_cie).mean(), 1) if len(dx) else None,
    }


def estadisticas(pais, d):
    p, c, dx, r = d["paciente"], d["consulta"], d["diagnostico"], d["receta"]
    edad = (pd.Timestamp("2026-01-01") - p.fecha_nacimiento).dt.days / 365.25
    return {"pacientes": len(p), "consultas por paciente": round(len(c) / max(len(p), 1), 2),
            "diagnósticos por consulta": round(len(dx) / max(len(c), 1), 2),
            "recetas por consulta": round(len(r) / max(len(c), 1), 2),
            "% mujeres": round(100 * (p.sexo == "F").mean(), 1), "edad mediana": round(float(edad.median()), 1),
            "duración mediana de la receta (días)": float((r.fecha_fin - r.fecha_inicio).dt.days.median()),
            "códigos CIE-10 distintos": int(dx.codigo_cie10.nunique()),
            f"% en {'el' if pais == 'uy' else 'la'} {REGION[pais]} más frecuente": round(100 * p[REGION[pais]].value_counts(normalize=True).iloc[0], 1)
            if len(p) else None}


# ------------------------------------------------------------------ registro «paciente» (E3) y consultas (F1)

CUASI = ["sexo", "edad", "region", "prestador", "nacionalidad", "estado_civil"]
SECRETO = "diagnostico"


def registro_paciente(pais, d):
    p, c, dx = d["paciente"], d["consulta"], d["diagnostico"]
    x = dx.merge(c[["id_consulta", "paciente_id", "fecha_hora"]], left_on="consulta_id", right_on="id_consulta")
    x = x.sort_values(["paciente_id", "fecha_hora", "codigo_cie10"]).groupby("paciente_id").head(1)
    r = p.merge(x[["paciente_id", "codigo_cie10"]], left_on="id_paciente", right_on="paciente_id", how="left")
    edad = (pd.Timestamp("2026-01-01") - r.fecha_nacimiento).dt.days // 365.25
    out = pd.DataFrame({"sexo": r.sexo, "edad": pd.to_numeric(edad, errors="coerce").astype(float),
                        "region": r[REGION[pais]], "prestador": r.cod_prestador, "nacionalidad": r.nacionalidad,
                        "estado_civil": r.estado_civil,
                        "diagnostico": r.codigo_cie10.astype(str).str[:1]})   # capítulo CIE-10 (letra)
    for col in out.columns:
        if col != "edad":
            out[col] = out[col].fillna("NA").astype(str)
    return out.fillna({"edad": -1})


def consultas_negocio(pais, d):
    """Consultas de negocio de la clínica (F1): (tipo, resultado)."""
    p, c, dx, r = d["paciente"], d["consulta"], d["diagnostico"], d["receta"]
    reg = REGION[pais]
    cp = c.merge(p[["id_paciente", reg, "sexo", "fecha_nacimiento"]], left_on="paciente_id", right_on="id_paciente")
    dxp = dx.merge(cp[["id_consulta", reg, "paciente_id"]], left_on="consulta_id", right_on="id_consulta")
    mayor = p[reg].value_counts().index[0] if len(p) else None
    edad = (pd.Timestamp("2026-01-01") - p.fecha_nacimiento).dt.days / 365.25
    return {
        "Diagnósticos más frecuentes (top 10 CIE-10)": ("ranking", dx.codigo_cie10.value_counts().head(10).index.tolist()),
        f"Diagnósticos más frecuentes en {'el' if pais == 'uy' else 'la'} {reg} con más pacientes (top 10)": ("ranking",
            dxp[dxp[reg] == mayor].codigo_cie10.value_counts().head(10).index.tolist()),
        "Pacientes por diagnóstico (top 10)": ("ranking",
            dxp.groupby("codigo_cie10").paciente_id.nunique().sort_values(ascending=False).head(10).index.tolist()),
        "Medicamentos más recetados (top 10)": ("ranking", r.medicamento.value_counts().head(10).index.tolist()),
        "Consultas por centro (top 10)": ("ranking", c.centro.astype(str).value_counts().head(10).index.tolist()),
        "Consultas por paciente (media)": ("escalar", float(len(c) / max(len(p), 1))),
        "Recetas por paciente (media)": ("escalar", float(len(r) / max(len(p), 1))),
        "Diagnósticos por consulta (media)": ("escalar", float(len(dx) / max(len(c), 1))),
        "Duración media de la receta (días)": ("escalar", float((r.fecha_fin - r.fecha_inicio).dt.days.mean())),
        "Edad mediana": ("escalar", float(edad.median())),
        f"Pacientes por {reg}": ("distribucion", p[reg].value_counts(normalize=True).to_dict()),
        "Pacientes por sexo": ("distribucion", p.sexo.value_counts(normalize=True).to_dict()),
        "Pacientes por prestador": ("distribucion", p.cod_prestador.value_counts(normalize=True).to_dict()),
        "Motivos de consulta": ("distribucion", c.motivo.value_counts(normalize=True).to_dict()),
        "Consultas por mes del año": ("distribucion", c.fecha_hora.dt.month.value_counts(normalize=True).to_dict()),
    }
