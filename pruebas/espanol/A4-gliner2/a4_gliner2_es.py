#!/usr/bin/env python3
"""A4u / A4e: GLiNER2-PII (multilingüe) sobre clinica_uy y clinica_es, con la metodología de A4m / A4s.

Mismo modelo (fastino/gliner2-privacy-filter-PII-multi), misma muestra (100 valores, semilla `a1`) y mismos umbrales.
Lo nuevo es el **idioma de las etiquetas**: GLiNER2 recibe la lista de cosas a buscar en lenguaje natural, así que se
prueba pedirlas en inglés (como en A4m) y en español.

Variantes: etiquetas_en, etiquetas_es, y las dos con _contexto (nombre de la columna delante del valor).
Las etiquetas de identificadores de EE. UU. (SSN, licencia, pasaporte) se reemplazan por genéricas (documento de
identidad, número de seguridad social, número de afiliado).

Uso:  .venv/bin/python pruebas/espanol/A4-gliner2/a4_gliner2_es.py --base clinica_uy   (o clinica_es)
Salida: resultados/<base>/a4<u|e>_columnas.csv y a4<u|e>_corrida.md
"""
import argparse
import csv
import datetime
import importlib.util
import platform
import time
from collections import Counter
from importlib.metadata import version
from pathlib import Path

import pandas as pd
import sqlalchemy as sa
import torch
from gliner2 import GLiNER2

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
_spec = importlib.util.spec_from_file_location("a4s", RAIZ / "pruebas/salud/A4-gliner2/a4_gliner2_salud.py")
a4s = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(a4s)

