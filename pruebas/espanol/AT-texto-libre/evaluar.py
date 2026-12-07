#!/usr/bin/env python3
"""Etapa 2 (texto libre): evalúa las predicciones de detectar.py contra la verdad, fragmento por fragmento.

Métricas (sin importar el tipo, porque cada herramienta usa su propia lista de tipos):
  exacta     un fragmento predicho es acierto si coincide exactamente (inicio y fin) con uno de la verdad.
  parcial    un fragmento predicho es acierto si se solapa con alguno de la verdad; un fragmento de la verdad está
             encontrado si algún predicho lo solapa.
  caracteres recall = parte de los caracteres de datos personales que queda tapada por alguna predicción (lo que
             importa para anonimizar); precisión = parte de los caracteres tapados que eran datos personales.
  por tipo   recall parcial por tipo de la verdad (los tipos de MEDDOCAN o los del generador).
  alarmas    en los documentos sin ningún dato (uy, es): cuántos tienen alguna predicción.
Umbrales: Presidio 0, 0,4 y 0,6; GLiNER2 0,3, 0,5 y 0,7; el LLM no da score (umbral único).
Conjuntos: uy, es, meddocan (250, sin el LLM) y meddocan100 (los primeros 100, todas las herramientas).

Uso:  .venv/bin/python pruebas/espanol/AT-texto-libre/evaluar.py
Salida: resultados/metricas.csv, resultados/recall_por_tipo.csv y resultados/resumen.md
"""
import json
from collections import defaultdict
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
SG = AQUI / "salidas_grandes"
RES = AQUI / "resultados"
UMBRALES = {"presidio": (0.0, 0.4, 0.6), "gliner2": (0.3, 0.5, 0.7), "llm": (0.0,)}


def leer(p):
    return {d["id"]: d for d in (json.loads(l) for l in open(p, encoding="utf-8"))}


def evaluar(docs, pred, umbral):
    tp_ex = n_pred = n_gold = tp_pred_par = gold_enc = 0
    car_gold = car_cub = car_pred = car_pred_ok = 0
    por_tipo = defaultdict(lambda: [0, 0])
    alarmas = sin_datos = 0
    for i, d in docs.items():
        gold = [(s["inicio"], s["fin"], s["tipo"]) for s in d["spans"]]
        ps = {(s["inicio"], s["fin"]) for s in pred.get(i, {"spans": []})["spans"] if s["score"] >= umbral}
        n_pred += len(ps)
        n_gold += len(gold)
        gset = {(a, b) for a, b, _ in gold}
        tp_ex += len(ps & gset)
        tp_pred_par += sum(1 for a, b in ps if any(a < gb and ga < b for ga, gb, _ in gold))
        for ga, gb, t in gold:
            hit = any(a < gb and ga < b for a, b in ps)
            gold_enc += hit
            por_tipo[t][0] += hit
            por_tipo[t][1] += 1
        cub = set()
        for a, b in ps:
            cub.update(range(a, b))
        g = set()
        for a, b, _ in gold:
            g.update(range(a, b))
        car_gold += len(g)
        car_cub += len(g & cub)
        car_pred += len(cub)
        car_pred_ok += len(g & cub)
        if not gold:
            sin_datos += 1
            alarmas += bool(ps)

    def f1(p, r):
        return 2 * p * r / (p + r) if p + r else 0.0
    p_ex = tp_ex / n_pred if n_pred else 0.0
    r_ex = tp_ex / n_gold if n_gold else 0.0
    p_par = tp_pred_par / n_pred if n_pred else 0.0
    r_par = gold_enc / n_gold if n_gold else 0.0
    pc = car_pred_ok / car_pred if car_pred else 0.0
    rc = car_cub / car_gold if car_gold else 0.0
    m = dict(fragmentos_verdad=n_gold, fragmentos_predichos=n_pred,
             precision_exacta=p_ex, recall_exacto=r_ex, f1_exacto=f1(p_ex, r_ex),
             precision_parcial=p_par, recall_parcial=r_par, f1_parcial=f1(p_par, r_par),
             precision_caracteres=pc, recall_caracteres=rc, f1_caracteres=f1(pc, rc),
             docs_sin_datos=sin_datos, alarmas_en_docs_sin_datos=alarmas)
    return m, {t: (h, n) for t, (h, n) in por_tipo.items()}


