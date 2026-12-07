#!/usr/bin/env python3
"""C1u / C1e: el flujo «Metanome → filtro → subconjunto» sobre clinica_uy y clinica_es.

Mismo flujo que C1-flujo-metanome (MIMIC y Synthea), con `subconjunto_salud.py` sin cambios: 10 % de los pacientes
(semilla por hash del id), pacientes de control separados, ninguna tabla copiada entera (todo depende de las
relaciones). Variantes según qué relaciones no declaradas se le pasan al script, además de las 4 FK del catálogo:
  catalogo     ninguna (lo que haría una herramienta que solo lee el catálogo);
  ampliado     Metanome + padre único + filtro ampliado de F2s (fijado sobre MIMIC y Synthea);
  espanol      Metanome + padre único + filtro espanol de F2u / F2e;
  padre_unico  Metanome + padre único, sin filtro de nombre (72 propuestas, 62 falsas);
  verdad       las 6 no declaradas de la verdad del generador (referencia).
Para cada subconjunto mide, sobre las 10 relaciones de la verdad, las filas hijas cuyo padre quedó afuera (rotas);
compara las filas por tabla con el subconjunto de referencia (verdad): de menos = datos de los pacientes elegidos que
no llegaron (incompleto, aunque nada quede roto), de más = filas de otros pacientes; y cuenta los pacientes de control
que entraron (no debería haber ninguno).

Uso:  .venv/bin/python pruebas/espanol/C1-subconjunto/c1_espanol.py [--solo-evaluar]
Salida: resultados/<base>_<variante>/ (manifiesto y conteos de subconjunto_salud.py), resultados/evaluacion.json y .md
"""
import argparse
import csv
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import psycopg2

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
BASES = {"clinica_uy": "uy", "clinica_es": "es"}
VARIANTES = ("catalogo", "ampliado", "espanol", "padre_unico", "verdad")
F2 = RAIZ / "pruebas/espanol/F2-relaciones"
CAMPOS = ["tabla", "columna", "apunta_a", "declarada", "filas", "nulos", "distintos", "huerfanas", "se_cumple"]


def conectar(base):
    return psycopg2.connect(host="127.0.0.1", port=55432, user="postgres", password="postgres", dbname=base)


