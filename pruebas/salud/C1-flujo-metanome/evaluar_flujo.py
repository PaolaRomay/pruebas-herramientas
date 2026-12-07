#!/usr/bin/env python3
"""C1m-flujo: ¿el subconjunto armado con las relaciones que propone Metanome queda tan íntegro como el que usa las
relaciones mapeadas a mano?

Compara, sobre las mismas semillas de pacientes (10 % y 50 %), tres subconjuntos:
  catalogo   solo las 51 FK declaradas (lo que haría cualquier herramienta sin entender el esquema);
  metanome   FK declaradas + relaciones de Metanome con los filtros de F2m (sin conocer MIMIC);
  manual     FK declaradas + las 25 mapeadas a mano (C1m, bases mimic_c1_10 y mimic_c1_50).

Para cada relación de la verdad (las 25 no declaradas de relaciones.csv y las 2 reales que encontró Metanome fuera de
esa lista) cuenta en el destino las filas hijas cuyo padre no está y las separa en:
  rotas         el padre existe en el origen: el subconjunto rompió la relación;
  ya_huerfanas  el padre tampoco existe en el origen (huérfanas que el origen ya tenía).

Uso:  .venv/bin/python pruebas/salud/C1-flujo-metanome/evaluar_flujo.py
Salida: resultados/evaluacion.json y .md (conteos; ningún valor de MIMIC)
"""
import csv
import json
from pathlib import Path

import psycopg2

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
EXTRA = [("mimiciv_hosp.poe", "discontinued_by_poe_id", "mimiciv_hosp.poe", "poe_id"),
         ("mimiciv_icu.procedureevents", "linkorderid", "mimiciv_icu.procedureevents", "orderid")]
BASES = {p: {"catalogo": f"mimic_flujo_catalogo_{p}", "metanome": f"mimic_flujo_metanome_{p}",
             "manual": f"mimic_c1_{p}"} for p in (10, 50)}


def conectar(base):
    return psycopg2.connect(host="127.0.0.1", port=55432, user="postgres", password="postgres", dbname=base)


def verdad():
    out = []
    for r in csv.DictReader(open(RAIZ / "pruebas/_bases/evidencia/mimic-demo/relaciones.csv", encoding="utf-8")):
        if r["declarada"] == "no":
            e, t, c = r["apunta_a"].split(".")
            out.append((r["tabla"], r["columna"], f"{e}.{t}", c))
    return out + EXTRA


def q(t):
    e, n = t.split(".")
    return f'"{e}"."{n}"'


def huerfanos(cur, r):
    """Valores distintos de la hija sin padre, con la cantidad de filas de cada uno."""
    h, c, p, pc = r
    cur.execute(f'select x."{c}"::text, count(*) from {q(h)} x where x."{c}" is not null and not exists '
                f'(select 1 from {q(p)} y where y."{pc}" = x."{c}") group by 1')
    return dict(cur.fetchall())


def existen(cur, r, valores):
    if not valores:
        return set()
    _, _, p, pc = r
    cur.execute(f'select distinct "{pc}"::text from {q(p)} where "{pc}"::text = any(%s)', (list(valores),))
    return {v for (v,) in cur.fetchall()}


def filas(cur):
    cur.execute("""select sum(n_live_tup) from pg_stat_user_tables""")
    return int(cur.fetchone()[0] or 0)


def main():
    rel = verdad()
    origen = conectar("mimic_demo").cursor()
    metanome = {(r["tabla"], r["columna"], *r["apunta_a"].rsplit(".", 1)) for r in csv.DictReader(open(
        RAIZ / "pruebas/salud/F2-relaciones-herramientas/resultados/flujo_mimic/relaciones_nombre.csv",
        encoding="utf-8"))}
    res = {"relaciones_evaluadas": len(rel), "porcentajes": {}}
    for p, bases in BASES.items():
        res["porcentajes"][p] = {}
        for nombre, base in bases.items():
            con = conectar(base)
            cur = con.cursor()
            cur.execute("select count(*) from pg_constraint where contype = 'f'")
            fk = cur.fetchone()[0]
            detalle, tot_rotas, tot_ya, rel_rotas = [], 0, 0, 0
            for r in rel:
                hu = huerfanos(cur, r)
                en_origen = existen(origen, r, hu.keys())
                rotas = sum(n for v, n in hu.items() if v in en_origen)
                ya = sum(n for v, n in hu.items() if v not in en_origen)
                tot_rotas += rotas
                tot_ya += ya
                rel_rotas += rotas > 0
                detalle.append({"relacion": f"{r[0]}.{r[1]} -> {r[2]}.{r[3]}",
                                "la_usa_metanome": r in metanome or (r[0], r[1], r[2], r[3]) in metanome,
                                "filas_rotas": rotas, "filas_ya_huerfanas": ya})
            cur.execute("select coalesce(sum(c), 0) from (select (xpath('/row/c/text()', query_to_xml("
                        "format('select count(*) as c from %I.%I', schemaname, relname), false, true, '')))[1]"
                        "::text::bigint c from pg_stat_user_tables) t")
            n_filas = int(cur.fetchone()[0])
            cur.execute("select count(*) from mimiciv_hosp.patients")
            pacientes = cur.fetchone()[0]
            con.close()
            res["porcentajes"][p][nombre] = {"base": base, "pacientes": pacientes, "filas": n_filas,
                                             "fk_recreadas": fk, "relaciones_rotas": rel_rotas,
                                             "filas_rotas": tot_rotas, "filas_ya_huerfanas": tot_ya,
                                             "detalle": detalle}
    (AQUI / "resultados").mkdir(exist_ok=True)
    (AQUI / "resultados" / "evaluacion.json").write_text(json.dumps(res, indent=2, ensure_ascii=False),
                                                        encoding="utf-8")
    md = ["# C1m-flujo: integridad del subconjunto según de dónde salen las relaciones", "",
          f"Relaciones evaluadas: {len(rel)} (25 no declaradas mapeadas + 2 reales que encontró Metanome).", "",
          "| % semilla | Relaciones usadas | Pacientes | Filas | FK recreadas | Relaciones rotas | Filas rotas | "
          "Huérfanas que ya estaban |", "|---|---|---|---|---|---|---|---|"]
    for p, d in res["porcentajes"].items():
        for nombre, x in d.items():
            md.append(f"| {p} | {nombre} | {x['pacientes']} | {x['filas']} | {x['fk_recreadas']} | "
                      f"{x['relaciones_rotas']} de {len(rel)} | {x['filas_rotas']} | {x['filas_ya_huerfanas']} |")
    md += ["", "## Relaciones rotas (filas), por subconjunto", ""]
    for p, d in res["porcentajes"].items():
        for nombre, x in d.items():
            rotas = [f"{y['relacion']}: {y['filas_rotas']}" for y in x["detalle"] if y["filas_rotas"]]
            md.append(f"- **{p} % {nombre}:** " + ("; ".join(rotas) if rotas else "ninguna"))
    (AQUI / "resultados" / "evaluacion.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
