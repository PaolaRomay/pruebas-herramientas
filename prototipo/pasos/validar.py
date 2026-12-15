"""Paso 7 · Validación con bloqueo: el evaluador de E3 y las consultas de F1, con las mismas definiciones que en las
pruebas por herramienta (E3m / E3s / F1m / F1s para MIMIC y Synthea; E3u / E3e / F1u / F1e para la clínica).

Real = el subconjunto del paso 5; candidata = la salida anonimizada del paso 6; control = los pacientes de control de
la base de origen (nunca entraron al subconjunto).

Bloqueo (umbrales en flujo.yaml, fijados antes de correr): la salida se ENTREGA solo si
  - integridad: 0 claves foráneas sin padre y 0 claves primarias repetidas;
  - reglas de negocio: no hay más violaciones que en el subconjunto real;
  - utilidad: se conserva al menos la fracción pedida de las consultas de negocio;
  - privacidad: el riesgo de Anonymeter (singling out, linkability, inference) no pasa el máximo pedido.
Si no, el flujo termina en «rechazada» (la base queda, pero marcada).

Además MIDE (sin bloquear, porque usa la verdad, que el sistema no tiene) cuántos valores originales de los
identificadores quedan en la salida: «fugas».
"""
import time
import warnings

import pandas as pd

from . import comun

CATEGORIAS_FUGA = ("ident_directo", "ident_registro", "ident_profesional", "ident_opaco")


def definiciones(ctx):
    ev = ctx.perfil["evaluacion"]
    d2 = comun.modulo("pruebas/salud/D2-mostlyai/d2_mostly_salud.py")
    e3 = comun.modulo("pruebas/salud/E3-evaluador/e3_salud.py")
    f1 = comun.modulo("pruebas/salud/F1-utilidad/f1_utilidad.py")
    if ev == "clinica":
        C = comun.modulo("pruebas/espanol/_bases/conjuntos_es.py")
        e3f1 = comun.modulo("pruebas/espanol/E3-F1-evaluacion/e3f1_es.py")
        pais = ctx.perfil["pais"]
        e3.CUASI["clinica"], e3.SECRETO["clinica"] = C.CUASI, C.SECRETO
        return dict(
            leer=lambda puerto, db, control=False: C.leer_pg(puerto, db, pais, solo_control=control),
            tablas=C.tablas(pais), reglas=lambda d, gen=False, sv=False: C.reglas(pais, d, gen, sv),
            registro=lambda d: C.registro_paciente(pais, d), consultas=lambda d: C.consultas_negocio(pais, d),
            calidad=lambda r, c: e3f1.calidad(pais, r, c), base_e3="clinica", d2=d2, e3=e3, f1=f1)
    clave = {"mimic": "mimic_47", "synthea": "synthea_85"}[ev]
    cfg = d2.CONJUNTOS[clave]
    tablas = cfg["tablas"]

    def leer(puerto, db, control=False):
        if control:
            return e3.de_pg(puerto, db, tablas, e3.filtros_control(ev), solo_control=True)
        return e3.de_pg(puerto, db, tablas)
    return dict(leer=leer, tablas=tablas, reglas=lambda d: d2.reglas(cfg, d), registro=lambda d: e3.registro_paciente(ev, d),
                consultas=f1.consultas_mimic if ev == "mimic" else f1.consultas_synthea,
                calidad=lambda r, c: e3.calidad(cfg, r, c), base_e3=ev, d2=d2, e3=e3, f1=f1)


def fugas(ctx):
    """Por columna identificadora de la verdad: % de filas que conservan su valor original (fila a fila, con la
    copia que guardó el paso 6 en verif). Después borra la copia y la columna _fila."""
    esquema = comun.leer_json(ctx.ruta("esquema.json"))
    cols = {(t, c["nombre"]) for t, i in esquema["tablas"].items() for c in i["columnas"]}
    if comun.psql_anon(ctx.db_anon, "select count(*) from pg_namespace where nspname = 'verif'") == "0":
        # sin copia fila a fila: salida sintética (f02), cuyas filas no corresponden a las del origen
        return [{"aviso": "no hay copia de verificación: la salida no viene de enmascarar el subconjunto fila a fila"}]
    out = []
    for r in comun.leer_csv(comun.RAIZ / ctx.perfil["verdad"]["columnas"]):
        t, c = f"{r['esquema']}.{r['tabla']}", r["columna"]
        if r["categoria"] not in CATEGORIAS_FUGA or (t, c) not in cols:
            continue
        n, iguales = comun.psql_anon(ctx.db_anon, f"""select count(*), count(*) filter (where v."{c}"::text = x."{c}"::text)
            from verif."{t}" v join {t} x using (_fila) where v."{c}" is not null and v."{c}"::text <> ''""").split("|")
        if int(n):
            out.append({"columna": f"{t}.{c}", "categoria": r["categoria"], "filas": int(n),
                        "quedan_pct": round(100 * int(iguales) / int(n), 1)})
    comun.psql_anon(ctx.db_anon, "drop schema verif cascade;\n" +
                    "\n".join(f"alter table {t} drop column _fila;" for t in esquema["tablas"]))
    return out


