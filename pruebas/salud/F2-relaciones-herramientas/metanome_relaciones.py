#!/usr/bin/env python3
"""Relaciones candidatas de cualquier base PostgreSQL con Metanome (BINDER) y filtros simples, sin conocer el esquema.

Es el primer paso del flujo «entender el esquema → extraer un subconjunto»: la salida tiene el mismo formato que
pruebas/_bases/evidencia/mimic-demo/relaciones.csv y se le pasa a C1-subconjunto/subconjunto_salud.py.

Pasos:
  1. exporta cada tabla de los esquemas pedidos a CSV (fuera del repo, salidas_grandes/<base>/csv);
  2. corre BINDER (Metanome CLI 1.1.0, Java 21 en Docker) y obtiene las dependencias de inclusión unarias (IND);
  3. perfila las columnas en PostgreSQL (única y sin nulos; con algún valor) y aplica los filtros:
       clave          la columna padre es única y sin nulos, y la hija tiene algún valor;
       nombre         además, el nombre de la hija es igual al de la padre o termina en él
                      (admit_provider_id -> provider_id); es el filtro de F2m, fijado sobre MIMIC;
       nombre_tabla   además, el nombre de la hija (o de la padre) nombra a la tabla padre: sin «_id»/«id» final,
                      la hija termina en el nombre de la tabla en singular (patient -> patients.id,
                      supervisingproviderid -> providers.id). Agregado al ver Synthea (ver la ficha).
       ampliado       clave y (nombre o nombre_tabla).
  4. escribe un CSV de relaciones por filtro, con «declarada» según el catálogo (solo para medir; los filtros no lo
     miran).

Uso:  .venv/bin/python pruebas/salud/F2-relaciones-herramientas/metanome_relaciones.py <base> <esq1,esq2> <salida>
      (salida: carpeta de resultados, relativa a este archivo; ahí van los CSV de relaciones y un resumen.json)
"""
import csv
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import psycopg2

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
JARS = (RAIZ.parent / "herramientas-externas" / "metanome").resolve()
IMAGEN_JAVA = "eclipse-temurin:21-jre"
FILTROS = ("todas", "clave", "nombre", "nombre_tabla", "ampliado")


def conectar(base):
    return psycopg2.connect(host="127.0.0.1", port=55432, user="postgres", password="postgres", dbname=base)


def exportar(cur, base, esquemas, dir_csv):
    dir_csv.mkdir(parents=True, exist_ok=True)
    cur.execute("""select n.nspname, c.relname from pg_class c join pg_namespace n on n.oid = c.relnamespace
                   where c.relkind in ('r', 'p') and not c.relispartition and n.nspname = any(%s) order by 1, 2""",
                (list(esquemas),))
    tablas = cur.fetchall()
    for e, t in tablas:
        with open(dir_csv / f"{e}__{t}.csv", "wb") as f:   # «.» corta el nombre en Metanome: se usa «__»
            subprocess.run(["docker", "exec", "-i", "pagila-db", "psql", "-U", "postgres", "-d", base, "-X", "-q",
                            "-c", f'copy "{e}"."{t}" to stdout with csv header'], stdout=f, check=True)
    return [f"{e}.{t}" for e, t in tablas]


def binder(trabajo):
    archivos = sorted(p.name for p in (trabajo / "csv").glob("*.csv"))
    (trabajo / "archivos.txt").write_text("".join(f"csv/{a}\n" for a in archivos))
    (trabajo / "tmp").mkdir(exist_ok=True)
    t0 = time.time()
    subprocess.run(["docker", "run", "--rm", "-v", f"{JARS}:/m:ro", "-v", f"{trabajo}:/w", "-w", "/w", IMAGEN_JAVA,
                    "java", "-Xmx4g", "-cp", "/m/metanome-cli-1.1.0.jar:/m/BINDERFile-0.0.2-SNAPSHOT.jar",
                    "de.metanome.cli.App", "--algorithm", "de.metanome.algorithms.binder.BINDERFile.BINDERFile",
                    "--files", "load:archivos.txt", "--file-key", "INPUT_GENERATOR", "--separator", ",", "--header",
                    "--algorithm-config", "TEMP_FOLDER_PATH:/w/tmp", "-o", "file:binder"],
                   check=True, capture_output=True)
    return time.time() - t0


