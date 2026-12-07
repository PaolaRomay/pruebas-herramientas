#!/usr/bin/env python3
"""Etapa 2 (texto libre): arma los tres corpus de prueba con su verdad en un formato común.

Corpus:
  meddocan   conjunto de prueba de MEDDOCAN (250 casos clínicos de España, anotados a mano, CC BY 4.0).
  uy, es     `consulta.observaciones` de clinica_uy y clinica_es: muestra de 400 consultas por base (orden md5 con
             semilla fija), con y sin datos personales en la proporción de la base (~55 % con datos).
Formato (una línea por documento):  {"corpus", "id", "texto", "spans": [{"inicio", "fin", "tipo"}]}
Se escribe en salidas_grandes/ (fuera del repo); el repo guarda solo métricas.

Uso:  .venv/bin/python pruebas/espanol/AT-texto-libre/preparar.py
"""
import json
from pathlib import Path

import psycopg2

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
SALIDA = AQUI / "salidas_grandes"
MEDDOCAN = RAIZ / "data" / "meddocan" / "extraido" / "meddocan" / "test" / "brat"
N_CLINICA = 400


def meddocan():
    docs = []
    for txt in sorted(MEDDOCAN.glob("*.txt")):
        texto = txt.read_text(encoding="utf-8")
        spans = []
        for linea in txt.with_suffix(".ann").read_text(encoding="utf-8").splitlines():
            if not linea.startswith("T"):
                continue
            _, info, frag = linea.split("\t")
            tipo, ini, fin = info.split(" ")
            ini, fin = int(ini), int(fin)
            assert texto[ini:fin] == frag, (txt.name, frag)
            spans.append({"inicio": ini, "fin": fin, "tipo": tipo})
        docs.append({"corpus": "meddocan", "id": txt.stem, "texto": texto, "spans": spans})
    return docs


def clinica(pais):
    verdad = {}
    for l in open(RAIZ / "pruebas/espanol/_bases/salidas_grandes" / pais / "verdad_texto.jsonl", encoding="utf-8"):
        d = json.loads(l)
        verdad[d["id"]] = [{"inicio": s["inicio"], "fin": s["fin"], "tipo": s["tipo"]} for s in d["spans"]]
    c = psycopg2.connect(host="127.0.0.1", port=55432, user="postgres", password="postgres", dbname=f"clinica_{pais}")
    with c.cursor() as cur:
        cur.execute("select id_consulta, observaciones from consulta order by md5(id_consulta::text || 'at') "
                    "limit %s", (N_CLINICA,))
        filas = cur.fetchall()
    c.close()
    docs = []
    for i, texto in filas:
        for s in verdad[i]:
            assert 0 <= s["inicio"] < s["fin"] <= len(texto)
        docs.append({"corpus": pais, "id": str(i), "texto": texto, "spans": verdad[i]})
    return docs


def main():
    SALIDA.mkdir(exist_ok=True)
    for nombre, docs in (("meddocan", meddocan()), ("uy", clinica("uy")), ("es", clinica("es"))):
        with open(SALIDA / f"corpus_{nombre}.jsonl", "w", encoding="utf-8") as f:
            for d in docs:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")
        n_spans = sum(len(d["spans"]) for d in docs)
        con = sum(1 for d in docs if d["spans"])
        chars = sum(len(d["texto"]) for d in docs)
        print(f"{nombre}: {len(docs)} documentos ({con} con datos), {n_spans} fragmentos, {chars} caracteres")


if __name__ == "__main__":
    main()
