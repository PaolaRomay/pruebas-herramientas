#!/usr/bin/env python3
"""Etapa 2 (texto libre): corre una herramienta sobre un corpus y guarda los fragmentos detectados.

Herramientas y configuraciones:
  presidio:en_defecto   AnalyzerEngine() sin configurar (inglés).
  presidio:es_defecto   es_core_news_lg + reconocedores predefinidos para español.
  presidio:es_pais      es_defecto + teléfonos de la región del país (UY o ES) y, solo en Uruguay, el reconocedor de
                        cédula de A1u (la lección de la etapa 1: cada país carga sus reconocedores).
  gliner2:es            GLiNER2-PII multilingüe con etiquetas de datos personales en español (A4u / A4e); el texto
                        se parte en trozos de hasta 600 caracteres (por líneas y oraciones) y se corrigen las
                        posiciones.
  llm:gemma             Gemma 4 12B local (Ollama): devuelve en JSON los fragmentos tal como aparecen en el texto;
                        se ubican en el texto buscando todas sus apariciones. En uy / es van 10 observaciones por
                        consulta.
Se guarda todo con su score (si la herramienta lo da) para evaluar con varios umbrales. Al LLM se le saca la
puntuación final de cada fragmento («Madrid.» -> «Madrid») antes de ubicarlo.
Por tiempo (~38 s por documento), el LLM corre sobre los primeros 100 documentos de MEDDOCAN (--max-docs 100); la
evaluación compara las tres herramientas sobre ese mismo subconjunto y, sin el LLM, sobre los 250.

Uso:  .venv/bin/python pruebas/espanol/AT-texto-libre/detectar.py --herramienta presidio:es_pais --corpus meddocan
Salida: salidas_grandes/pred_<herramienta>_<config>_<corpus>.jsonl  y una línea en salidas_grandes/tiempos.jsonl
"""
import argparse
import importlib.util
import json
import re
import time
from pathlib import Path

import requests

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
SG = AQUI / "salidas_grandes"

ETIQUETAS_GLINER = {
    "nombre de persona": "PERSONA", "fecha": "FECHA", "edad": "EDAD", "dirección": "DIRECCION",
    "ciudad, provincia o país": "LUGAR", "código postal": "LUGAR", "hospital o centro de salud": "CENTRO",
    "número de documento de identidad": "DOCUMENTO", "número de identificación": "ID", "número de teléfono": "TELEFONO",
    "correo electrónico": "CORREO", "profesión": "PROFESION",
}

PROMPT_LLM = """Sos una herramienta de anonimización de textos clínicos en español. Encontrá TODOS los datos que
permitan identificar a una persona (paciente, familiar o profesional) según el RGPD y la Ley 18.331: nombres y
apellidos; fechas (de nacimiento, de consulta, de ingreso, de alta…); edades; direcciones, calles, ciudades,
provincias o departamentos, códigos postales y países; hospitales y centros de salud; números de documento,
de historia clínica, de afiliación o seguro, de colegiado o de registro profesional; teléfonos y fax; correos
electrónicos; profesiones; nombres de familiares.

Devolvé cada dato copiado EXACTAMENTE como aparece en el texto (mismas mayúsculas, tildes y signos), con su tipo:
PERSONA, FECHA, EDAD, DIRECCION, LUGAR, CENTRO, DOCUMENTO, ID, TELEFONO, CORREO, PROFESION u OTRO.
No incluyas diagnósticos, medicamentos ni resultados clínicos. Si no hay datos, devolvé la lista vacía."""

ESQ_UNO = {"type": "object", "required": ["datos"], "properties": {"datos": {"type": "array", "items": {
    "type": "object", "required": ["texto", "tipo"], "properties": {"texto": {"type": "string"},
                                                                     "tipo": {"type": "string"}}}}}}
ESQ_LOTE = {"type": "object", "required": ["textos"], "properties": {"textos": {"type": "array", "items": {
    "type": "object", "required": ["id", "datos"], "properties": {"id": {"type": "string"},
                                                                  "datos": ESQ_UNO["properties"]["datos"]}}}}}


def leer(corpus):
    return [json.loads(l) for l in open(SG / f"corpus_{corpus}.jsonl", encoding="utf-8")]


# ------------------------------------------------------------------ Presidio

def presidio(config, corpus, docs):
    spec = importlib.util.spec_from_file_location("a1e", RAIZ / "pruebas/espanol/A1-presidio/a1_presidio_es.py")
    a1e = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(a1e)
    from presidio_analyzer.predefined_recognizers import PhoneRecognizer
    if config == "en_defecto":
        an, idioma = a1e.motor("en_defecto"), "en"
    else:
        an, idioma = a1e.motor("es_defecto"), "es"
        if config == "es_pais":
            reg = an.registry
            reg.remove_recognizer("PhoneRecognizer")
            region = ("UY",) if corpus == "uy" else ("ES",)
            reg.add_recognizer(PhoneRecognizer(supported_language="es", supported_regions=region,
                                               context=["teléfono", "telefono", "celular", "móvil", "tel"]))
            if corpus == "uy":
                reg.add_recognizer(a1e.CedulaUyRecognizer())
    out = []
    for d in docs:
        rs = an.analyze(d["texto"], language=idioma)
        out.append({"id": d["id"], "spans": [{"inicio": r.start, "fin": r.end, "tipo": r.entity_type,
                                              "score": round(r.score, 3)} for r in rs]})
    return out


# ------------------------------------------------------------------ GLiNER2

