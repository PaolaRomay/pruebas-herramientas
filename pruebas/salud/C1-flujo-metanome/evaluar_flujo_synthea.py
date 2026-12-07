#!/usr/bin/env python3
"""C1s-flujo: el mismo flujo sobre Synthea con todas las FK borradas (base synthea_sin_fk).

Verdad: las 40 FK que declara el cargador en synthea_p1000, más claims_transactions.placeofservice ->
organizations.id (relación real, no declarada, que Metanome encuentra pero ningún filtro de nombre deja pasar).

Subconjuntos (misma semilla, 10 % de los pacientes):
  ninguna    sin relaciones (lo que haría una herramienta que solo lee el catálogo, que ahora está vacío);
  nombre     relaciones de Metanome con el filtro de F2m (fijado sobre MIMIC);
  ampliado   relaciones de Metanome con el filtro ampliado (nombre o nombre de la tabla);
  referencia synthea_c1_10 (C1s): FK declaradas en el catálogo.

Uso:  .venv/bin/python pruebas/salud/C1-flujo-metanome/evaluar_flujo_synthea.py
Salida: resultados/evaluacion_synthea.json y .md
"""
import json
from pathlib import Path

from evaluar_flujo import conectar, existen, huerfanos

AQUI = Path(__file__).resolve().parent
EXTRA = [("synthea.claims_transactions", "placeofservice", "synthea.organizations", "id")]
BASES = {"ninguna": "synthea_flujo_ninguna_10", "nombre": "synthea_flujo_nombre_10",
         "ampliado": "synthea_flujo_ampliado_10", "referencia (FK declaradas)": "synthea_c1_10"}
MANIFIESTOS = {"ninguna": AQUI / "resultados/synthea_sinfk_ninguna_10", "nombre": AQUI / "resultados/synthea_sinfk_nombre_10",
               "ampliado": AQUI / "resultados/synthea_sinfk_ampliado_10",
               "referencia (FK declaradas)": AQUI.parent / "C1-subconjunto/resultados/synthea_c1_10"}


def verdad(cur):
    cur.execute("""
        select n.nspname || '.' || c.relname, a.attname, pn.nspname || '.' || pc.relname, pa.attname
        from pg_constraint k join pg_class c on c.oid = k.conrelid join pg_namespace n on n.oid = c.relnamespace
        join pg_class pc on pc.oid = k.confrelid join pg_namespace pn on pn.oid = pc.relnamespace
        join pg_attribute a on a.attrelid = k.conrelid and a.attnum = k.conkey[1]
        join pg_attribute pa on pa.attrelid = k.confrelid and pa.attnum = k.confkey[1]
        where k.contype = 'f' order by 1, 2""")
    return cur.fetchall() + EXTRA


def main():
    origen = conectar("synthea_p1000").cursor()
    rel = verdad(origen)
    res = {"relaciones_evaluadas": len(rel), "subconjuntos": {}}
    for nombre, base in BASES.items():
        cur = conectar(base).cursor()
        cur.execute("select count(*) from synthea.patients")
        pacientes = cur.fetchone()[0]
        filas = json.loads((MANIFIESTOS[nombre] / "manifiesto.json").read_text())["filas"]["subconjunto"]
        detalle, tot, rotas_rel = [], 0, 0
        for r in rel:
            hu = huerfanos(cur, r)
            en_origen = existen(origen, r, hu.keys())
            rotas = sum(n for v, n in hu.items() if v in en_origen)
            tot += rotas
            rotas_rel += rotas > 0
            detalle.append({"relacion": f"{r[0]}.{r[1]} -> {r[2]}.{r[3]}", "filas_rotas": rotas})
        cur.execute("select count(*) from pg_constraint where contype = 'f'")
        res["subconjuntos"][nombre] = {"base": base, "pacientes": pacientes, "filas": filas, "fk_en_destino": cur.fetchone()[0],
                                       "relaciones_rotas": rotas_rel, "filas_rotas": tot, "detalle": detalle}
    (AQUI / "resultados").mkdir(exist_ok=True)
    (AQUI / "resultados" / "evaluacion_synthea.json").write_text(json.dumps(res, indent=2, ensure_ascii=False),
                                                                encoding="utf-8")
    md = ["# C1s-flujo: Synthea sin FK declaradas", "",
          f"Relaciones evaluadas: {len(rel)} (40 FK del cargador + placeofservice).", "",
          "| Relaciones usadas | Pacientes | Filas del subconjunto | Relaciones rotas | Filas rotas |", "|---|---|---|---|---|"]
    for n, x in res["subconjuntos"].items():
        md.append(f"| {n} | {x['pacientes']} | {x['filas']} | {x['relaciones_rotas']} de {len(rel)} | {x['filas_rotas']} |")
    md += [""]
    for n, x in res["subconjuntos"].items():
        rotas = [f"{y['relacion']}: {y['filas_rotas']}" for y in x["detalle"] if y["filas_rotas"]]
        md.append(f"- **{n}:** " + ("; ".join(rotas) if rotas else "ninguna"))
    (AQUI / "resultados" / "evaluacion_synthea.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
