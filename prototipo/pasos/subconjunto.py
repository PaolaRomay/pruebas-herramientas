"""Paso 5 · Subconjunto con el script propio (C1, pruebas/salud/C1-subconjunto/subconjunto_salud.py, sin cambios),
con las relaciones aprobadas en el paso 4.

Configuración generada:
  ancla           la tabla del perfil, filtrada por la muestra del perfil y sin los pacientes de control;
  copiar_enteras  tablas que no quedan conectadas a la ancla por ninguna relación aprobada y que no tienen columnas
                  sensibles aprobadas (catálogos); una tabla desconectada CON columnas sensibles no se copia y se avisa.
Salida: subconjunto_config.json, subconjunto/manifiesto.json (del script) y subconjunto.json.
"""
import os
import subprocess

from . import comun


def conectadas(ancla, tablas, relaciones):
    vecinos = {t: set() for t in tablas}
    for h, p in relaciones:
        if h in vecinos and p in vecinos:
            vecinos[h].add(p)
            vecinos[p].add(h)
    vistas, pila = {ancla}, [ancla]
    while pila:
        for v in vecinos[pila.pop()] - vistas:
            vistas.add(v)
            pila.append(v)
    return vistas


def ejecutar(ctx, params):
    esquema = comun.leer_json(ctx.ruta("esquema.json"))
    aprob = comun.leer_csv(ctx.ruta("relaciones_aprobadas.csv"))
    sensibles = {r["tabla"] for r in comun.leer_csv(ctx.ruta("catalogo_aprobado.csv"))}
    rel = [(f["hijo"], f["padre"]) for f in esquema["fks_declaradas"]] + \
          [(r["tabla"], r["apunta_a"].rsplit(".", 1)[0]) for r in aprob]
    ancla = ctx.perfil["ancla"]["tabla"]
    con = conectadas(ancla, esquema["tablas"], rel)
    sueltas = sorted(set(esquema["tablas"]) - con)
    copiar = [t for t in sueltas if t not in sensibles]
    avisos = [f"{t}: sin relación con {ancla} y con columnas sensibles: no se copia" for t in sueltas if t in sensibles]
    cfg = {"prueba": f"{ctx.flujo} {ctx.base}", "origen": ctx.perfil["db"], "destino": ctx.db_sub,
           "salida": "subconjunto",
           "ancla": {"tabla": ancla, "filtro": f"({ctx.perfil['muestra']}) and not ({ctx.perfil['control']})"},
           "control": ctx.perfil["control"], "copiar_enteras": copiar,
           "relaciones_csv": os.path.relpath(ctx.ruta("relaciones_aprobadas.csv"), comun.RAIZ)}
    ruta = ctx.ruta("subconjunto_config.json")
    comun.escribir_json(ruta, cfg)
    r = subprocess.run([comun.PY, str(comun.RAIZ / "pruebas/salud/C1-subconjunto/subconjunto_salud.py"), str(ruta)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-2000:])
    m = comun.leer_json(ctx.ruta("subconjunto", "manifiesto.json"))
    integ = m.get("integridad", {})
    res = {"base_destino": ctx.db_sub, "pacientes": m["ancla"]["semilla"],
           "control_en_subconjunto": m["ancla"]["control_en_subconjunto"], "filas": m["filas"],
           "tablas_copiadas_enteras": copiar, "tablas_vacias": [c["tabla"] for c in m["conteos"] if c["subconjunto"] == 0],
           "fk_recreadas": integ.get("fk_catalogo_recreadas_en_destino"),
           "relaciones_con_huerfanas_nuevas": sum(1 for x in integ.get("relaciones_no_declaradas", [])
                                                  if x["huerfanas_destino"] > x["huerfanas_origen"]),
           "segundos": m["segundos"]["total"], "avisos": avisos}
    comun.escribir_json(ctx.ruta("subconjunto.json"), res)
    return res
