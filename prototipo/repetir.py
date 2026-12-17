#!/usr/bin/env python3
"""Repite un flujo desde un paso con distintas semillas, para medir la variación entre corridas (MOSTLY AI).

Uso:  .venv/bin/python prototipo/repetir.py <flujo> --base <base> --semillas 1 2 3 [--desde sintetizar]
Cada corrida usa --param sintetizar.semilla=<n>. Sus salidas chicas se guardan en
resultados/<base>/repeticiones/semilla_<n>/ y al final se restauran las salidas de la corrida principal (las que
documenta la ficha). Resumen: resultados/<base>/repeticiones/resumen.json.
"""
import argparse
import json
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

PROTO = Path(__file__).resolve().parent
GUARDAR = ["validar.json", "sintetizar.json", "corregir_reglas.json", "manifiesto.json"]


class _Saltar(Exception):
    pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("flujo")
    ap.add_argument("--base", required=True)
    ap.add_argument("--semillas", nargs="+", type=int, default=[1, 2, 3])
    ap.add_argument("--desde", default="sintetizar")
    ap.add_argument("--solo-resumen", action="store_true", help="no corre: resume las repeticiones ya guardadas")
    a = ap.parse_args()
    res = PROTO / "flujos" / a.flujo / "resultados" / a.base
    rep = res / "repeticiones"
    rep.mkdir(exist_ok=True)
    copia = Path(tempfile.mkdtemp()) / "principal"
    shutil.copytree(res, copia, ignore=shutil.ignore_patterns("repeticiones"))
    try:
        if a.solo_resumen:
            raise _Saltar
        for n in a.semillas:
            r = subprocess.run([sys.executable, str(PROTO / "ejecutar.py"), a.flujo, "--base", a.base,
                                "--desde", a.desde, "--param", f"sintetizar.semilla={n}"],
                               capture_output=True, text=True, cwd=PROTO.parent)
            d = rep / f"semilla_{n}"
            d.mkdir(exist_ok=True)
            for f in GUARDAR:
                if (res / f).exists():
                    shutil.copy(res / f, d / f)
            (d / "salida.txt").write_text(r.stdout[-3000:] + r.stderr[-2000:])
            print(a.flujo, a.base, n, r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-300:],
                  flush=True)
    except _Saltar:
        pass
    finally:
        for f in res.iterdir():
            if f.name != "repeticiones":
                shutil.rmtree(f) if f.is_dir() else f.unlink()
        for f in copia.iterdir():
            (shutil.copytree if f.is_dir() else shutil.copy)(f, res / f.name)
    filas = []
    for n in a.semillas:
        v = json.loads((rep / f"semilla_{n}" / "validar.json").read_text())
        m = json.loads((rep / f"semilla_{n}" / "manifiesto.json").read_text())
        pv = v.get("privacidad", {})
        filas.append({"semilla": n, "veredicto": m.get("veredicto"),
                      "utilidad": v["utilidad"]["se_conservan"], "de": v["utilidad"]["de"],
                      "calidad": v.get("calidad", {}).get("puntaje"),
                      "reglas_violadas": sum(v.get("reglas_salida", {}).values()),
                      "riesgos": {k: x.get("riesgo") for k, x in pv.items() if isinstance(x, dict) and "riesgo" in x},
                      "no_conservadas": [k for k, x in v["utilidad"]["por_consulta"].items() if not x["se_conserva"]]})
    u = [f["utilidad"] for f in filas]
    resumen = {"flujo": a.flujo, "base": a.base, "corridas": filas,
               "utilidad_media": round(statistics.mean(u), 2), "utilidad_min": min(u), "utilidad_max": max(u),
               "entregadas": sum(f["veredicto"] == "entregada" for f in filas)}
    (rep / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in resumen.items() if k != "corridas"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