def cargar_f2():
    s = importlib.util.spec_from_file_location("f2e", F2 / "f2_espanol.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def verdad(pais):
    out = []
    for r in csv.DictReader(open(RAIZ / f"pruebas/espanol/_bases/verdad/{pais}/verdad_relaciones.csv",
                                 encoding="utf-8")):
        t, c = r["apunta_a"].split(".")
        out.append((f"public.{r['tabla']}", r["columna"], f"public.{t}", c, r["declarada"] == "si"))
    return out


def escribir_relaciones(base, pais, f2):
    """CSV de relaciones (formato de metanome_relaciones.py) para cada variante; devuelve {variante: ruta o None}."""
    d = AQUI / "relaciones" / base
    d.mkdir(parents=True, exist_ok=True)
    clave = list(csv.DictReader(open(F2 / "resultados" / base / "relaciones_clave.csv", encoding="utf-8")))
    clave_k = lambda r: (r["tabla"], r["columna"], *r["apunta_a"].rsplit(".", 1))  # noqa: E731
    filas = {
        "ampliado": list(csv.DictReader(open(F2 / "resultados" / base / "relaciones_ampliado.csv", encoding="utf-8"))),
        "espanol": [r for r in clave if f2.por_nombre_es(clave_k(r))],
        "padre_unico": clave,
        "verdad": [{"tabla": h, "columna": c, "apunta_a": f"{p}.{pc}", "declarada": "sí" if dec else "no",
                    "filas": "", "nulos": "", "distintos": "", "huerfanas": 0, "se_cumple": "sí"}
                   for h, c, p, pc, dec in verdad(pais)],
    }
    rutas = {"catalogo": None}
    for v, rs in filas.items():
        p = d / f"relaciones_{v}.csv"
        with open(p, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=CAMPOS)
            w.writeheader()
            for r in rs:
                w.writerow({k: r.get(k, "") for k in CAMPOS})
        rutas[v] = str(p.relative_to(RAIZ))
    return rutas


def configurar(base, rutas):
    cfgs = {}
    (AQUI / "configs").mkdir(exist_ok=True)
    for v in VARIANTES:
        cfg = {"prueba": f"C1{BASES[base][0]} ({v})", "origen": base, "destino": f"{base}_c1_{v}",
               "salida": f"../resultados/{base}_{v}",
               "ancla": {"tabla": "public.paciente",
                         "filtro": "hashtext('c1' || id_paciente::text) % 10 = 0 and not "
                                   "(hashtext('control' || id_paciente::text) % 5 = 0)"},
               "control": "hashtext('control' || id_paciente::text) % 5 = 0",
               "copiar_enteras": []}
        if rutas[v]:
            cfg["relaciones_csv"] = rutas[v]
        p = AQUI / "configs" / f"{base}_{v}.json"
        p.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        cfgs[v] = p
    return cfgs


def q(t):
    e, n = t.split(".")
    return f'"{e}"."{n}"'


def conteos(cur):
    cur.execute("select schemaname || '.' || relname from pg_stat_user_tables order by 1")
    out = {}
    for (t,) in cur.fetchall():
        cur.execute(f"select count(*) from {q(t)}")
        out[t] = cur.fetchone()[0]
    return out


def evaluar(base, pais):
    rel = verdad(pais)
    res = {}
    ref = None
    for v in ("verdad",) + tuple(x for x in VARIANTES if x != "verdad"):
        con = conectar(f"{base}_c1_{v}")
        cur = con.cursor()
        detalle, rotas, rel_rotas = [], 0, 0
        for h, c, p, pc, dec in rel:
            cur.execute(f'select count(*) from {q(h)} x where x."{c}" is not null and not exists '
                        f'(select 1 from {q(p)} y where y."{pc}" = x."{c}")')
            n = cur.fetchone()[0]
            rotas += n
            rel_rotas += n > 0
            detalle.append({"relacion": f"{h[7:]}.{c} -> {p[7:]}.{pc}", "declarada": dec, "filas_rotas": n})
        cnt = conteos(cur)
        cur.execute("select count(*) from pg_constraint where contype = 'f'")
        fk = cur.fetchone()[0]
        con.close()
        if v == "verdad":
            ref = cnt
        man = json.load(open(AQUI / "resultados" / f"{base}_{v}" / "manifiesto.json", encoding="utf-8"))
        res[v] = {"pacientes": cnt.get("public.paciente", 0),
                  "control_en_subconjunto": man["ancla"]["control_en_subconjunto"], "filas": sum(cnt.values()), "fk_recreadas": fk,
                  "relaciones_rotas": rel_rotas, "filas_rotas": rotas,
                  "filas_de_mas_vs_verdad": {t: n - ref.get(t, 0) for t, n in cnt.items() if n != ref.get(t, 0)},
                  "filas_de_menos_vs_verdad": sum(max(ref.get(t, 0) - n, 0) for t, n in cnt.items()),
                  "segundos": man.get("tiempos", man.get("segundos")), "detalle": detalle}
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--solo-evaluar", action="store_true")
    a = ap.parse_args()
    f2 = cargar_f2()
    total = {}
    for base, pais in BASES.items():
        rutas = escribir_relaciones(base, pais, f2)
        cfgs = configurar(base, rutas)
        if not a.solo_evaluar:
            for v, p in cfgs.items():
                r = subprocess.run([sys.executable, str(RAIZ / "pruebas/salud/C1-subconjunto/subconjunto_salud.py"),
                                    str(p)], capture_output=True, text=True)
                print(base, v, "ok" if r.returncode == 0 else "FALLÓ\n" + r.stderr[-1500:], flush=True)
        total[base] = evaluar(base, pais)
    (AQUI / "resultados" / "evaluacion.json").write_text(json.dumps(total, indent=2, ensure_ascii=False),
                                                        encoding="utf-8")
    md = ["# C1u / C1e: integridad del subconjunto según de dónde salen las relaciones (generado por c1_espanol.py)",
          "", "10 % de los pacientes; 10 relaciones evaluadas (4 declaradas, 6 no declaradas).", ""]
    for base, res in total.items():
        md += [f"## {base}", "", "| Relaciones usadas | Pacientes | Filas | Relaciones rotas | Filas rotas | "
               "Filas de menos / de más que la referencia | Pacientes de control adentro | s |",
               "|---|---|---|---|---|---|---|---|"]
        for v in VARIANTES:
            x = res[v]
            md.append(f"| {v} | {x['pacientes']} | {x['filas']} | {x['relaciones_rotas']} de 10 | {x['filas_rotas']} | "
                      f"{x['filas_de_menos_vs_verdad']} / {sum(n for n in x['filas_de_mas_vs_verdad'].values() if n > 0)} | "
                      f"{x['control_en_subconjunto']} | {x['segundos']['total']} |")
        md.append("")
        for v in VARIANTES:
            rotas = [f"{d['relacion']}: {d['filas_rotas']}" for d in res[v]["detalle"] if d["filas_rotas"]]
            if rotas:
                md.append(f"- **{v}**, rotas: " + "; ".join(rotas))
            if res[v]["filas_de_mas_vs_verdad"]:
                md.append(f"- **{v}**, filas por tabla distintas de la referencia: {res[v]['filas_de_mas_vs_verdad']}")
        md.append("")
    (AQUI / "resultados" / "evaluacion.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