VERDAD = RAIZ / "pruebas" / "espanol" / "_bases" / "verdad"
BASES = {
    "clinica_uy": dict(prueba="A4u", db="clinica_uy", referencia=VERDAD / "uy" / "verdad_columnas.csv"),
    "clinica_es": dict(prueba="A4e", db="clinica_es", referencia=VERDAD / "es" / "verdad_columnas.csv"),
}
ETIQUETAS = {
    "etiquetas_en": {
        "person name": "PERSON", "date": "DATE_TIME", "location": "LOCATION", "street address": "LOCATION",
        "national identity document number": "NATIONAL_ID", "social security number": "SOCIAL_SECURITY",
        "health insurance member number": "INSURANCE_ID", "phone number": "PHONE_NUMBER",
        "email address": "EMAIL_ADDRESS", "identification number": "ID_NUMBER",
        "medical condition": "MEDICAL_CONDITION", "medication": "MEDICATION", "medical procedure": "MEDICAL_PROCEDURE",
        "lab test": "LAB_TEST", "gender": "GENDER", "nationality": "NRP", "marital status": "MARITAL_STATUS",
        "health insurance": "INSURANCE"},
    "etiquetas_es": {
        "nombre de persona": "PERSON", "fecha": "DATE_TIME", "lugar": "LOCATION", "dirección": "LOCATION",
        "número de documento de identidad": "NATIONAL_ID", "número de seguridad social": "SOCIAL_SECURITY",
        "número de afiliado al seguro de salud": "INSURANCE_ID", "número de teléfono": "PHONE_NUMBER",
        "correo electrónico": "EMAIL_ADDRESS", "número de identificación": "ID_NUMBER",
        "enfermedad o diagnóstico": "MEDICAL_CONDITION", "medicamento": "MEDICATION",
        "procedimiento médico": "MEDICAL_PROCEDURE", "análisis de laboratorio": "LAB_TEST", "sexo": "GENDER",
        "nacionalidad": "NRP", "estado civil": "MARITAL_STATUS", "prestador o seguro de salud": "INSURANCE"},
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", choices=BASES, required=True)
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--umbrales", default="0.3,0.5,0.7")
    ap.add_argument("--min-fraccion", type=float, default=0.5)
    ap.add_argument("--semilla", default="a1")
    ap.add_argument("--lote", type=int, default=32)
    a = ap.parse_args()
    cfg = BASES[a.base]
    umbrales = [float(x) for x in a.umbrales.split(",")]
    salida = AQUI / "resultados" / a.base
    salida.mkdir(parents=True, exist_ok=True)
    disp = "mps" if torch.backends.mps.is_available() else "cpu"
    modelo = GLiNER2.from_pretrained(a4s.MODELO)
    modelo.to(disp)

    ref = list(csv.DictReader(open(cfg["referencia"], encoding="utf-8")))
    eng = sa.create_engine(f"postgresql+psycopg2://postgres:postgres@127.0.0.1:55432/{cfg['db']}")
    muestras, tiempos = {}, {}
    t0 = time.time()
    with eng.connect() as conn:
        for r in ref:
            k = (r["esquema"], r["tabla"], r["columna"])
            vals = a4s.muestra_columna(conn, *k, a.n, a.semilla)
            if vals:
                muestras[k] = vals
    tiempos["muestreo"] = time.time() - t0
    print(f"[{a.base}] {len(muestras)} columnas con valores de {len(ref)}, dispositivo {disp}", flush=True)

    filas = []
    for conj, etiquetas in ETIQUETAS.items():
        for ctx in (False, True):
            variante = conj + ("_contexto" if ctx else "")
            t0 = time.time()
            for (esq, tabla, col), vals in muestras.items():
                textos = [f"{col.replace('_', ' ')}: {v}" for v in vals] if ctx else vals
                res = modelo.batch_extract_entities(textos, list(etiquetas), threshold=a4s.UMBRAL_BASE,
                                                    include_confidence=True, batch_size=a.lote)
                det = [[(e, x["confidence"]) for e, xs in r["entities"].items() for x in xs] for r in res]
                for u in umbrales:
                    con, mejores = 0, Counter()
                    for d in det:
                        ok = [(e, c) for e, c in d if c >= u]
                        if ok:
                            con += 1
                            mejores[max(ok, key=lambda z: z[1])[0]] += 1
                    frac = con / len(det)
                    ent = etiquetas[mejores.most_common(1)[0][0]] if mejores else ""
                    filas.append(dict(variante=f"{variante} umbral {u}", tabla=tabla, columna=col,
                                      marcada=frac >= a.min_fraccion, entidad=ent if frac >= a.min_fraccion else "",
                                      entidad_mas_frecuente=ent, fraccion=round(frac, 3), n_valores=len(vals)))
            tiempos[variante] = time.time() - t0
            print(f"[{a.base}] {variante}: {tiempos[variante]:.0f} s", flush=True)

    df = pd.DataFrame(filas)
    df.insert(0, "corrida", 1)
    df.insert(0, "prueba", cfg["prueba"])
    nombre = cfg["prueba"].lower()
    df.to_csv(salida / f"{nombre}_columnas.csv", index=False)
    md = [f"# {cfg['prueba']}: GLiNER2-PII sobre {cfg['db']}", "",
          f"- Corrida: {datetime.datetime.now():%Y-%m-%d %H:%M}",
          f"- Equipo: {platform.machine()}, macOS {platform.mac_ver()[0]}, Python {platform.python_version()}, "
          f"dispositivo `{disp}`",
          f"- gliner2 {version('gliner2')}, transformers {version('transformers')}, torch {version('torch')}; "
          f"modelo `{a4s.MODELO}`",
          f"- Referencia: `{cfg['referencia'].relative_to(RAIZ)}`; columnas con valores: {len(muestras)} de {len(ref)}",
          f"- Parámetros: {a.n} valores por columna, marcar con ≥{a.min_fraccion:.0%}, umbrales {a.umbrales}, "
          f"semilla `{a.semilla}`, lote {a.lote}"]
    md += [f"- Etiquetas `{k}`: " + ", ".join(v) for k, v in ETIQUETAS.items()]
    md += ["- Tiempos: " + ", ".join(f"{k} {v:.0f} s" for k, v in tiempos.items())]
    (salida / f"{nombre}_corrida.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
