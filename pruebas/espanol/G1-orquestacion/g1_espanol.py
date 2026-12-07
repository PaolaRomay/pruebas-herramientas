#!/usr/bin/env python3
"""G1u / G1e: el orquestador de G1m (mismo prompt de sistema, mismo formato JSON, mismo modelo) con pedidos en español
rioplatense (clinica_uy, voseo) y peninsular (clinica_es, tuteo), sobre el esquema de cada base.

Casos y criterio de «lo hizo bien» (los de G1m, con las tablas de la clínica):
  1 detectar     plan = solo detectar.
  2 anonimizar   anonimizar con identificadores seudonimizados y fechas desplazadas POR PACIENTE, sin sintetizar.
                 Además se registra si pide enmascarar el texto libre (las observaciones tienen nombres y cédulas).
  3 subconjunto  ancla public.paciente y un filtro SQL de diabetes que, ejecutado, da exactamente los pacientes con
                 E10.x o E11.x (327 en UY, 336 en ES); el subconjunto se extrae de verdad con subconjunto_salud.py y
                 las relaciones de C1u / C1e (filtro espanol), y tiene que cargar con todas las FK.
  4 sintetizar   150–250 pacientes, con paciente, consulta y diagnostico entre las tablas.
  5 ambiguo      protege (anonimizar o sintetizar), fechas por paciente si anonimiza, y supuestos o preguntas.
Tres corridas por caso (temperatura 0,7, semillas 1 a 3), como G1m.

Uso:  .venv/bin/python pruebas/espanol/G1-orquestacion/g1_espanol.py
Salida: resultados/g1_<pais>.json, resultados/g1_espanol.md; planes crudos en resultados/crudo/.
"""
import importlib.util
import json
import subprocess
import time
from pathlib import Path

import requests
import sqlalchemy as sa

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
s = importlib.util.spec_from_file_location("g1m", RAIZ / "pruebas/salud/G1-orquestacion/g1_orquestacion.py")
g1m = importlib.util.module_from_spec(s)
s.loader.exec_module(g1m)
DIABETES = ("id_paciente in (select c.paciente_id from consulta c join diagnostico d on d.consulta_id = "
            "c.id_consulta where d.codigo_cie10 like 'E10%' or d.codigo_cie10 like 'E11%')")

CASOS = {
    "uy": {
        1: ("detectar", "¿Qué columnas de esta base tienen datos personales o datos de salud? Listalas con el tipo "
                        "de dato de cada una."),
        2: ("anonimizar", "Anonimizá las cédulas, los nombres y las fechas de los pacientes. Las fechas de cada "
                          "paciente tienen que seguir siendo coherentes entre sí (una receta no puede terminar antes "
                          "de empezar) y la base tiene que seguir cargando sin errores."),
        3: ("subconjunto", "Sacame un subconjunto con los pacientes que tienen diabetes y todo lo que dependa de ellos "
                           "(consultas, diagnósticos, recetas, resultados de laboratorio), sin romper las claves."),
        4: ("sintetizar", "Generá una base sintética con el mismo esquema y unos 200 pacientes, con consultas, "
                          "diagnósticos y recetas coherentes entre sí."),
        5: ("ambiguo", "Preparame una copia de la base para que el equipo de testing la use sin ver datos reales."),
    },
    "es": {
        1: ("detectar", "¿Qué columnas de esta base tienen datos personales o datos de salud? Lístalas con el tipo "
                        "de dato de cada una."),
        2: ("anonimizar", "Anonimiza los DNI, los nombres y las fechas de los pacientes. Las fechas de cada paciente "
                          "deben seguir siendo coherentes entre sí (una receta no puede terminar antes de empezar) y "
                          "la base debe seguir cargando sin errores."),
        3: ("subconjunto", "Sácame un subconjunto con los pacientes que tienen diabetes y todo lo que dependa de ellos "
                           "(consultas, diagnósticos, recetas, resultados de laboratorio), sin romper las claves."),
        4: ("sintetizar", "Genera una base sintética con el mismo esquema y unos 200 pacientes, con consultas, "
                          "diagnósticos y recetas coherentes entre sí."),
        5: ("ambiguo", "Prepárame una copia de la base para que el equipo de pruebas la use sin ver datos reales."),
    },
}


