#!/usr/bin/env python3
"""Prueba A3: reconocedor propio de la cédula de identidad uruguaya en Presidio.

Presidio no trae un reconocedor de la cédula uruguaya. Esta prueba agrega uno (`UyCiRecognizer`: tres
formatos más validación del dígito verificador) y mide cuánto mejora la detección, con y sin
validación y con y sin palabras de contexto.

Pagila no tiene cédulas, así que se arma un conjunto etiquetado y reproducible (semilla fija):
  - positivos: 100 cédulas válidas en tres formatos (1.234.567-2, 1234567-2, 12345678);
  - negativos: 700 números que se les parecen (teléfonos móviles y fijos, códigos postales, montos, fechas
    y números de 8 dígitos);
  - informativo: 100 cédulas con el dígito verificador mal (un error de tipeo; sigue siendo un dato personal).
Cada valor se prueba suelto (como en una columna) y dentro de una frase en español (como en un texto libre).
Además se cuentan las falsas alarmas sobre las columnas reales de Pagila, que no tienen cédulas.

Uso (desde la raíz del repo, con el entorno activado y la base levantada):
    python pruebas/A3-presidio-cedula/a3_cedula.py
"""
import argparse
import datetime
import platform
import random
import re
import sys
import time
from collections import Counter
from importlib.metadata import version
from pathlib import Path

import pandas as pd
import sqlalchemy as sa
from presidio_analyzer import AnalyzerEngine, BatchAnalyzerEngine, Pattern, PatternRecognizer

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
URL_DB = "postgresql+psycopg2://postgres:postgres@127.0.0.1:55432/pagila"
ENTIDAD = "UY_CI"
PESOS = [2, 9, 8, 7, 6, 3, 4]
CONTEXTO = ["cédula", "cedula", "ci", "c.i.", "c.i", "documento", "identidad", "identificación", "identificacion"]
# Presidio busca las palabras de contexto como subcadenas: «ci» se activa con operaCIón, preCIo, espeCIal...
CONTEXTO_SIN_CI = [w for w in CONTEXTO if w not in ("ci", "c.i.", "c.i")]


def dv_ci(cuerpo7):
    """Dígito verificador de una cédula uruguaya de 7 dígitos (pesos 2987634)."""
    s = sum(int(d) * p for d, p in zip(f"{int(cuerpo7):07d}", PESOS))
    return (10 - s % 10) % 10


def ci_valida(texto):
    d = re.sub(r"\D", "", texto)
    return len(d) == 8 and dv_ci(d[:7]) == int(d[7])


class UyCiRecognizer(PatternRecognizer):
    """Cédula uruguaya: x.xxx.xxx-x, xxxxxxx-x o xxxxxxxx (8 dígitos). Con `checksum`, valida el dígito.
    `contexto`: None (sin palabras de contexto), "con_ci" (lista completa) o "sin_ci" (sin la palabra «ci»)."""

    def __init__(self, checksum=True, contexto=None):
        patrones = [
            # límites de palabra: sin ellos, marcaba 8 dígitos dentro de un UUID (…ede97128601b)
            Pattern("ci_puntos_guion", r"(?<![\w.])\d\.\d{3}\.\d{3}-\d(?!\w)", 0.6),
            Pattern("ci_guion", r"(?<![\w.\-])\d{7}-\d(?!\w)", 0.4),
            # un punto o coma pegado al número sí se admite («con cédula 1234567-2, pidió»); solo se excluye
            # cuando es separador decimal o de miles (1.234.567,89)
            Pattern("ci_8_digitos", r"(?<![\w\-])(?<!\d[.,])\d{8}(?![\w\-]|[.,]\d)", 0.1),
        ]
        super().__init__(supported_entity=ENTIDAD, patterns=patrones, supported_language="en",
                         context={"con_ci": CONTEXTO, "sin_ci": CONTEXTO_SIN_CI}.get(contexto),
                         name=f"UyCi(checksum={checksum},contexto={contexto})")
        self.checksum = checksum

    def validate_result(self, pattern_text):
        return ci_valida(pattern_text) if self.checksum else None


# ---------------------------------------------------------------- conjunto etiquetado
def formatear(cuerpo, dv, formato):
    c = f"{cuerpo:07d}"
    if formato == "puntos_guion":
        return f"{c[0]}.{c[1:4]}.{c[4:]}-{dv}"
    if formato == "guion":
        return f"{c}-{dv}"
    return f"{c}{dv}"