def trozos(texto, maximo=600):
    """Parte por líneas y, si una línea es larga, por oraciones. Devuelve (inicio, trozo)."""
    res = []
    for m in re.finditer(r"[^\n]+", texto):
        ini, linea = m.start(), m.group()
        if len(linea) <= maximo:
            res.append((ini, linea))
            continue
        actual_ini, actual = ini, ""
        for o in re.finditer(r"[^.!?;]+[.!?;]*\s*", linea):
            if actual and len(actual) + len(o.group()) > maximo:
                res.append((actual_ini, actual))
                actual_ini, actual = ini + o.start(), ""
            actual += o.group()
        if actual:
            res.append((actual_ini, actual))
    return res


def gliner(config, corpus, docs):
    import torch
    from gliner2 import GLiNER2
    modelo = GLiNER2.from_pretrained("fastino/gliner2-privacy-filter-PII-multi")
    modelo.to("mps" if torch.backends.mps.is_available() else "cpu")
    pedazos = [(i, ini, t) for i, d in enumerate(docs) for ini, t in trozos(d["texto"])]
    res = modelo.batch_extract_entities([t for _, _, t in pedazos], list(ETIQUETAS_GLINER), threshold=0.3,
                                        include_confidence=True, include_spans=True, batch_size=16)
    spans = [[] for _ in docs]
    for (i, ini, t), r in zip(pedazos, res):
        for et, xs in r["entities"].items():
            for x in xs:
                spans[i].append({"inicio": ini + x["start"], "fin": ini + x["end"], "tipo": ETIQUETAS_GLINER[et],
                                 "score": round(x["confidence"], 3)})
    return [{"id": d["id"], "spans": s} for d, s in zip(docs, spans)]


# ------------------------------------------------------------------ LLM

def ubicar(texto, fragmentos):
    """Busca todas las apariciones de cada fragmento devuelto por el LLM. Los que no aparecen se cuentan aparte."""
    spans, no_aparecen = [], 0
    for f in fragmentos:
        t = f["texto"].strip().rstrip(".,;: ").strip()
        if not t:
            continue
        encontrados = [m.start() for m in re.finditer(re.escape(t), texto)]
        if not encontrados:
            no_aparecen += 1
        for ini in encontrados:
            spans.append({"inicio": ini, "fin": ini + len(t), "tipo": f["tipo"].upper(), "score": 1.0})
    return spans, no_aparecen


def preguntar(prompt, formato, modelo):
    r = requests.post("http://127.0.0.1:11434/api/chat", timeout=1800, json=dict(
        model=modelo, stream=False, think=False, format=formato, keep_alive="30m",
        options={"temperature": 0, "seed": 1, "num_ctx": 12288},
        messages=[{"role": "user", "content": prompt}]))
    r.raise_for_status()
    return json.loads(r.json()["message"]["content"])


def llm(config, corpus, docs, modelo="gemma4:12b-it-qat", lote=10):
    out, no_aparecen, invalidas = [], 0, 0
    if corpus == "meddocan":
        for k, d in enumerate(docs, 1):
            try:
                datos = preguntar(f"{PROMPT_LLM}\n\nTexto:\n{d['texto']}", ESQ_UNO, modelo)["datos"]
            except (json.JSONDecodeError, KeyError, requests.RequestException):
                datos, invalidas = [], invalidas + 1
            spans, na = ubicar(d["texto"], datos)
            no_aparecen += na
            out.append({"id": d["id"], "spans": spans})
            if k % 25 == 0:
                print(f"  {k}/{len(docs)}", flush=True)
    else:
        for k in range(0, len(docs), lote):
            grupo = docs[k:k + lote]
            cuerpo = "\n".join(f"[{d['id']}] {d['texto']}" for d in grupo)
            p = (f"{PROMPT_LLM}\n\nTe paso {len(grupo)} textos, cada uno con su id entre corchetes. Devolvé una "
                 f"entrada por texto, con su id.\n\n{cuerpo}")
            try:
                r = {str(x["id"]).strip("[]"): x["datos"] for x in preguntar(p, ESQ_LOTE, modelo)["textos"]}
            except (json.JSONDecodeError, KeyError, requests.RequestException):
                r, invalidas = {}, invalidas + 1
            for d in grupo:
                spans, na = ubicar(d["texto"], r.get(d["id"], []))
                no_aparecen += na
                out.append({"id": d["id"], "spans": spans})
            print(f"  {k + len(grupo)}/{len(docs)}", flush=True)
    return out, {"fragmentos_no_encontrados_en_el_texto": no_aparecen, "respuestas_invalidas": invalidas}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--herramienta", required=True,
                    choices=["presidio:en_defecto", "presidio:es_defecto", "presidio:es_pais", "gliner2:es",
                             "llm:gemma"])
    ap.add_argument("--corpus", required=True, choices=["meddocan", "uy", "es"])
    ap.add_argument("--max-docs", type=int, default=0, help="solo los primeros N documentos (0 = todos)")
    a = ap.parse_args()
    herr, config = a.herramienta.split(":")
    docs = leer(a.corpus)
    if a.max_docs:
        docs = docs[:a.max_docs]
    t0 = time.time()
    extra = {}
    if herr == "presidio":
        pred = presidio(config, a.corpus, docs)
    elif herr == "gliner2":
        pred = gliner(config, a.corpus, docs)
    else:
        pred, extra = llm(config, a.corpus, docs)
    dt = time.time() - t0
    with open(SG / f"pred_{herr}_{config}_{a.corpus}.jsonl", "w", encoding="utf-8") as f:  # noqa
        for p in pred:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    reg = {"herramienta": herr, "config": config, "corpus": a.corpus, "documentos": len(docs),
           "segundos": round(dt, 1), **extra}
    with open(SG / "tiempos.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(reg, ensure_ascii=False) + "\n")
    print(json.dumps(reg, ensure_ascii=False))


if __name__ == "__main__":
    main()