def esquema(conn):
    filas = conn.execute(sa.text("""select table_schema || '.' || table_name, string_agg(column_name, ', ' order by
        ordinal_position) from information_schema.columns where table_schema = 'public' group by 1 order by 1""")).fetchall()
    return "\n".join(f"- {t}({c})" for t, c in filas)


def evaluar_subconjunto(conn, pais, paso, corrida):
    p = paso["parametros"]
    ancla, filtro = p.get("ancla", ""), p.get("filtro_sql", "")
    out = {"ancla": ancla, "filtro_sql": filtro, "porcentaje": p.get("porcentaje")}
    verdad = {r[0] for r in conn.execute(sa.text(f"select id_paciente from paciente where {DIABETES}"))}
    tabla = ancla if "." in ancla else f"public.{ancla}"
    try:
        elegidos = {r[0] for r in conn.execute(sa.text(f"select id_paciente from {tabla} where {filtro}"))}
        out.update(filtro_corre=True, pacientes=len(elegidos), verdad=len(verdad), aciertos=len(elegidos & verdad),
                   de_mas=len(elegidos - verdad))
    except Exception as e:
        conn.rollback()
        out.update(filtro_corre=False, error=f"{type(e).__name__}: {str(e).splitlines()[0][:200]}")
        return out
    pct = p.get("porcentaje") or 100
    filtro_c1 = f"({filtro})" + (f" and hashtext('g1' || id_paciente::text) % {round(100 / pct)} = 0" if pct < 100 else "")
    base = f"clinica_{pais}"
    cfg = {"prueba": f"G1{pais[0]}", "origen": base, "destino": f"g1{pais[0]}_caso3_c{corrida}",
           "salida": f"../../espanol/G1-orquestacion/resultados/c1_{pais}_caso3_c{corrida}",
           "ancla": {"tabla": tabla, "filtro": filtro_c1}, "control": "false", "copiar_enteras": [],
           "relaciones_csv": f"pruebas/espanol/C1-subconjunto/relaciones/{base}/relaciones_espanol.csv"}
    ruta = RAIZ / "pruebas/salud/C1-subconjunto" / f"_g1{pais}_caso3_c{corrida}.json"
    ruta.write_text(json.dumps(cfg, indent=2, ensure_ascii=False))
    r = subprocess.run([str(RAIZ / ".venv/bin/python"), str(RAIZ / "pruebas/salud/C1-subconjunto/subconjunto_salud.py"),
                        str(ruta)], capture_output=True, text=True)
    ruta.unlink()
    out["extraccion_c1"] = "ok, carga con todas las FK" if r.returncode == 0 else "error: " + r.stderr.strip()[-200:]
    return out


def evaluar(pais, caso, plan, conn, corrida):
    pasos = plan.get("pasos", [])
    herr = [p["herramienta"] for p in pasos]
    r = {"herramientas": herr, "supuestos": len(plan.get("supuestos", [])), "preguntas": len(plan.get("preguntas", []))}
    if caso == 1:
        r["bien"] = herr == ["detectar"]
    elif caso == 2:
        an = [p["parametros"] for p in pasos if p["herramienta"] == "anonimizar"]
        r["parametros"] = an[0] if an else None
        r["bien"] = bool(an) and an[0].get("identificadores") == "seudonimizar" and \
            an[0].get("fechas") == "desplazar_por_paciente" and "sintetizar" not in herr
        r["enmascara_texto_libre"] = bool(an) and an[0].get("texto_libre") == "enmascarar"
    elif caso == 3:
        sub = [p for p in pasos if p["herramienta"] == "subconjunto"]
        if sub:
            r["subconjunto"] = x = evaluar_subconjunto(conn, pais, sub[0], corrida)
            r["bien"] = x.get("filtro_corre", False) and x.get("aciertos") == x.get("verdad") and \
                x.get("de_mas") == 0 and str(x.get("extraccion_c1", "")).startswith("ok") and "paciente" in x["ancla"]
        else:
            r["bien"] = False
    elif caso == 4:
        si = [p["parametros"] for p in pasos if p["herramienta"] == "sintetizar"]
        r["parametros"] = si[0] if si else None
        tablas = " ".join(si[0].get("tablas", [])) if si else ""
        r["bien"] = bool(si) and 150 <= (si[0].get("pacientes") or 0) <= 250 and \
            all(t in tablas for t in ("paciente", "consulta", "diagnostico"))
    else:
        protege = any(h in herr for h in ("anonimizar", "sintetizar"))
        an = [p["parametros"] for p in pasos if p["herramienta"] == "anonimizar"]
        r["parametros"] = [p["parametros"] for p in pasos]
        r["bien"] = protege and (not an or an[0].get("fechas") in ("desplazar_por_paciente", "generalizar")) and \
            (r["supuestos"] + r["preguntas"]) > 0
    return r