def main():
    RES.mkdir(exist_ok=True)
    corpus = {"uy": leer(SG / "corpus_uy.jsonl"), "es": leer(SG / "corpus_es.jsonl"),
              "meddocan": leer(SG / "corpus_meddocan.jsonl")}
    primeros = list(corpus["meddocan"])[:100]
    corpus["meddocan100"] = {i: corpus["meddocan"][i] for i in primeros}
    tiempos = {}
    if (SG / "tiempos.jsonl").exists():
        for l in open(SG / "tiempos.jsonl"):
            t = json.loads(l)
            tiempos[(t["herramienta"], t["config"], t["corpus"])] = t
    filas, tipos = [], []
    for p in sorted(SG.glob("pred_*.jsonl")):
        partes = p.stem.split("_")
        herr, config, nombre = partes[1], "_".join(partes[2:-1]), partes[-1]
        pred = leer(p)
        conjuntos = [nombre] if nombre != "meddocan" else (["meddocan100"] if len(pred) <= 100
                                                           else ["meddocan", "meddocan100"])
        for c in conjuntos:
            docs = corpus[c]
            if not set(docs) <= set(pred):
                continue
            for u in UMBRALES[herr]:
                m, pt = evaluar(docs, pred, u)
                t = tiempos.get((herr, config, nombre), {})
                seg = t.get("segundos")
                filas.append(dict(corpus=c, herramienta=herr, config=config, umbral=u, **m,
                                  segundos_por_doc=round(seg / t["documentos"], 2) if seg else None,
                                  no_encontrados_llm=t.get("fragmentos_no_encontrados_en_el_texto")))
                for tipo, (h, n) in pt.items():
                    tipos.append(dict(corpus=c, herramienta=herr, config=config, umbral=u, tipo=tipo,
                                      encontrados=h, total=n, recall=h / n))
    df = pd.DataFrame(filas)
    df.to_csv(RES / "metricas.csv", index=False, float_format="%.4f")
    pd.DataFrame(tipos).to_csv(RES / "recall_por_tipo.csv", index=False, float_format="%.4f")

    md = ["# Etapa 2: detección en texto libre (resumen generado por evaluar.py)", "",
          "Mejor umbral por herramienta y configuración, según el F1 de caracteres.", ""]
    for c in ("uy", "es", "meddocan100", "meddocan"):
        d = df[df.corpus == c]
        if d.empty:
            continue
        mejor = d.sort_values("f1_caracteres", ascending=False).groupby(["herramienta", "config"]).head(1)
        md += [f"## {c}", "", "| Herramienta | Config | Umbral | F1 exacto | P / R parcial | P / R caracteres | "
               "F1 caracteres | Alarmas sin datos | s/doc |", "|---|---|---|---|---|---|---|---|---|"]
        for r in mejor.sort_values("f1_caracteres", ascending=False).itertuples():
            alarmas = f"{r.alarmas_en_docs_sin_datos}/{r.docs_sin_datos}" if r.docs_sin_datos else "—"
            md.append(f"| {r.herramienta} | {r.config} | {r.umbral:g} | {r.f1_exacto:.2f} | "
                      f"{r.precision_parcial:.2f} / {r.recall_parcial:.2f} | "
                      f"{r.precision_caracteres:.2f} / {r.recall_caracteres:.2f} | **{r.f1_caracteres:.2f}** | "
                      f"{alarmas} | {r.segundos_por_doc if r.segundos_por_doc is not None else '—'} |")
        md.append("")
    (RES / "resumen.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
