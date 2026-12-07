#!/usr/bin/env python3
"""E3u / E3e y F1u / F1e: el evaluador de E3m / E3s y las consultas de utilidad de F1m / F1s, sobre las salidas en
español de B1u / B1e (anonimizadas) y D2 / D3 (sintéticas), con la misma vara.

Real = el subconjunto C1u / C1e (162 pacientes, el que se anonimizó y con el que se entrenaron los sintetizadores).
Control = los 410 pacientes de control de la base entera (nunca entraron en el subconjunto).

E3 (bloques de e3_salud.py, reusados):
  1. integridad, reglas de la clínica (las de la etapa 6) y CIE-10 en el catálogo;
  2. calidad: SDMetrics QualityReport multitabla;
  3. privacidad del registro «paciente» (sexo, edad, departamento / provincia, prestador, nacionalidad, estado
     civil; secreto: capítulo CIE-10 del primer diagnóstico): Anonymeter (singling out, linkability, inference)
     y DCR;
  4. riesgo con ARX: pacientes únicos y riesgo máximo por los cuasi-identificadores.
F1: 15 consultas de negocio de la clínica (conjuntos_es.consultas_negocio), comparadas con la real con los umbrales de
F1m (error relativo <= 20 %, top 10 con >= 5 coincidencias, variación total <= 0,2).

Uso:  .venv/bin/python pruebas/espanol/E3-F1-evaluacion/e3f1_es.py --pais uy
Salida: resultados/<pais>.json y resultados/<pais>.md (solo conteos y métricas)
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
sys.path.insert(0, str(RAIZ / "pruebas/espanol/_bases"))
sys.path.insert(0, str(RAIZ / "pruebas/salud/D2-mostlyai"))
sys.path.insert(0, str(RAIZ / "pruebas/salud/D3-sdv"))
sys.path.insert(0, str(RAIZ / "pruebas/salud/B3-arx"))
sys.path.insert(0, str(RAIZ / "pruebas/salud/E3-evaluador"))
sys.path.insert(0, str(RAIZ / "pruebas/salud/F1-utilidad"))
import conjuntos_es as C  # noqa: E402
import d2_mostly_salud as d2  # noqa: E402
import e3_salud as e3  # noqa: E402
import f1_utilidad as f1  # noqa: E402

SINT = RAIZ / "pruebas/espanol/D-sintesis/salidas_grandes"


def candidatas(pais):
    return {"B1 anonimizada, funciones propias en español": ("pg", 55434, f"b1{pais[0]}_espanol"),
            "B1 anonimizada, funciones nativas": ("pg", 55434, f"b1{pais[0]}_nativas"),
            "D2 sintética, MOSTLY AI": ("parquet", SINT / pais / "sintetico_162"),
            "D3 sintética, SDV": ("parquet", SINT / pais / "sdv"),
            "D3 sintética, SDV con restricciones": ("parquet", SINT / pais / "sdv_restr")}


def metadata(pais, real):
    from sdv.metadata import Metadata
    tab = C.tablas(pais)
    md = Metadata()
    for t, (esq, pk, fks, cols, _) in tab.items():
        md.add_table(t)
        for c in cols:
            if c == pk or any(c == f for f, _, _ in fks):
                md.add_column(c, table_name=t, sdtype="id")
            elif c in C.FECHAS:
                md.add_column(c, table_name=t, sdtype="datetime", datetime_format="%Y-%m-%d %H:%M:%S")
            else:
                md.add_column(c, table_name=t, sdtype="categorical")
        md.set_primary_key(pk, table_name=t)
    for t, (_, _, fks, _, _) in tab.items():
        for c, ref, _ in fks:
            md.add_relationship(parent_table_name=ref, child_table_name=t, parent_primary_key=tab[ref][1],
                                child_foreign_key=c)
    return md


def calidad(pais, real, cand):
    from sdmetrics.reports.multi_table import QualityReport
    md = metadata(pais, real).to_dict()
    rep = QualityReport()
    r2 = {t: real[t].copy() for t in real}
    c2 = {t: cand[t][[c for c in real[t].columns if c in cand[t].columns]].copy() for t in real}
    for d in (r2, c2):   # categóricas como texto (en las anonimizadas, centro o principal pueden cambiar de tipo)
        for t, df in d.items():
            for c, info in md["tables"][t]["columns"].items():
                if info["sdtype"] == "categorical":
                    df[c] = df[c].astype(str)
    rep.generate(r2, c2, md, verbose=False)
    props = rep.get_properties()
    return {"puntaje": round(rep.get_score(), 3),
            "propiedades": {r["Property"]: round(r["Score"], 3) for _, r in props.iterrows()}}


def main():
    warnings.filterwarnings("ignore")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pais", choices=["uy", "es"], required=True)
    ap.add_argument("--n-ataques", type=int, default=150)
    a = ap.parse_args()
    e3.CUASI["clinica"], e3.SECRETO["clinica"] = C.CUASI, C.SECRETO
    tab = C.tablas(a.pais)
    real = C.leer_parquet(SINT / a.pais / "entrada", a.pais)
    ctrl = C.leer_pg(55432, f"clinica_{a.pais}", a.pais, solo_control=True)
    import sqlalchemy as sa
    with sa.create_engine(f"postgresql+psycopg2://postgres:postgres@127.0.0.1:55432/clinica_{a.pais}").connect() as c:
        cat = {r[0] for r in c.execute(sa.text("select codigo from cie10"))}
    reg_real, reg_ctrl = C.registro_paciente(a.pais, real), C.registro_paciente(a.pais, ctrl)
    q_real = C.consultas_negocio(a.pais, real)
    avisos = []
    res = {"pais": a.pais, "fecha": datetime.datetime.now().isoformat(timespec="minutes"),
           "pacientes_real": len(reg_real), "pacientes_control": len(reg_ctrl),
           "real": {"reglas": C.reglas(a.pais, real), "riesgo_arx": e3.riesgo_arx("clinica", f"es_{a.pais}_real", reg_real)},
           "candidatas": {}}
    for nombre, fuente in candidatas(a.pais).items():
        if fuente[0] == "parquet" and not fuente[1].exists():
            avisos.append(f"{nombre}: no existe {fuente[1]}")
            continue
        t0 = time.time()
        cand = C.leer_parquet(fuente[1], a.pais) if fuente[0] == "parquet" else C.leer_pg(fuente[1], fuente[2], a.pais)
        r = {"filas": {t: len(df) for t, df in cand.items()}, "integridad": d2.integridad(tab, cand),
             "reglas": C.reglas(a.pais, cand),
             "cie10_en_el_catalogo_pct": round(100 * cand["diagnostico"].codigo_cie10.isin(cat).mean(), 1)}
        try:
            r["calidad"] = calidad(a.pais, real, cand)
        except Exception as ex:
            r["calidad"] = {"error": f"{type(ex).__name__}: {str(ex)[:200]}"}
        reg = C.registro_paciente(a.pais, cand)
        r["privacidad"] = e3.privacidad("clinica", reg_real, reg, reg_ctrl, a.n_ataques, avisos)
        corto = "_".join(nombre.split(",")[0].split()[:1] + [str(len(res["candidatas"]))]).lower()
        r["riesgo_arx"] = e3.riesgo_arx("clinica", f"es_{a.pais}_{corto}", reg)
        try:
            q = C.consultas_negocio(a.pais, cand)
            filas = {k: {"tipo": q_real[k][0], **f1.comparar(q_real[k][0], q_real[k][1], q[k][1])} for k in q_real}
            r["utilidad"] = {"por_consulta": filas, "se_conservan": sum(f["se_conserva"] for f in filas.values()),
                             "de": len(filas)}
        except Exception as ex:
            r["utilidad"] = {"error": f"{type(ex).__name__}: {str(ex)[:200]}"}
        r["segundos"] = round(time.time() - t0, 1)
        res["candidatas"][nombre] = r
        print(f"[{a.pais}] {nombre}: {r['segundos']} s", flush=True)
    res["avisos"] = avisos
    (AQUI / "resultados").mkdir(exist_ok=True)
    (AQUI / "resultados" / f"{a.pais}.json").write_text(json.dumps(res, indent=2, ensure_ascii=False, default=str),
                                                      encoding="utf-8")
    # Resumen
    md = [f"# E3 / F1 — {a.pais.upper()} (generado por e3f1_es.py)", "",
          "| Candidata | Reglas violadas | Calidad | Singling out | Linkability | Inference | DCR copias % | "
          "Únicos ARX | Consultas que se conservan |", "|---|---|---|---|---|---|---|---|---|"]
    rr = res["real"]
    md.append(f"| real (referencia) | {sum(rr['reglas'].values())} | — | — | — | — | — | "
              f"{rr['riesgo_arx'].get('fraccion_unicos', '—')} | — |")
    for nombre, r in res["candidatas"].items():
        pv = r["privacidad"]
        riesgo = lambda k: pv.get(k, {}).get("riesgo", "err")  # noqa: E731
        md.append(f"| {nombre} | {sum(r['reglas'].values())} | {r['calidad'].get('puntaje', 'err')} | "
                  f"{riesgo('singling_out')} | {riesgo('linkability')} | {riesgo('inference')} | "
                  f"{pv['dcr']['copias_exactas_pct']} | {r['riesgo_arx'].get('fraccion_unicos', 'err')} | "
                  f"{r['utilidad'].get('se_conservan', 'err')} de {r['utilidad'].get('de', 15)} |")
    md += ["", "## Utilidad por consulta", "", "| Consulta | " + " | ".join(res["candidatas"]) + " |",
           "|---|" + "---|" * len(res["candidatas"])]
    for k in q_real:
        celdas = []
        for r in res["candidatas"].values():
            f = r["utilidad"].get("por_consulta", {}).get(k)
            if not f:
                celdas.append("error")
                continue
            v = (f"{f['error_relativo']:.0%}" if f.get("error_relativo") is not None else
                 f"{f['coinciden_del_top10']}/10" if "coinciden_del_top10" in f else
                 f"VT {f['variacion_total']:.2f}" if "variacion_total" in f else "—")
            celdas.append(("✓ " if f["se_conserva"] else "✗ ") + v)
        md.append(f"| {k} | " + " | ".join(celdas) + " |")
    (AQUI / "resultados" / f"{a.pais}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