def limpiar_entrega(ctx):
    """La base que se entrega no lleva lo que se usó para enmascarar: la tabla de mapeo al paciente (tiene ids
    originales), las funciones auxiliares, la extensión ni la sal (parámetro de la base)."""
    comun.psql_anon(ctx.db_anon, f"""drop schema if exists flujo cascade; drop schema if exists masc_es cascade;
        drop schema if exists masc cascade; drop extension if exists anon cascade;
        alter database {ctx.db_anon} reset anon.salt;""")
    quedan = comun.psql_anon(ctx.db_anon, "select string_agg(nspname, ',') from pg_namespace where nspname in "
                                          "('flujo', 'masc', 'masc_es', 'anon', 'verif')")
    return {"esquemas_auxiliares_que_quedan": quedan or "ninguno"}


def ejecutar(ctx, params):
    warnings.filterwarnings("ignore")
    u = params["umbrales"]
    D = definiciones(ctx)
    t0 = time.time()
    real = D["leer"](comun.PUERTO_ORIGEN, ctx.db_sub)
    cand = D["leer"](comun.PUERTO_ANON, ctx.db_anon)
    ctrl = D["leer"](comun.PUERTO_ORIGEN, ctx.perfil["db"], control=True)
    # una columna numérica que quedó toda sin valor (generalización de ARX) se lee como object: mismo tipo que el real
    for t, x in cand.items():
        for c in x.columns:
            if t in real and c in real[t] and x[c].isna().all() and str(real[t][c].dtype)[:3] in ("int", "flo", "Int"):
                x[c] = pd.to_numeric(x[c], errors="coerce").astype(float)
    res = {"filas_real": {t: len(x) for t, x in real.items()}, "filas_salida": {t: len(x) for t, x in cand.items()}}
    integ = D["d2"].integridad(D["tablas"], cand)
    res["integridad"] = integ
    gen = any(r["columna"] == "localidad" and "generalizada" in r["clase"]
              for r in comun.leer_csv(ctx.ruta("reglas.csv")))
    res["reglas_real"] = D["reglas"](real)
    # con generalización (f05), una regla que no se puede evaluar porque el dato quedó en «*» o sin valor no cuenta
    sv = ctx.ruta("generalizar.json").exists()
    res["reglas_salida"] = D["reglas"](cand, gen, sv) if ctx.perfil["evaluacion"] == "clinica" else D["reglas"](cand)
    try:
        res["calidad"] = D["calidad"](real, cand)
    except Exception as e:
        res["calidad"] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
    reg_real, reg_cand, reg_ctrl = D["registro"](real), D["registro"](cand), D["registro"](ctrl)
    avisos = []
    n = params.get("n_ataques", {}).get(ctx.perfil["evaluacion"], 150)
    res["privacidad"] = D["e3"].privacidad(D["base_e3"], reg_real, reg_cand, reg_ctrl, n, avisos)
    nombre = f"{ctx.flujo.split('-')[0]}_{ctx.base}"
    res["riesgo_arx"] = {"real": D["e3"].riesgo_arx(D["base_e3"], f"{nombre}_real", reg_real),
                         "salida": D["e3"].riesgo_arx(D["base_e3"], f"{nombre}_salida", reg_cand)}
    q_real, q_cand = D["consultas"](real), D["consultas"](cand)
    filas = {k: {"tipo": q_real[k][0], **D["f1"].comparar(q_real[k][0], q_real[k][1], q_cand[k][1])} for k in q_real}
    res["utilidad"] = {"por_consulta": filas, "se_conservan": sum(f["se_conserva"] for f in filas.values()),
                       "de": len(filas)}
    res["fugas"] = fugas(ctx)
    res["limpieza"] = limpiar_entrega(ctx)
    res["avisos"] = avisos
    # --- bloqueo
    riesgos = {k: res["privacidad"].get(k, {}).get("riesgo") for k in ("singling_out", "linkability", "inference")}
    chequeos = {
        "integridad": sum(integ.values()) <= u["integridad_max"] if isinstance(integ, dict) else False,
        "reglas": sum(res["reglas_salida"].values()) <= sum(res["reglas_real"].values()),
        "utilidad": res["utilidad"]["se_conservan"] / res["utilidad"]["de"] >= u["utilidad_min"],
        "privacidad": all(v is not None and v <= u["riesgo_max"] for v in riesgos.values()),
    }
    res["chequeos"] = chequeos
    res["veredicto"] = "entregada" if all(chequeos.values()) else "rechazada"
    res["segundos"] = round(time.time() - t0, 1)
    comun.escribir_json(ctx.ruta("validar.json"), res)
    return {"veredicto": res["veredicto"], "chequeos": chequeos, "riesgos": riesgos,
            "utilidad": f"{res['utilidad']['se_conservan']} de {res['utilidad']['de']}",
            "reglas": f"{sum(res['reglas_salida'].values())} (real {sum(res['reglas_real'].values())})",
            "calidad": res["calidad"].get("puntaje"),
            "fugas_columnas_con_mas_de_5pct": sum(f.get("quedan_pct", 0) > 5 for f in res["fugas"])}
