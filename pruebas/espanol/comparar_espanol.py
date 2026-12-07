#!/usr/bin/env python3
"""Comparador de detección (función A) para las bases en español: clinica_uy y clinica_es.

Igual que pruebas/salud/comparar_salud.py (reusa scripts/comparar_deteccion.py sin modificarlo), con la verdad de
pruebas/espanol/_bases/verdad/<pais>/verdad_columnas.csv y prefijos de entidad para los identificadores de cada país.

Uso:  .venv/bin/python pruebas/espanol/comparar_espanol.py --base clinica_uy   (o clinica_es)
Salida: resultados_comparados/espanol/<base>/
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import comparar_deteccion as cd  # noqa: E402

DOC = ("UY_CEDULA", "ES_NIF", "ES_NIE", "NATIONAL_ID", "DOCUMENTO", "ID_NUMBER")
PREFIJOS = {
    "person": ("PERSON", "NAME", "FIRST_NAME", "LAST_NAME", "GIVEN_NAME", "SURNAME", "FIRSTNAME"),
    "date_time": ("DATE_TIME", "DATE", "TIME", "BIRTH_DATE"),
    "location": ("LOCATION", "ADDRESS", "GPE", "CITY", "STREET"),
    "phone_number": ("PHONE",),
    "email_address": ("EMAIL", "PHONE_EMAIL"),
    "uy_cedula": DOC,
    "es_nif": DOC,
    "nrp": ("NRP", "NATIONALITY", "DEMOGRAFICO"),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", choices=["clinica_uy", "clinica_es"], required=True)
    a = ap.parse_args()
    pais = a.base.split("_")[1]

    def leer_referencia(ruta):
        df = pd.read_csv(ruta, dtype=str).fillna("")
        df["verdad"] = df["sensible"].str.strip().str.lower()
        df["categoria"] = df["entidad_esperada"].str.strip().str.lower()
        return df[["tabla", "columna", "verdad", "categoria"]]

    cd.leer_referencia = leer_referencia
    cd.descubrir = lambda carpeta: sorted(Path(carpeta).glob(f"A*/resultados/{a.base}/*_columnas.csv"))
    cd.PREFIJOS_ESPERADOS = PREFIJOS
    sys.argv = ["comparar_deteccion.py",
                "--referencia", str(AQUI / "_bases" / "verdad" / pais / "verdad_columnas.csv"),
                "--excluir", "", "--pruebas", str(AQUI),
                "--salida", str(RAIZ / "resultados_comparados" / "espanol" / a.base)]
    cd.main()


if __name__ == "__main__":
    main()
