#!/usr/bin/env python3
"""D2u / D2e (MOSTLY AI) y D3u / D3e (SDV HMA) sobre los subconjuntos en español (C1u / C1e, 162 pacientes, 4 tablas:
paciente, consulta, diagnostico, receta).

Pasos:
  exportar  [.venv del repo]           Parquet de entrada desde clinica_<pais>_c1_espanol (salidas_grandes/, fuera del repo)
  mostly    [../.venv, el de MOSTLY]   reusa el entrenamiento de D2m / D2s (d2_mostly_salud.entrenar) con estas tablas
  sdv       [.venv del repo]           HMASynthesizer; nombres y apellidos como PII (Faker con locale es_AR para UY,
                                       es_ES para ES: Faker no tiene es_UY), documento como id con su patrón;
                                       --restricciones agrega Inequality(fecha_inicio <= fecha_fin) en receta
  evaluar   [.venv del repo]           integridad, reglas, estadísticas, copias exactas y lo nuevo en español
                                       (documentos válidos, acentos, CIE-10 en el catálogo, coherencia geográfica)

Uso:  .venv/bin/python pruebas/espanol/D-sintesis/sintesis_es.py exportar --pais uy
      ../.venv/bin/python pruebas/espanol/D-sintesis/sintesis_es.py mostly --pais uy
      .venv/bin/python pruebas/espanol/D-sintesis/sintesis_es.py sdv --pais uy [--restricciones]
      .venv/bin/python pruebas/espanol/D-sintesis/sintesis_es.py evaluar --pais uy
Salida: resultados/<pais>.json y resultados/sintesis_espanol.md
"""
import argparse
import datetime
import json
import sys
import time
import warnings
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
GRANDES = AQUI / "salidas_grandes"
sys.path.insert(0, str(RAIZ / "pruebas/espanol/_bases"))
sys.path.insert(0, str(RAIZ / "pruebas/salud/D2-mostlyai"))
REGEX_DOC = {"uy": r"[1-6]\.[0-9]{3}\.[0-9]{3}-[0-9]", "es": r"[0-9]{8}[A-Z]"}
LOCALE = {"uy": ["es_AR"], "es": ["es_ES"]}


