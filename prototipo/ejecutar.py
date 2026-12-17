#!/usr/bin/env python3
"""Corre un flujo del prototipo sobre una base y deja el manifiesto de trazabilidad.

Lee prototipo/flujos/<flujo>/flujo.yaml (lista de pasos y parámetros) y prototipo/bases.yaml (perfil de la base),
ejecuta los pasos en orden y escribe prototipo/flujos/<flujo>/resultados/<base>/manifiesto.json: por paso, tiempo,
parámetros, métricas y error si lo hubo; más versiones del entorno y el veredicto final.
Cada paso lee lo que escribieron los anteriores, así que se puede retomar desde un paso con --desde.

Uso:  .venv/bin/python prototipo/ejecutar.py f01-recomendado --base clinica_uy [--desde subconjunto] [--hasta revision]
"""
import argparse
import datetime
import hashlib
import importlib
import json
import platform
import subprocess
import sys
import time
import traceback
from pathlib import Path

import yaml

PROTO = Path(__file__).resolve().parent
sys.path.insert(0, str(PROTO.parent))
from prototipo.pasos import comun  # noqa: E402


def versiones():
    from importlib.metadata import PackageNotFoundError, version
    out = {"python": platform.python_version(), "equipo": f"{platform.machine()}, macOS {platform.mac_ver()[0]}"}
    for p in ("presidio-analyzer", "presidio-structured", "gliner2", "sdmetrics", "anonymeter", "psycopg2-binary"):
        try:
            out[p] = version(p)
        except PackageNotFoundError:
            pass
    try:
        out["ollama"] = json.loads(subprocess.run(["curl", "-s", "http://127.0.0.1:11434/api/version"],
                                                  capture_output=True, text=True).stdout)["version"]
    except Exception:
        pass
    out["postgresql_anonymizer"] = comun.psql_anon("postgres", "select default_version from pg_available_extensions "
                                                               "where name = 'anon'")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("flujo")
    ap.add_argument("--base", required=True)
    ap.add_argument("--desde")
    ap.add_argument("--hasta")
    ap.add_argument("--param", action="append", default=[], metavar="PASO.CLAVE=VALOR",
                    help="cambia un parámetro de un paso al correr (se puede repetir); queda en el manifiesto y en "
                         "la base «sistema»")
    a = ap.parse_args()
    cambios = {}
    for x in a.param:
        k, v = x.split("=", 1)
        paso, clave = k.split(".", 1)
        cambios.setdefault(paso, {})[clave] = yaml.safe_load(v)
    texto = (PROTO / "flujos" / a.flujo / "flujo.yaml").read_text(encoding="utf-8")
    flujo = yaml.safe_load(texto)
    perfil = yaml.safe_load((PROTO / "bases.yaml").read_text(encoding="utf-8"))[a.base]
    ctx = comun.Contexto(a.flujo, a.base, perfil)
    ruta_m = ctx.ruta("manifiesto.json")
    previo = comun.leer_json(ruta_m) if ruta_m.exists() and a.desde else {"pasos": {}}
    reu = flujo.get("reutiliza")
    if reu:   # pasos iguales a los de otro flujo: se copian sus salidas (y su subconjunto) en lugar de repetirlos
        origen = comun.Contexto(reu["flujo"], a.base, perfil)
        # el subconjunto real es el del primer flujo de la cadena (f02b reutiliza f02, que reutiliza f01)
        raiz = reu["flujo"]
        while (sig := yaml.safe_load((PROTO / "flujos" / raiz / "flujo.yaml").read_text(encoding="utf-8"))
               .get("reutiliza")):
            raiz = sig["flujo"]
        ctx.db_sub = comun.Contexto(raiz, a.base, perfil).db_sub
        ctx.origen = origen
        if not a.desde:
            man_o = comun.leer_json(origen.ruta("manifiesto.json"))
            for paso in reu["pasos"]:
                if man_o["pasos"].get(paso, {}).get("estado") not in ("ok", "reutilizado"):
                    raise SystemExit(f"{reu['flujo']} no tiene el paso {paso} completo para {a.base}")
                previo["pasos"][paso] = dict(man_o["pasos"][paso], estado="reutilizado",
                                             de=man_o["pasos"][paso].get("de", reu["flujo"]))
            for f in origen.dir.rglob("*"):
                if f.is_file() and f.name not in reu.get("no_copiar", []):
                    destino = ctx.dir / f.relative_to(origen.dir)
                    destino.parent.mkdir(parents=True, exist_ok=True)
                    destino.write_bytes(f.read_bytes())
    man = {"flujo": a.flujo, "base": a.base, "perfil": perfil,
           "flujo_sha256": hashlib.sha256(texto.encode()).hexdigest()[:16],
           "inicio": datetime.datetime.now().isoformat(timespec="seconds"), "entorno": versiones(),
           "pasos": previo["pasos"]}
    nombres = [p["paso"] for p in flujo["pasos"]]
    if reu:
        man["reutiliza"] = reu
    if cambios:
        man["parametros_en_ejecucion"] = cambios
    i0 = nombres.index(a.desde) if a.desde else 0
    i1 = nombres.index(a.hasta) + 1 if a.hasta else len(nombres)
    for p in flujo["pasos"][i0:i1]:
        nombre, params = p["paso"], dict(p.get("parametros", {}) or {})
        params.update(cambios.get(nombre, {}))
        comun.guardar_configuracion(a.flujo, a.base, nombre, params, cambios.get(nombre, {}))
        print(f"[{a.flujo} · {a.base}] {nombre}", flush=True)
        t0 = time.time()
        try:
            metricas = importlib.import_module(f"prototipo.pasos.{nombre}").ejecutar(ctx, params)
            man["pasos"][nombre] = {"estado": "ok", "segundos": round(time.time() - t0, 1), "parametros": params,
                                    "metricas": metricas}
            print(json.dumps(metricas, ensure_ascii=False, default=str)[:1500], flush=True)
        except Exception as e:
            man["pasos"][nombre] = {"estado": "error", "segundos": round(time.time() - t0, 1), "parametros": params,
                                    "error": f"{type(e).__name__}: {str(e)[:1500]}"}
            traceback.print_exc()
            break
        finally:
            man["fin"] = datetime.datetime.now().isoformat(timespec="seconds")
            v = man["pasos"].get("validar", {}).get("metricas", {}).get("veredicto")
            man["veredicto"] = v or ("error en " + nombre if man["pasos"][nombre]["estado"] == "error" else "incompleto")
            comun.escribir_json(ruta_m, man)
    print(f"[{a.flujo} · {a.base}] veredicto: {man['veredicto']}")


if __name__ == "__main__":
    main()
