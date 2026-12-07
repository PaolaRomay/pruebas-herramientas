#!/usr/bin/env python3
"""A1u / A1e: Presidio sobre las bases en español (clinica_uy, clinica_es), con la metodología de A1m / A1s.

Tres configuraciones, para separar qué aporta cada cosa:
  en_defecto   AnalyzerEngine() tal cual (modelo en inglés): lo que pasa si no se configura nada.
  es_defecto   modelo es_core_news_lg y reconocedores predefinidos para español (incluye ES_NIF y ES_NIE).
  es_config    es_defecto + teléfonos de Uruguay y España (PhoneRecognizer con regiones UY y ES) + reconocedor
               propio de cédula uruguaya con dígito verificador (UY_CEDULA).
Variantes (como A1): manual, manual_contexto (nombre de la columna delante) y structured:<estrategia>; umbrales 0,
0,4 y 0,6. Mismo formato de salida que las pruebas A*.

Uso:
  .venv/bin/python pruebas/espanol/A1-presidio/a1_presidio_es.py --base clinica_uy
  .venv/bin/python pruebas/espanol/A1-presidio/a1_presidio_es.py --base clinica_es
Salida: resultados/<base>/a1<u|e>_columnas.csv y a1<u|e>_corrida.md
"""
import argparse
import csv
import datetime
import importlib.util
import platform
import sys
import time
from pathlib import Path

import pandas as pd
import sqlalchemy as sa
from presidio_analyzer import AnalyzerEngine, BatchAnalyzerEngine, Pattern, PatternRecognizer, RecognizerRegistry
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_analyzer.predefined_recognizers import PhoneRecognizer
from presidio_structured import PandasAnalysisBuilder

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(RAIZ / "pruebas" / "espanol" / "_bases"))
import datos_pais  # noqa: E402

_spec = importlib.util.spec_from_file_location("a1s", RAIZ / "pruebas/salud/A1-presidio/a1_presidio_salud.py")
a1s = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(a1s)

VERDAD = RAIZ / "pruebas" / "espanol" / "_bases" / "verdad"
BASES = {
    "clinica_uy": dict(prueba="A1u", db="clinica_uy", referencia=VERDAD / "uy" / "verdad_columnas.csv"),
    "clinica_es": dict(prueba="A1e", db="clinica_es", referencia=VERDAD / "es" / "verdad_columnas.csv"),
}
ESTRATEGIAS = ("most_common", "highest_confidence", "mixed")


class CedulaUyRecognizer(PatternRecognizer):
    """Cédula uruguaya: 1.234.567-8, 1234567-8 o 12345678, validada con el dígito verificador."""

    PATRONES = [
        Pattern("ci_puntos", r"\b\d{1}\.\d{3}\.\d{3}-\d\b", 0.6),
        Pattern("ci_guion", r"\b\d{6,7}-\d\b", 0.5),
        Pattern("ci_corrida", r"\b\d{7,8}\b", 0.05),
    ]
    CONTEXTO = ["cédula", "cedula", "ci", "c.i.", "documento", "identidad"]

    def __init__(self):
        super().__init__(supported_entity="UY_CEDULA", patterns=self.PATRONES, context=self.CONTEXTO,
                         supported_language="es")

    def validate_result(self, pattern_text):
        return datos_pais.cedula_valida(pattern_text)