def guardar(pais, clave, datos):
    (AQUI / "resultados").mkdir(exist_ok=True)
    ruta = AQUI / "resultados" / f"{pais}.json"
    todo = json.loads(ruta.read_text()) if ruta.exists() else {}
    todo[clave] = {**datos, "registrado": f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}"}
    ruta.write_text(json.dumps(todo, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


def exportar(a):
    import conjuntos_es as C
    d = C.leer_pg(55432, f"clinica_{a.pais}_c1_espanol", a.pais)
    dest = GRANDES / a.pais / "entrada"
    dest.mkdir(parents=True, exist_ok=True)
    for t, df in d.items():
        df.to_parquet(dest / f"{t}.parquet", index=False)
    guardar(a.pais, "exportar", {"filas": {t: len(df) for t, df in d.items()}})
    print({t: len(df) for t, df in d.items()})


def mostly(a):
    import conjuntos_es as C
    import d2_mostly_salud as d2
    d2.GRANDES = GRANDES
    d2.RESULTADOS = AQUI / "resultados" / "mostly"
    d2.CONJUNTOS[a.pais] = dict(base=None, tablas=C.tablas(a.pais), raiz="paciente", escalones=[162])
    a.conjunto = a.pais
    d2.entrenar(a)   # termina el proceso (os._exit) al final


def sdv(a):
    warnings.filterwarnings("ignore")
    import conjuntos_es as C
    from sdv.metadata import Metadata
    from sdv.multi_table import HMASynthesizer
    tab = C.tablas(a.pais)
    real = C.leer_parquet(GRANDES / a.pais / "entrada", a.pais)
    md = Metadata()
    for t, (esq, pk, fks, cols, _) in tab.items():
        md.add_table(t)
        for c in cols:
            if c == pk or any(c == f for f, _, _ in fks):
                md.add_column(c, table_name=t, sdtype="id")
            elif c == C.DOC[a.pais]:
                md.add_column(c, table_name=t, sdtype="id", regex_format=REGEX_DOC[a.pais])
            elif c == "nombre":
                md.add_column(c, table_name=t, sdtype="first_name", pii=True)
            elif c == "primer_apellido":
                md.add_column(c, table_name=t, sdtype="last_name", pii=True)
            elif c in C.FECHAS:
                md.add_column(c, table_name=t, sdtype="datetime", datetime_format="%Y-%m-%d %H:%M:%S")
            else:
                md.add_column(c, table_name=t, sdtype="categorical")
        md.set_primary_key(pk, table_name=t)
    for t, (_, _, fks, _, _) in tab.items():
        for c, ref, _ in fks:
            md.add_relationship(parent_table_name=ref, child_table_name=t, parent_primary_key=tab[ref][1],
                                child_foreign_key=c)
    md.validate()
    NULO = "__NULO__"   # RDT falla con categóricas con nulos (ver D3m / D3s)
    ent = {}
    for t, df in real.items():
        df = df.copy()
        for c, info in md.tables[t].columns.items():
            if info["sdtype"] == "categorical" and df[c].isna().any():
                df[c] = df[c].astype(object).where(df[c].notna(), NULO)
        ent[t] = df
    t0 = time.time()
    s = HMASynthesizer(md, locales=LOCALE[a.pais])
    if a.restricciones:
        from sdv.cag import Inequality
        s.add_constraints([Inequality(low_column_name="fecha_inicio", high_column_name="fecha_fin", table_name="receta")])
    s.fit(ent)
    t_fit = time.time() - t0
    t0 = time.time()
    sint = s.sample(scale=1.0)
    t_gen = time.time() - t0
    nombre = "sdv_restr" if a.restricciones else "sdv"
    dest = GRANDES / a.pais / nombre
    dest.mkdir(parents=True, exist_ok=True)
    for t, df in sint.items():
        for c in df.columns:
            if df[c].dtype == object:
                df[c] = df[c].where(df[c] != NULO, None)
        df.to_parquet(dest / f"{t}.parquet", index=False)
    guardar(a.pais, nombre, {"segundos_entrenar": round(t_fit, 1), "segundos_generar": round(t_gen, 1),
                             "locale_faker": LOCALE[a.pais], "filas": {t: len(df) for t, df in sint.items()}})
    print(nombre, round(t_fit, 1), round(t_gen, 1), {t: len(df) for t, df in sint.items()})


def catalogo_cie(pais):
    import sqlalchemy as sa
    eng = sa.create_engine(f"postgresql+psycopg2://postgres:postgres@127.0.0.1:55432/clinica_{pais}")
    with eng.connect() as c:
        return {r[0] for r in c.execute(sa.text("select codigo from cie10"))}


CANDIDATAS = {"D2 MOSTLY AI": "sintetico_162", "D3 SDV": "sdv", "D3 SDV con restricciones": "sdv_restr"}


def evaluar(a):
    import conjuntos_es as C
    import d2_mostly_salud as d2
    tab = C.tablas(a.pais)
    real = C.leer_parquet(GRANDES / a.pais / "entrada", a.pais)
    cat = catalogo_cie(a.pais)
    res = {"real": {"reglas": C.reglas(a.pais, real), "estadisticas": C.estadisticas(a.pais, real),
                    "pais": C.chequeos_pais(a.pais, real, real, cat)}}
    for nombre, carpeta in CANDIDATAS.items():
        if not (GRANDES / a.pais / carpeta).exists():
            continue
        s = C.leer_parquet(GRANDES / a.pais / carpeta, a.pais)
        res[nombre] = {"filas": {t: len(df) for t, df in s.items()}, "integridad": d2.integridad(tab, s),
                       "reglas": C.reglas(a.pais, s), "estadisticas": C.estadisticas(a.pais, s),
                       "pais": C.chequeos_pais(a.pais, s, real, cat),
                       "copias_exactas": d2.copias({"tablas": tab}, real, s)}
    guardar(a.pais, "evaluar", res)
    print(json.dumps(res, indent=1, ensure_ascii=False, default=str))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paso", choices=["exportar", "mostly", "sdv", "evaluar"])
    ap.add_argument("--pais", choices=["uy", "es"], required=True)
    ap.add_argument("--restricciones", action="store_true")
    ap.add_argument("--max-minutos", type=float, default=5)
    a = ap.parse_args()
    {"exportar": exportar, "mostly": mostly, "sdv": sdv, "evaluar": evaluar}[a.paso](a)


if __name__ == "__main__":
    main()