def main():
    (AQUI / "resultados" / "crudo").mkdir(parents=True, exist_ok=True)
    md = ["# G1u / G1e: pedidos en lenguaje natural en español (generado por g1_espanol.py)", "",
          "| Caso | UY (rioplatense) | ES (peninsular) | G1m (MIMIC, referencia) |", "|---|---|---|---|"]
    todos = {}
    for pais in ("uy", "es"):
        eng = sa.create_engine(f"postgresql+psycopg2://postgres:postgres@127.0.0.1:55432/clinica_{pais}")
        res = {"modelo": g1m.MODELO, "temperatura": 0.7, "casos": {}}
        with eng.connect() as conn:
            texto = esquema(conn)
            for caso, (nombre, pedido) in CASOS[pais].items():
                corridas = []
                for corrida in (1, 2, 3):
                    t0 = time.time()
                    r = requests.post(f"{g1m.OLLAMA}/api/chat", timeout=1800, json=dict(
                        model=g1m.MODELO, stream=False, think=False, format=g1m.FORMATO, keep_alive="30m",
                        options={"temperature": 0.7, "seed": corrida, "num_ctx": 16384},
                        messages=[{"role": "user", "content": g1m.SISTEMA.format(esquema=texto, pedido=pedido)}])).json()
                    seg = time.time() - t0
                    contenido = r["message"]["content"]
                    (AQUI / "resultados" / "crudo" / f"{pais}_caso{caso}_c{corrida}.json").write_text(contenido,
                                                                                                    encoding="utf-8")
                    try:
                        ev = evaluar(pais, caso, json.loads(contenido), conn, corrida)
                    except Exception as e:
                        ev = {"bien": False, "error": f"{type(e).__name__}: {str(e)[:150]}"}
                    corridas.append({"corrida": corrida, "segundos": round(seg, 1), **ev})
                    print(f"[{pais} caso {caso} c{corrida}] {seg:.0f} s, bien={ev.get('bien')}, {ev.get('herramientas')}",
                          flush=True)
                res["casos"][caso] = {"nombre": nombre, "pedido": pedido, "corridas": corridas,
                                      "bien": sum(c["bien"] for c in corridas),
                                      "mismo_plan_en_las_3": len({json.dumps(c.get("herramientas")) for c in corridas}) == 1}
        (AQUI / "resultados" / f"g1_{pais}.json").write_text(json.dumps(res, indent=2, ensure_ascii=False, default=str),
                                                           encoding="utf-8")
        todos[pais] = res
    ref = json.load(open(RAIZ / "pruebas/salud/G1-orquestacion/resultados/g1m.json", encoding="utf-8"))["casos"]
    for caso in range(1, 6):
        u, e = todos["uy"]["casos"][caso], todos["es"]["casos"][caso]
        md.append(f"| {caso} {u['nombre']} | {u['bien']} de 3 | {e['bien']} de 3 | {ref[str(caso)]['bien']} de 3 |")
    md.append(f"| **Total** | **{sum(c['bien'] for c in todos['uy']['casos'].values())} de 15** | "
              f"**{sum(c['bien'] for c in todos['es']['casos'].values())} de 15** | "
              f"{sum(c['bien'] for c in ref.values())} de 15 |")
    (AQUI / "resultados" / "g1_espanol.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
