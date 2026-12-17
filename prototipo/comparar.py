#!/usr/bin/env python3
"""Tabla comparativa de todas las corridas del prototipo (flujos × bases), a partir de los manifiestos y de las
salidas de cada paso. Solo conteos y métricas.

Uso:  .venv/bin/python prototipo/comparar.py
Salida: prototipo/resultados.md
"""
import json
from pathlib import Path

PROTO = Path(__file__).resolve().parent
ORDEN_BASES = ["clinica_uy", "clinica_es", "mimic", "synthea"]


def leer(d, nombre):
    p = d / nombre
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def fila(d):
    m = leer(d, "manifiesto.json")
    rev = leer(d, "revision.json").get("medicion_contra_la_verdad", {})
    sub, an, va = leer(d, "subconjunto.json"), leer(d, "anonimizar.json"), leer(d, "validar.json")
    tl, ge, si = leer(d, "texto_libre.json"), leer(d, "generalizar.json"), leer(d, "sintetizar.json")
    co, rg, cr = leer(d, "corregir.json"), leer(d, "reglas.json"), leer(d, "corregir_reglas.json")
    col, rel = rev.get("columnas", {}), rev.get("relaciones", {})
    pv = va.get("privacidad", {})
    r = lambda k: pv.get(k, {}).get("riesgo", "—")  # noqa: E731
    fug = [f for f in va.get("fugas", []) if "quedan_pct" in f]
    seg = sum(p.get("segundos", 0) for p in m.get("pasos", {}).values())
    return {
        "Detección: F1 (precisión / exhaustividad)": f"{col.get('f1', '—')} ({col.get('precision', '—')} / {col.get('exhaustividad', '—')})",
        "Columnas sensibles que no se aprobaron": len(col.get("sensibles_no_aprobadas", [])) if col else "—",
        "Texto libre marcado": ", ".join(c.split(".")[-1] for c in tl.get("columnas_marcadas", [])) or "ninguno",
        "Relaciones no declaradas encontradas": f"{rel.get('encontradas', '—')} de {rel.get('no_declaradas_en_la_verdad', '—')}"
                                                 + (f" (+{rel['propuestas_fuera_de_la_verdad']} fuera de la verdad)"
                                                    if rel.get("propuestas_fuera_de_la_verdad") else ""),
        "Subconjunto: pacientes / filas": f"{sub.get('pacientes', '—')} / {sub.get('filas', {}).get('subconjunto', '—')}",
        "Pacientes de control adentro": sub.get("control_en_subconjunto", "—"),
        "Reglas generadas (propagadas por relaciones)": f"{an.get('columnas_con_regla', '—')} ({an.get('reglas_propagadas_por_relaciones', '—')})",
        "Fragmentos de texto reemplazados": an.get("texto_libre", {}).get("fragmentos_reemplazados", "—"),
        "ARX: cuasi-identificadores generalizados / a «*» / pacientes suprimidos":
            (f"{sum(n[0] != '0' for n in ge['niveles'].values())} de {len(ge['niveles'])} / "
             f"{sum(a == b for a, _, b in (n.split(' ') for n in ge['niveles'].values()))} / "
             f"{ge['pacientes_suprimidos']} de {ge['pacientes']}") if ge else "—",
        "Síntesis: filas reales → sintéticas / columnas posprocesadas":
            (f"{sum(si['filas_real'].values())} → {sum(si['filas_sinteticas'].values())} / "
             f"{sum(si['posproceso_columnas_por_tabla'].values())}") if si else "—",
        "Corrección por reglas declaradas: filas corregidas / borradas":
            (f"{co['filas_corregidas']} / {sum(co['filas_antes'].values()) - sum(co['filas_despues'].values())}")
            if co else "—",
        "Reglas descubiertas: propuestas / aprobadas (en alcance)":
            f"{rg['propuestas']} / {rg['aprobadas']} ({rg['aprobadas_en_alcance']})" if rg else "—",
        "Corrector genérico: violaciones antes → después / filas borradas":
            (f"{cr['total_antes']} → {cr['total_despues']} / "
             f"{sum(cr['filas_antes'].values()) - sum(cr['filas_despues'].values())}") if cr.get("filas_antes") else "—",
        "Integridad (huérfanas + PK repetidas)": sum(va["integridad"].values()) if va.get("integridad") else "—",
        "Reglas de negocio violadas (real)": f"{sum(va.get('reglas_salida', {}).values())} ({sum(va.get('reglas_real', {}).values())})" if va else "—",
        "Utilidad: consultas que se conservan": f"{va['utilidad']['se_conservan']} de {va['utilidad']['de']}" if va.get("utilidad") else "—",
        "Calidad (SDMetrics)": va.get("calidad", {}).get("puntaje", "—"),
        "Riesgo: singling out / linkability / inference": f"{r('singling_out')} / {r('linkability')} / {r('inference')}",
        "Identificadores con > 5 % de filas sin cambiar": f"{sum(f['quedan_pct'] > 5 for f in fug)} de {len(fug)}" if fug else "—",
        "Veredicto": f"**{m.get('veredicto', '—')}**",
        "Tiempo total (min)": round(seg / 60, 1),
    }


def main():
    corridas = []
    for f in sorted((PROTO / "flujos").iterdir()):
        res = f / "resultados"
        if not res.exists():
            continue
        bases = sorted((d for d in res.iterdir() if (d / "manifiesto.json").exists()),
                       key=lambda d: ORDEN_BASES.index(d.name) if d.name in ORDEN_BASES else 99)
        corridas += [(f.name, d.name, fila(d)) for d in bases]
    if not corridas:
        print("no hay corridas")
        return
    filas = list(corridas[0][2])
    md = ["# Prototipo: resultados por flujo y base (generado por comparar.py)", "",
          "| Medición | " + " | ".join(f"{f.split('-')[0]} · {b}" for f, b, _ in corridas) + " |",
          "|---|" + "---|" * len(corridas)]
    for k in filas:
        md.append(f"| {k} | " + " | ".join(str(x[k]) for _, _, x in corridas) + " |")
    (PROTO / "resultados.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