def generar(semilla):
    r = random.Random(semilla)
    filas = []

    def agregar(cat, valor, etiqueta, formato="", info=False):
        filas.append(dict(categoria=cat, formato=formato, etiqueta=etiqueta, informativo=info, valor=valor))

    for i in range(100):
        cuerpo = r.randint(1_000_000, 6_000_000)
        f = ("puntos_guion", "guion", "plano")[i % 3]
        agregar("ci_valida", formatear(cuerpo, dv_ci(cuerpo), f), 1, f)
    for i in range(100):
        cuerpo = r.randint(1_000_000, 6_000_000)
        mal = (dv_ci(cuerpo) + r.randint(1, 9)) % 10
        f = ("puntos_guion", "guion", "plano")[i % 3]
        agregar("ci_mal_digitada", formatear(cuerpo, mal, f), 1, f, info=True)
    for i in range(100):
        a, b = r.randint(100, 999), r.randint(100, 999)
        agregar("telefono_movil", r.choice([f"09{a % 10} {b} {r.randint(100, 999)}", f"09{a % 10}{b}{r.randint(100, 999)}",
                                            f"+598 9{a % 10} {b} {r.randint(100, 999)}"]), 0)
    for i in range(100):
        n = f"{r.randint(2000, 2999)}{r.randint(1000, 9999)}"
        agregar("telefono_fijo", n if i % 2 else f"{n[:4]} {n[4:]}", 0)
    for i in range(100):
        agregar("codigo_postal", f"{r.randint(10000, 99999)}", 0)
    for i in range(100):
        ent = f"{r.randint(1, 9_999_999):,}".replace(",", ".")
        agregar("monto", f"{ent},{r.randint(0, 99):02d}", 0)
    for i in range(100):
        agregar("fecha", f"{r.randint(1, 28):02d}/{r.randint(1, 12):02d}/{r.randint(2015, 2026)}", 0)
    for i in range(100):
        agregar("fecha_iso", f"{r.randint(2015, 2026)}-{r.randint(1, 12):02d}-{r.randint(1, 28):02d}", 0)
    for i in range(100):
        agregar("numero_8_digitos", f"{r.randint(10_000_000, 99_999_999)}", 0)
    return filas


PLANTILLAS = {
    "ci_con_contexto": ["Cédula de identidad: {v}", "C.I. {v}", "CI {v}", "Documento {v}", "Identificación del cliente: {v}",
                        "El titular, con cédula {v}, pidió el cambio."],
    "neutro": ["Se registró el número {v} en el sistema.", "Valor {v} cargado.", "Dato: {v}"],
    "telefono": ["Teléfono: {v}", "Llamar al {v}", "Contacto {v}"],
    "codigo_postal": ["Código postal {v}", "CP {v}"],
    "monto": ["Total {v}", "Importe {v}"],
    "fecha": ["Fecha: {v}", "Vence el {v}"],
    "fecha_iso": ["Fecha: {v}", "Vence el {v}"],
    "numero_8_digitos": ["Orden {v}", "Número de operación {v}", "Se registró el número {v} en el sistema."],
}
CAT_PLANT = {"telefono_movil": "telefono", "telefono_fijo": "telefono"}


def armar(filas, semilla):
    r = random.Random(semilla + 1)
    out = []
    for i, f in enumerate(filas):
        v = f["valor"]
        out.append(dict(f, conjunto="columna", texto=v, ini=0, fin=len(v), contexto="no"))
        if f["categoria"] in ("ci_valida", "ci_mal_digitada"):
            ctx = "si" if i % 2 == 0 else "no"
            plant = r.choice(PLANTILLAS["ci_con_contexto" if ctx == "si" else "neutro"])
        else:
            ctx = "no"
            plant = r.choice(PLANTILLAS[CAT_PLANT.get(f["categoria"], f["categoria"])])
        t = plant.format(v=v)
        k = t.index(v)
        out.append(dict(f, conjunto="texto", texto=t, ini=k, fin=k + len(v), contexto=ctx))
    return pd.DataFrame(out)


# ---------------------------------------------------------------- evaluación
VARIANTES = {
    "V0 Presidio por defecto": None,
    "V1 regex sin dígito, sin contexto": dict(checksum=False, contexto=None),
    "V2 regex sin dígito, contexto con «ci»": dict(checksum=False, contexto="con_ci"),
    "V3 regex sin dígito, contexto sin «ci»": dict(checksum=False, contexto="sin_ci"),
    "V4 regex con dígito, sin contexto": dict(checksum=True, contexto=None),
    "V5 regex con dígito, contexto con «ci»": dict(checksum=True, contexto="con_ci"),
}


def analizar(df, cfg, batch_cache):
    motor = AnalyzerEngine()
    if cfg is not None:
        motor.registry.add_recognizer(UyCiRecognizer(**cfg))
    batch = BatchAnalyzerEngine(analyzer_engine=motor)
    res = []
    for texto, rs in zip(df["texto"], batch.analyze_iterator(list(df["texto"]), language="en", batch_size=32)):
        res.append([(x.entity_type, x.start, x.end, x.score) for x in rs])
    return res


