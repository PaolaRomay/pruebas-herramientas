#!/usr/bin/env python3
"""A5u / A5e: `anon.detect()` de PostgreSQL Anonymizer sobre el esquema de clinica_uy y clinica_es.

Reusa el script de A5m / A5s. PostgreSQL Anonymizer trae diccionarios en inglés (en_US, 78 nombres) y francés
(fr_FR, 94); **no trae español**. Se corren tres diccionarios:
  en_US   el que trae (lo que pasa sin configurar nada);
  fr_FR   el francés (por curiosidad: comparte raíces con el español);
  es_ES   uno propio, traducción entrada por entrada del en_US (diccionario_es.sql, 61 nombres). Mide cuánto cuesta
          extender la herramienta a otro idioma.
Cada uno con su variante _directos (solo las categorías que el diccionario marca como identificador directo).

Requiere el contenedor salud-anon con el esquema de las dos bases y el diccionario cargado (ver la ficha).
Uso:  .venv/bin/python pruebas/espanol/A5-anon-detect/a5_anon_detect_es.py --base clinica_uy   (o clinica_es)
Salida: resultados/<base>/a5<u|e>_columnas.csv y a5<u|e>_corrida.md
"""
import argparse
import importlib.util
import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
_spec = importlib.util.spec_from_file_location("a5s", RAIZ / "pruebas/salud/A5-anon-detect/a5_anon_detect_salud.py")
a5s = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(a5s)
VERDAD = RAIZ / "pruebas" / "espanol" / "_bases" / "verdad"
BASES = {
    "clinica_uy": dict(prueba="A5u", db="clinica_uy", referencia=VERDAD / "uy" / "verdad_columnas.csv"),
    "clinica_es": dict(prueba="A5e", db="clinica_es", referencia=VERDAD / "es" / "verdad_columnas.csv"),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", choices=BASES, required=True)
    a = ap.parse_args()
    a5s.BASES, a5s.AQUI = BASES, AQUI
    salida = AQUI / "resultados" / a.base
    nombre = BASES[a.base]["prueba"].lower()
    dfs, mds = [], []
    for idioma in ("en_US", "fr_FR", "es_ES"):
        sys.argv = ["a5", "--base", a.base, "--idioma", idioma]
        a5s.main()
        dfs.append(pd.read_csv(salida / f"{nombre}_columnas.csv", dtype=str, keep_default_na=False))
        mds.append((salida / f"{nombre}_corrida.md").read_text(encoding="utf-8"))
    pd.concat(dfs).to_csv(salida / f"{nombre}_columnas.csv", index=False)
    (salida / f"{nombre}_corrida.md").write_text("\n\n".join(mds), encoding="utf-8")


if __name__ == "__main__":
    main()
