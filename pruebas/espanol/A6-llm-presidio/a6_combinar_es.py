#!/usr/bin/env python3
"""A6u / A6e: combinación del LLM local (A2u / A2e) y Presidio (A1u / A1e) sobre clinica_uy y clinica_es.

Las mismas reglas que A6m / A6s (intersección, unión, cascada), sin volver a correr ninguna herramienta:
  - LLM: A2 con la política del país (`pais_a2b` y `pais_a2a`);
  - Presidio: A1 `es_config structured:most_common umbral 0.0` (la configuración equivalente a la elegida en A6m /
    A6s, fijada antes de ver los resultados en español).
En la cascada, los formatos fuertes suman la cédula uruguaya y el DNI / NIE (reconocedores con dígito o letra de
control).

Uso:  .venv/bin/python pruebas/espanol/A6-llm-presidio/a6_combinar_es.py
Salida: resultados/<base>/a6<u|e>_columnas.csv
"""
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
ES = AQUI.parent
PRESIDIO = "es_config structured:most_common umbral 0.0"
FUERTES = {"EMAIL_ADDRESS", "PHONE_NUMBER", "CREDIT_CARD", "IP_ADDRESS", "UY_CEDULA", "ES_NIF", "ES_NIE"}


def main():
    for base, s in (("clinica_uy", "u"), ("clinica_es", "e")):
        p = pd.read_csv(ES / "A1-presidio" / "resultados" / base / f"a1{s}_columnas.csv", keep_default_na=False)
        p = p[p.variante == PRESIDIO][["tabla", "columna", "marcada", "entidad"]]
        p["marcada"] = p.marcada.astype(str).str.lower() == "true"
        filas = []
        for llm in ("pais_a2b", "pais_a2a"):
            l = pd.read_csv(ES / "A2-llm-local" / "resultados" / base / f"a2{s}_{llm}_columnas.csv",
                            keep_default_na=False)
            l = l[l.corrida.astype(int) == 1][["tabla", "columna", "marcada", "entidad"]]
            l["marcada"] = l.marcada.astype(str).str.lower() == "true"
            x = l.merge(p, on=["tabla", "columna"], suffixes=("_llm", "_pre"))
            fuerte = x.entidad_pre.isin(FUERTES) & x.marcada_pre
            reglas = {"interseccion": x.marcada_llm & x.marcada_pre,
                      "union": x.marcada_llm | x.marcada_pre,
                      "cascada": x.marcada_llm | fuerte}
            for nombre, marc in reglas.items():
                ent = x.entidad_llm.where(x.marcada_llm, x.entidad_pre).where(marc, "")
                filas.append(pd.DataFrame(dict(prueba=f"A6{s}", variante=f"{nombre} ({llm} + presidio)", corrida=1,
                                               tabla=x.tabla, columna=x.columna, marcada=marc, entidad=ent,
                                               marcada_llm=x.marcada_llm, marcada_presidio=x.marcada_pre,
                                               entidad_presidio=x.entidad_pre)))
        out = AQUI / "resultados" / base
        out.mkdir(parents=True, exist_ok=True)
        pd.concat(filas).to_csv(out / f"a6{s}_columnas.csv", index=False)
        print(base, sum(len(f) for f in filas), "filas")


if __name__ == "__main__":
    main()