def solapa(a, b, c, d):
    return a < d and c < b


def predicciones(df, res, umbral):
    pred, otra = [], []
    for (_, row), rs in zip(df.iterrows(), res):
        hit = [e for e, s, f, sc in rs if sc >= umbral and solapa(s, f, row.ini, row.fin)]
        pred.append(ENTIDAD in hit)
        otra.append(next((e for e in hit if e != ENTIDAD), ""))
    return pred, otra


def metricas(y, p):
    tp = sum(1 for a, b in zip(y, p) if a == 1 and b)
    fn = sum(1 for a, b in zip(y, p) if a == 1 and not b)
    fp = sum(1 for a, b in zip(y, p) if a == 0 and b)
    tn = sum(1 for a, b in zip(y, p) if a == 0 and not b)
    pr = tp / (tp + fp) if tp + fp else 0.0
    rc = tp / (tp + fn) if tp + fn else 0.0
    return tp, fp, fn, tn, pr, rc, (2 * pr * rc / (pr + rc) if pr + rc else 0.0)


def muestras_pagila(n, semilla):
    verdad = pd.read_csv(RAIZ / "data" / "columnas_sensibles_borrador.csv", dtype=str).fillna("")
    eng = sa.create_engine(URL_DB)
    vals = []
    with eng.connect() as c:
        for _, f in verdad.iterrows():
            t, col = f["tabla"], f["columna"]
            tipo = c.execute(sa.text("select data_type from information_schema.columns where table_schema='public' "
                                     "and table_name=:t and column_name=:c"), {"t": t, "c": col}).scalar()
            if tipo in (None, "bytea"):
                continue
            q = sa.text(f'select "{col}"::text from public."{t}" where "{col}" is not null and "{col}"::text <> \'\' '
                        f'order by md5("{col}"::text || :s) limit :n')
            for (v,) in c.execute(q, {"s": semilla, "n": n}):
                vals.append((f"{t}.{col}", v))
    return pd.DataFrame(vals, columns=["columna", "texto"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--semilla", type=int, default=2026)
    ap.add_argument("--umbrales", default="0,0.4,0.6")
    ap.add_argument("--n-pagila", type=int, default=200)
    ap.add_argument("--salida", default=str(AQUI / "resultados"))
    a = ap.parse_args()
    umbrales = [float(x) for x in a.umbrales.split(",")]
    sal = Path(a.salida); sal.mkdir(parents=True, exist_ok=True)
    (AQUI / "datos").mkdir(exist_ok=True)

    # el validador contra ejemplos conocidos, antes de medir nada
    for v, ok in (("1.234.567-2", True), ("1234567-2", True), ("12345672", True), ("1.234.567-3", False)):
        assert ci_valida(v) == ok, v
    df = armar(generar(a.semilla), a.semilla)
    df.to_csv(AQUI / "datos" / "a3_conjunto_etiquetado.csv", index=False)
    print(f"conjunto: {len(df)} muestras ({(df.conjunto == 'columna').sum()} sueltas, {(df.conjunto == 'texto').sum()} en frase)")

    filas, otras, tiempos, detalles = [], Counter(), {}, []
    for nombre, cfg in VARIANTES.items():
        t0 = time.time()
        res = analizar(df, cfg, None)
        tiempos[nombre] = time.time() - t0
        for u in umbrales:
            pred, otra = predicciones(df, res, u)
            d = df.assign(pred=pred, otra=otra, umbral=u, variante=nombre)
            principal = d[~d.informativo]
            for conj in ("columna", "texto"):
                x = principal[principal.conjunto == conj]
                tp, fp, fn, tn, pr, rc, f1 = metricas(list(x.etiqueta), list(x.pred))
                mal = d[(d.categoria == "ci_mal_digitada") & (d.conjunto == conj)]
                filas.append(dict(variante=nombre, conjunto=conj, umbral=u, TP=tp, FP=fp, FN=fn, TN=tn,
                                  precision=round(pr, 3), recall=round(rc, 3), F1=round(f1, 3),
                                  ci_mal_digitada_detectadas=f"{int(mal.pred.sum())}/{len(mal)}"))
            detalles.append(d)
            if u == umbrales[0] and cfg is None:
                pos = d[(d.categoria == "ci_valida")]
                otras.update(pos[pos.otra != ""].otra)
    res_df = pd.DataFrame(filas)
    res_df.to_csv(sal / "a3_resultados.csv", index=False)
    det = pd.concat(detalles)
    # falsas alarmas por categoría y recall por formato / contexto (umbral 0.4)
    u0 = 0.4 if 0.4 in umbrales else umbrales[0]
    d4 = det[det.umbral == u0]
    fpcat = (d4[(d4.etiqueta == 0)].groupby(["variante", "conjunto", "categoria"]).pred.sum().reset_index(name="falsas_alarmas"))
    fpcat.to_csv(sal / "a3_falsas_alarmas_por_categoria.csv", index=False)
    recfmt = (d4[(d4.categoria == "ci_valida")].groupby(["variante", "conjunto", "formato", "contexto"]).pred
              .agg(["sum", "count"]).reset_index())
    recfmt["recall"] = (recfmt["sum"] / recfmt["count"]).round(3)
    recfmt.to_csv(sal / "a3_recall_por_formato.csv", index=False)

    # falsas alarmas sobre las columnas reales de Pagila (no tienen cédulas: todo lo que marque es un error)
    pg = muestras_pagila(a.n_pagila, "a3")
    pg_rows = []
    for nombre, cfg in VARIANTES.items():
        if cfg is None:
            continue
        pg["ini"], pg["fin"] = 0, pg.texto.str.len()
        motor = AnalyzerEngine(); motor.registry.add_recognizer(UyCiRecognizer(**cfg))
        rs = BatchAnalyzerEngine(analyzer_engine=motor).analyze_iterator(list(pg.texto), language="en", batch_size=32)
        for (col, v), r_ in zip(zip(pg.columna, pg.texto), rs):
            for u in umbrales:
                if any(x.entity_type == ENTIDAD and x.score >= u for x in r_):
                    pg_rows.append(dict(variante=nombre, umbral=u, columna=col, valor=v))
    pgd = pd.DataFrame(pg_rows, columns=["variante", "umbral", "columna", "valor"])
    pgd.to_csv(sal / "a3_pagila_falsas_alarmas.csv", index=False)
    pg_res = (pgd.groupby(["variante", "umbral"]).size().reindex(
        pd.MultiIndex.from_product([[v for v in VARIANTES if VARIANTES[v] is not None], umbrales], names=["variante", "umbral"]),
        fill_value=0).reset_index(name="falsas_alarmas"))

    # resumen en Markdown
    L = []
    L.append("# A3: reconocedor de cédula uruguaya en Presidio\n")
    L.append(f"Corrida: {datetime.datetime.now():%Y-%m-%d %H:%M}\n")
    L.append("## Entorno\n")
    L.append(f"- Equipo: {platform.machine()}, macOS {platform.mac_ver()[0]}, Python {platform.python_version()}")
    L.append(f"- presidio-analyzer {version('presidio-analyzer')}, spaCy {version('spacy')}, modelo en_core_web_lg {version('en-core-web-lg')}, "
             f"pandas {version('pandas')}")
    L.append(f"- Conjunto etiquetado: {len(df)} muestras, semilla {a.semilla}; idioma de análisis `en` (no hay modelo en español instalado)")
    L.append(f"- Falsas alarmas sobre Pagila: {a.n_pagila} valores por columna, {pg.columna.nunique()} columnas, {len(pg)} valores\n")
    L.append("## Resultados (precisión y recall sobre positivos válidos y negativos; la cédula mal digitada va aparte)\n")
    L.append("| Variante | Conjunto | Umbral | TP | FP | FN | Precisión | Recall | F1 | CI mal digitadas detectadas |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for _, r in res_df.iterrows():
        L.append(f"| {r.variante} | {r.conjunto} | {r.umbral} | {r.TP} | {r.FP} | {r.FN} | {r.precision} | {r.recall} | {r.F1} | {r.ci_mal_digitada_detectadas} |")
    L.append("\n## Falsas alarmas sobre Pagila (columnas reales, sin cédulas)\n")
    L.append("| Variante | Umbral | Valores marcados como cédula |")
    L.append("|---|---|---|")
    for _, r in pg_res.iterrows():
        L.append(f"| {r.variante} | {r.umbral} | {int(r.falsas_alarmas)} |")
    L.append(f"\n## Presidio por defecto sobre las cédulas válidas: qué etiqueta les pone (umbral {umbrales[0]})\n")
    L.append(", ".join(f"{k}: {v}" for k, v in otras.most_common()) or "ninguna")
    L.append("\n## Tiempo de análisis (todas las muestras)\n")
    L.append(", ".join(f"{k}: {v:.1f} s" for k, v in tiempos.items()))
    L.append("\nDetalle: `a3_resultados.csv`, `a3_falsas_alarmas_por_categoria.csv`, `a3_recall_por_formato.csv`, "
             "`a3_pagila_falsas_alarmas.csv`. Datos: `../datos/a3_conjunto_etiquetado.csv`.")
    (sal / "a3_resumen.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    sys.exit(main())
