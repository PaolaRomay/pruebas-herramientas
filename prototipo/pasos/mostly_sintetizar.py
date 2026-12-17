#!/usr/bin/env python3
"""Entrena MOSTLY AI (SDK local) sobre las tablas del alcance y genera la base sintética. Lo llama el paso
sintetizar.py con el entorno de MOSTLY AI (../.venv), que no es el del repo; por eso no importa nada del prototipo.

Uso:  ../.venv/bin/python prototipo/pasos/mostly_sintetizar.py <dir_trabajo> <max_minutos_por_tabla> <pacientes>
Entrada: <dir_trabajo>/entrada/<tabla>.parquet y <dir_trabajo>/tablas.json ([{nombre, pk, fks: [[col, padre]]}],
         padres primero; la primera tabla es la del paciente); opcional <dir_trabajo>/restricciones.json
         (restricciones de MOSTLY AI: Inequality, FixedCombinations; las arma sintetizar.restricciones en f02c).
Salida:  <dir_trabajo>/sintetico/<tabla>.parquet y <dir_trabajo>/mostly.json (tiempos y métricas del modelo).
Mismo uso del SDK que D2m / D2s (pruebas/salud/D2-mostlyai/d2_mostly_salud.py: entrenar).
"""
import json
import os
import shutil
import sys
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")


def main():
    import pandas as pd
    from mostlyai.sdk import MostlyAI
    trabajo, max_min, pacientes = Path(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])
    semilla = int(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4] != "-" else None
    tablas = json.loads((trabajo / "tablas.json").read_text())
    local = trabajo / "mostly_local"
    if local.exists():
        shutil.rmtree(local)
    mostly = MostlyAI(local=True, local_dir=str(local), quiet=True)
    restr_l = json.loads((trabajo / "restricciones.json").read_text()) if (trabajo / "restricciones.json").exists() else []
    categoricas = {(r["config"]["tableName"], c) for r in restr_l if r["type"] == "FixedCombinations"
                   for c in r["config"]["columns"]}
    config = []
    for t in tablas:
        d = {"name": t["nombre"], "data": pd.read_parquet(trabajo / "entrada" / f"{t['nombre']}.parquet"),
             "tabular_model_configuration": {"max_training_time": max_min}}
        if any(tt == t["nombre"] for tt, _ in categoricas):   # FixedCombinations exige columnas categóricas
            d["columns"] = [{"name": c, "model_encoding_type": "TABULAR_CATEGORICAL" if (t["nombre"], c) in categoricas
                             else "AUTO"} for c in d["data"].columns]
        if t["pk"]:
            d["primary_key"] = t["pk"]
        if t["fks"]:
            d["foreign_keys"] = [{"column": c, "referenced_table": p, "is_context": True} for c, p in t["fks"]]
        config.append(d)
    t0 = time.time()
    restr = trabajo / "restricciones.json"
    gconf = {"name": "prototipo-f02", "tables": config}
    if restr.exists() and json.loads(restr.read_text()):
        gconf["constraints"] = json.loads(restr.read_text())   # reglas aprobadas dentro de una tabla (f02c)
    if semilla is not None:   # repeticiones: misma configuración, distinta semilla (f02c / f02d)
        gconf["random_state"] = semilla
    g = mostly.train(config=gconf, start=True, wait=True)
    t_ent = time.time() - t0
    metricas = {}
    for t in g.tables:
        mm = t.tabular_model_metrics
        if mm is not None:
            metricas[t.name] = {"accuracy": mm.accuracy.overall, "dcr_share": mm.distances.dcr_share}
    t1 = time.time()
    extra = {"config": {"random_state": semilla}} if semilla is not None else {}   # la generación tiene su propia semilla
    sd = mostly.generate(g, size=pacientes, start=True, wait=True, **extra)
    sint = sd.data()
    t_gen = time.time() - t1
    dest = trabajo / "sintetico"
    dest.mkdir(exist_ok=True)
    for nombre, df in sint.items():
        df.to_parquet(dest / f"{nombre}.parquet", index=False)
    (trabajo / "mostly.json").write_text(json.dumps({
        "segundos_entrenar": round(t_ent, 1), "segundos_generar": round(t_gen, 1), "max_minutos_por_tabla": max_min,
        "pacientes": pacientes, "filas": {n: len(df) for n, df in sint.items()}, "metricas_por_tabla": metricas},
        indent=2, default=str))
    os._exit(0)   # el SDK local deja hilos vivos (igual que en D2)


if __name__ == "__main__":
    main()