def leer_inds(trabajo):
    out = set()
    for l in open(trabajo / "results" / "binder_inds", encoding="utf-8"):
        d = json.loads(l)
        a, b = d["dependant"]["columnIdentifiers"], d["referenced"]["columnIdentifiers"]
        if len(a) != 1:
            continue
        k = (a[0]["tableIdentifier"].replace("__", "."), a[0]["columnIdentifier"],
             b[0]["tableIdentifier"].replace("__", "."), b[0]["columnIdentifier"])
        if (k[0], k[1]) != (k[2], k[3]):
            out.add(k)
    return out


def perfiles(cur, columnas):
    p = {}
    for t, c in sorted(columnas):
        e, n = t.split(".")
        cur.execute(f'select count(*), count("{c}"), count(distinct "{c}") from "{e}"."{n}"')
        filas, no_nulos, distintos = cur.fetchone()
        p[(t, c)] = {"filas": filas, "nulos": filas - no_nulos, "distintos": distintos,
                     "unica": filas > 0 and no_nulos == filas and distintos == filas, "con_valores": no_nulos > 0}
    return p


def sin_id(nombre):
    return re.sub(r"_?id$", "", nombre.lower())


def singular(tabla):
    t = tabla.split(".")[-1].lower()
    return t[:-1] if t.endswith("s") else t


def por_nombre(k):
    return k[1] == k[3] or k[1].endswith("_" + k[3]) or k[1].endswith(k[3])


def por_nombre_tabla(k):
    hija = sin_id(k[1])
    return bool(hija) and hija.endswith(singular(k[2])) and k[3].lower() in ("id", sin_id(k[3]) + "_id", k[1])


def declaradas(cur, esquemas):
    cur.execute("""
        select n.nspname || '.' || c.relname, a.attname, pn.nspname || '.' || pc.relname, pa.attname
        from pg_constraint k join pg_class c on c.oid = k.conrelid join pg_namespace n on n.oid = c.relnamespace
        join pg_class pc on pc.oid = k.confrelid join pg_namespace pn on pn.oid = pc.relnamespace
        join pg_attribute a on a.attrelid = k.conrelid and a.attnum = k.conkey[1]
        join pg_attribute pa on pa.attrelid = k.confrelid and pa.attnum = k.confkey[1]
        where k.contype = 'f' and n.nspname = any(%s)""", (list(esquemas),))
    return set(cur.fetchall())


def main():
    base, esquemas, salida = sys.argv[1], sys.argv[2].split(","), AQUI / sys.argv[3]
    trabajo = AQUI / "salidas_grandes" / base
    salida.mkdir(parents=True, exist_ok=True)
    con = conectar(base)
    cur = con.cursor()
    t0 = time.time()
    tablas = exportar(cur, base, esquemas, trabajo / "csv")
    t_exp = time.time() - t0
    t_binder = binder(trabajo)
    inds = leer_inds(trabajo)
    t1 = time.time()
    prof = perfiles(cur, {(k[0], k[1]) for k in inds} | {(k[2], k[3]) for k in inds})
    sel = {"todas": inds}
    sel["clave"] = {k for k in inds if prof[(k[2], k[3])]["unica"] and prof[(k[0], k[1])]["con_valores"]}
    sel["nombre"] = {k for k in sel["clave"] if por_nombre(k)}
    sel["nombre_tabla"] = {k for k in sel["clave"] if por_nombre_tabla(k)}
    sel["ampliado"] = sel["nombre"] | sel["nombre_tabla"]
    t_filtros = time.time() - t1
    decl = declaradas(cur, esquemas)
    for f in FILTROS[1:]:
        with open(salida / f"relaciones_{f}.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["tabla", "columna", "apunta_a", "declarada", "filas", "nulos", "distintos", "huerfanas",
                        "se_cumple"])
            for k in sorted(sel[f]):
                p = prof[(k[0], k[1])]
                w.writerow([k[0], k[1], f"{k[2]}.{k[3]}", "sí" if k in decl else "no", p["filas"], p["nulos"],
                            p["distintos"], 0, "sí"])
    resumen = {"base": base, "esquemas": esquemas, "tablas": len(tablas),
               "csv_mb": round(sum(p.stat().st_size for p in (trabajo / "csv").glob("*.csv")) / 2**20, 1),
               "segundos": {"exportar": round(t_exp, 1), "binder_con_docker": round(t_binder, 1),
                            "perfilar_y_filtrar": round(t_filtros, 1)},
               "fk_declaradas": len(decl),
               "propuestas": {f: len(sel[f]) for f in FILTROS},
               "declaradas_encontradas": {f: len(sel[f] & decl) for f in FILTROS}}
    (salida / "resumen.json").write_text(json.dumps(resumen, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(resumen, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