def motor(config):
    if config == "en_defecto":
        return AnalyzerEngine()
    nlp = NlpEngineProvider(nlp_configuration={
        "nlp_engine_name": "spacy", "models": [{"lang_code": "es", "model_name": "es_core_news_lg"}]}).create_engine()
    reg = RecognizerRegistry(supported_languages=["es"])
    reg.load_predefined_recognizers(languages=["es"], nlp_engine=nlp)
    if config == "es_config":
        reg.remove_recognizer("PhoneRecognizer")
        reg.add_recognizer(PhoneRecognizer(supported_language="es", supported_regions=("UY", "ES"),
                                           context=["teléfono", "telefono", "celular", "móvil", "movil", "tel"]))
        reg.add_recognizer(CedulaUyRecognizer())
    return AnalyzerEngine(nlp_engine=nlp, registry=reg, supported_languages=["es"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", choices=BASES, required=True)
    ap.add_argument("--configs", default="en_defecto,es_defecto,es_config")
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--n-estructurado", type=int, default=100)
    ap.add_argument("--umbrales", default="0,0.4,0.6")
    ap.add_argument("--min-fraccion", type=float, default=0.5)
    ap.add_argument("--semilla", default="a1")
    a = ap.parse_args()
    cfg = BASES[a.base]
    umbrales = [float(x) for x in a.umbrales.split(",")]
    salida = AQUI / "resultados" / a.base
    salida.mkdir(parents=True, exist_ok=True)

    ref = list(csv.DictReader(open(cfg["referencia"], encoding="utf-8")))
    eng = sa.create_engine(f"postgresql+psycopg2://postgres:postgres@127.0.0.1:55432/{cfg['db']}")
    filas, tiempos, avisos, muestras = [], {}, [], {}
    t0 = time.time()
    with eng.connect() as conn:
        for r in ref:
            k = (r["esquema"], r["tabla"], r["columna"])
            vals = a1s.muestra_columna(conn, *k, a.n, a.semilla)
            if vals:
                muestras[k] = vals
        por_tabla = {}
        for (esq, tabla, col) in muestras:
            por_tabla.setdefault((esq, tabla), []).append(col)
        dfs = {k: a1s.muestra_tabla(conn, *k, cols, a.n_estructurado, a.semilla) for k, cols in por_tabla.items()}
    tiempos["muestreo"] = time.time() - t0
    print(f"[{a.base}] {len(muestras)} columnas con valores de {len(ref)}", flush=True)

    for config in a.configs.split(","):
        idioma = "en" if config == "en_defecto" else "es"
        an = motor(config)
        batch = BatchAnalyzerEngine(analyzer_engine=an)
        for variante in ("manual", "manual_contexto"):
            t0 = time.time()
            for (esq, tabla, col), vals in muestras.items():
                textos = vals if variante == "manual" else [f"{col.replace('_', ' ')}: {v}" for v in vals]
                det = [[(x.entity_type, x.score) for x in rs]
                       for rs in batch.analyze_iterator(textos, language=idioma, batch_size=64)]
                for u in umbrales:
                    frac, ent = a1s.resumir(det, u)
                    filas.append(dict(variante=f"{config} {variante} umbral {u}", tabla=tabla, columna=col,
                                      marcada=frac >= a.min_fraccion, entidad=ent, fraccion=round(frac, 3),
                                      n_valores=len(vals)))
            tiempos[f"{config} {variante}"] = time.time() - t0
            print(f"[{a.base}] {config} {variante}: {tiempos[f'{config} {variante}']:.0f} s", flush=True)
        t0 = time.time()
        for u in umbrales:
            b = PandasAnalysisBuilder(analyzer=an, analyzer_score_threshold=u)
            for est in ESTRATEGIAS:
                for (esq, tabla), cols in por_tabla.items():
                    try:
                        mapa = b.generate_analysis(dfs[(esq, tabla)], n=a.n_estructurado, language=idioma,
                                                   selection_strategy=est).entity_mapping
                    except Exception as e:
                        avisos.append(f"{config} structured:{est} {tabla} umbral {u}: {type(e).__name__}: "
                                      f"{str(e)[:120]}")
                        mapa = {}
                    for col in cols:
                        filas.append(dict(variante=f"{config} structured:{est} umbral {u}", tabla=tabla,
                                          columna=col, marcada=col in mapa, entidad=mapa.get(col, ""),
                                          fraccion="", n_valores=len(dfs[(esq, tabla)])))
        tiempos[f"{config} structured"] = time.time() - t0
        print(f"[{a.base}] {config} structured: {tiempos[f'{config} structured']:.0f} s", flush=True)

    df = pd.DataFrame(filas)
    df.insert(0, "corrida", 1)
    df.insert(0, "prueba", cfg["prueba"])
    nombre = cfg["prueba"].lower()
    df.to_csv(salida / f"{nombre}_columnas.csv", index=False)
    md = [f"# {cfg['prueba']}: Presidio sobre {cfg['db']}", "",
          f"- Corrida: {datetime.datetime.now():%Y-%m-%d %H:%M}",
          f"- Equipo: {platform.machine()}, macOS {platform.mac_ver()[0]}, Python {platform.python_version()}",
          f"- presidio-analyzer {a1s.ver('presidio-analyzer')}, presidio-structured {a1s.ver('presidio-structured')}, "
          f"spaCy {a1s.ver('spacy')}, en_core_web_lg {a1s.ver('en-core-web-lg')}, "
          f"es_core_news_lg {a1s.ver('es-core-news-lg')}",
          f"- Referencia: `{cfg['referencia'].relative_to(RAIZ)}`; columnas con valores: {len(muestras)} de {len(ref)}",
          f"- Configuraciones: {a.configs}",
          f"- Parámetros: {a.n} valores por columna (manual), {a.n_estructurado} filas por tabla (structured), "
          f"marcar con ≥{a.min_fraccion:.0%}, umbrales {a.umbrales}, semilla `{a.semilla}`",
          "- Tiempos: " + ", ".join(f"{k} {v:.0f} s" for k, v in tiempos.items())]
    if avisos:
        md += ["", "## Avisos", ""] + [f"- {x}" for x in avisos]
    (salida / f"{nombre}_corrida.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
