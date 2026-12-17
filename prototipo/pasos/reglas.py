"""Paso 5b de f02c · Reglas de negocio: proponer → verificar → aprobar, y guardarlas en la base «sistema».

Usa el motor de reglas_negocio.py (probado en R1u / R1e) sobre la base de ORIGEN completa (no el subconjunto: con
pocos pacientes las dependencias no tienen evidencia, R1), limitado a las tablas del alcance de la síntesis.
Relaciones y texto libre: los aprobados en el paso 4 (revisión). Nada escrito a mano para la base.

Parámetros (en flujo.yaml o al correr con --param reglas.<clave>=<valor>):
  umbral        cumplimiento mínimo en los datos reales para verificar una regla (por defecto 0,95)
  minimo_filas  filas evaluables mínimas (20)
  llm           si se le piden reglas al LLM (true)
  condicionales si se corre el buscador propio de reglas condicionales aproximadas (false; f02d lo activa)
  aprobar       «verificadas»: la revisión simulada aprueba todas las verificadas (como el paso 4 con el catálogo)
Salida: reglas_negocio.json (todas, con origen, cumplimiento, verificada, aprobada, en_alcance) y filas en
sistema.reglas_negocio.
"""
import json
import time

from . import comun
from . import reglas_negocio as R
from .validar import definiciones


def ejecutar(ctx, params):
    t0 = time.time()
    umbral = float(params.get("umbral", 0.95))
    tablas = definiciones(ctx)["tablas"]
    alcance = {f"{e}.{t}" for t, (e, pk, fks, cols, f) in tablas.items()}
    columnas = {f"{e}.{t}.{c}" for t, (e, pk, fks, cols, f) in tablas.items() for c in cols}
    esquemas = sorted({e for e, *_ in tablas.values()})
    datos, tipos, claves = R.leer_base(ctx.perfil["db"], esquemas=esquemas, solo=alcance)
    rels = [x for x in R.relaciones(ctx.ruta("relaciones_aprobadas.csv")) if x[0] in alcance and x[2] in alcance]
    catalogo = comun.leer_csv(ctx.ruta("catalogo_aprobado.csv"))
    fuera = R.columnas_id(tipos, claves, rels, catalogo)
    perf, info_perf = R.perfilar(datos, tipos, rels, fuera, ctx.grandes / "perfilado", umbral=umbral)
    llm, info_llm = ([], {}) if not params.get("llm", True) else R.proponer_llm(
        datos, tipos, rels, fuera, crudo=ctx.ruta("reglas_llm.json"))
    cond = R.condicionales(datos, tipos, rels, fuera, umbral=umbral, minimo=int(params.get("minimo_filas", 20))) \
        if params.get("condicionales") else []
    info_perf["condicionales"] = len(cond)
    props = R.juntar(perf + cond + llm)
    ver = R.verificar(datos, rels, props, umbral=umbral, minimo=int(params.get("minimo_filas", 20)))
    modo = params.get("aprobar", "verificadas")
    for r in ver:
        r["aprobada"] = bool(r["verificada"]) if modo == "verificadas" else False
        r["aprobada_por"] = f"revisión simulada ({modo})"
        r["en_alcance"] = all(c in columnas for c in R._columnas(r))
    ver.sort(key=lambda r: (not r["aprobada"], r["tipo"], R.describir(r)))
    comun.escribir_json(ctx.ruta("reglas_negocio.json"), ver)
    con = comun.sistema()
    try:
        cur = con.cursor()
        cur.execute("update reglas_negocio set activa = false where flujo = %s and base = %s", (ctx.flujo, ctx.base))
        for r in ver:
            cur.execute("""insert into reglas_negocio (flujo, base, regla, tipo, descripcion, origen, filas_evaluables,
                           cumplimiento, umbral, verificada, aprobada, aprobada_por, en_alcance)
                           values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                        (ctx.flujo, ctx.base, json.dumps(r, default=str), r["tipo"], R.describir(r), r["origen"],
                         r["filas_evaluables"], r["cumplimiento"], umbral, r["verificada"], r["aprobada"],
                         r["aprobada_por"], r["en_alcance"]))
    finally:
        con.close()
    aprob = [r for r in ver if r["aprobada"]]
    res = {"umbral": umbral, "propuestas": len(ver), "verificadas": sum(r["verificada"] for r in ver),
           "aprobadas": len(aprob), "aprobadas_en_alcance": sum(r["en_alcance"] for r in aprob),
           "por_tipo": {t: sum(r["tipo"] == t for r in aprob) for t in ("orden", "dependencia", "condicion",
                                                                       "rango_anios")},
           "perfilado": info_perf, "llm": info_llm, "segundos": round(time.time() - t0, 1)}
    comun.escribir_json(ctx.ruta("reglas.json"), res)
    return res
