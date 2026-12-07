#!/usr/bin/env python3
"""F2u / F2e: SchemaSpy y Metanome (+ filtros de F2m / F2s) sobre clinica_uy y clinica_es, contra la verdad del generador.

Verdad: pruebas/espanol/_bases/verdad/<pais>/verdad_relaciones.csv (10 relaciones: 4 declaradas y 6 no declaradas,
todas sin huérfanas).
Entradas:
  resultados/<base>/relaciones_<filtro>.csv      metanome_relaciones.py (sin cambios), filtros clave, nombre,
                                                 nombre_tabla y ampliado
  salidas_grandes/schemaspy_<base>/<base>.public.xml   SchemaSpy 7.0.2 sobre la base tal cual (con sus 4 FK)
Además aplica, sobre las propuestas de «clave», el filtro **espanol** definido en este archivo (ver la ficha).

Uso:  .venv/bin/python pruebas/espanol/F2-relaciones/f2_espanol.py
Salida: resultados/f2_espanol.json y resultados/f2_espanol.md
"""
import csv
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
BASES = {"clinica_uy": "uy", "clinica_es": "es"}
FILTROS = ("clave", "nombre", "nombre_tabla", "ampliado", "espanol")

# ------------------------------------------------------------------ filtro espanol
# Convenciones de nombres en español, escritas a partir de cómo se suele nombrar en castellano (no de la verdad):
# el identificador puede ir antes o después (id_paciente, paciente_id, idpaciente) y otros prefijos marcan claves
# (cod_, codigo_, nro_, num_, numero_). Se comparan los «núcleos» sin esos marcadores; además, la hija puede llamarse
# solo como la tabla padre (centro -> centro.id_centro), igual que en Synthea (patient -> patients.id).
MARCAS = r"(id|cod|codigo|nro|num|numero|clave|fk|pk)"


def nucleo(nombre):
    n = nombre.lower()
    n = re.sub(rf"^{MARCAS}_?", "", n)
    n = re.sub(rf"_?{MARCAS}$", "", n)
    return n


def singular_es(t):
    t = t.split(".")[-1].lower()
    for suf in ("es", "s"):
        if t.endswith(suf) and len(t) > len(suf) + 2:
            return t[: -len(suf)]
    return t


def por_nombre_es(k):
    hija, padre, tabla = nucleo(k[1]), nucleo(k[3]), k[2].split(".")[-1].lower()
    if not hija:
        return False
    padre_es_clave = padre in ("", tabla, singular_es(tabla)) or k[3].lower() in ("id", "codigo")
    mismo = hija == padre and padre != ""
    nombra_tabla = hija.endswith(tabla) or hija.endswith(singular_es(tabla))
    return mismo or (padre_es_clave and nombra_tabla)


# ------------------------------------------------------------------ lectura

def verdad(pais):
    v = {}
    for r in csv.DictReader(open(RAIZ / f"pruebas/espanol/_bases/verdad/{pais}/verdad_relaciones.csv",
                                 encoding="utf-8")):
        t, c = r["apunta_a"].split(".")
        v[(f"public.{r['tabla']}", r["columna"], f"public.{t}", c)] = r["declarada"] == "si"
    return v


def metanome(base, filtro):
    f = AQUI / "resultados" / base / f"relaciones_{filtro}.csv"
    out = set()
    for r in csv.DictReader(open(f, encoding="utf-8")):
        t, c = r["apunta_a"].rsplit(".", 1)
        out.add((r["tabla"], r["columna"], t, c))
    return out


def schemaspy(base):
    raiz = ET.parse(AQUI / "salidas_grandes" / f"schemaspy_{base}" / f"{base}.public.xml").getroot()
    implicitas, declaradas = set(), set()
    for t in raiz.iter("table"):
        for c in t.iter("column"):
            for p in c.iter("parent"):
                k = (f"public.{t.get('name')}", c.get("name"), f"{p.get('schema') or 'public'}.{p.get('table')}",
                     p.get("column"))
                (implicitas if p.get("implied") == "true" else declaradas).add(k)
    return implicitas, declaradas


def medir(nombre, props, v):
    decl = {k for k, d in v.items() if d}
    nodecl = {k for k, d in v.items() if not d}
    fuera = sorted(props - set(v))
    return {"variante": nombre, "propuestas": len(props), "declaradas": f"{len(props & decl)} de {len(decl)}",
            "no_declaradas": f"{len(props & nodecl)} de {len(nodecl)}",
            "no_declaradas_faltan": sorted(f"{k[0][7:]}.{k[1]} -> {k[2][7:]}.{k[3]}" for k in nodecl - props),
            "fuera_de_la_verdad": len(fuera),
            "ejemplos_fuera": [f"{k[0][7:]}.{k[1]} -> {k[2][7:]}.{k[3]}" for k in fuera[:8]],
            "precision": round(len(props & set(v)) / len(props), 2) if props else None}


def main():
    res = {}
    md = ["# F2u / F2e: relaciones no declaradas en las bases en español (generado por f2_espanol.py)", ""]
    for base, pais in BASES.items():
        v = verdad(pais)
        imp, dec = schemaspy(base)
        filas = [medir("SchemaSpy (implícitas)", imp, v)]
        clave = metanome(base, "clave")
        resumen = json.load(open(AQUI / "resultados" / base / "resumen.json"))
        for f in FILTROS[:-1]:
            filas.append(medir(f"Metanome + {f}", metanome(base, f), v))
        esp = {k for k in clave if por_nombre_es(k)}
        filas.append(medir("Metanome + clave + espanol", esp, v))
        filas.append(medir("Metanome + clave + (ampliado o espanol)", esp | metanome(base, "ampliado"), v))
        with open(AQUI / "resultados" / base / "relaciones_espanol.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["tabla", "columna", "apunta_a"])
            for k in sorted(esp):
                w.writerow([k[0], k[1], f"{k[2]}.{k[3]}"])
        res[base] = {"schemaspy_declaradas_leidas": len(dec), "tiempos": resumen["segundos"], "variantes": filas}
        md += [f"## {base}", "", "| Variante | Propuestas | Declaradas | No declaradas | Fuera de la verdad | "
               "Precisión |", "|---|---|---|---|---|---|"]
        for r in filas:
            md.append(f"| {r['variante']} | {r['propuestas']} | {r['declaradas']} | {r['no_declaradas']} | "
                      f"{r['fuera_de_la_verdad']} | "
                      f"{r['precision'] if r['precision'] is not None else '—'} |")
        md += ["", f"Metanome sin filtro: {resumen['propuestas']['todas']} dependencias de inclusión. Tiempos (s): "
               f"{resumen['segundos']}.", ""]
        for r in filas:
            if r["no_declaradas_faltan"]:
                md.append(f"- {r['variante']}: faltan {', '.join(r['no_declaradas_faltan'])}")
        for r in filas:
            if r["ejemplos_fuera"] and r["variante"] != "Metanome + clave":
                md.append(f"- {r['variante']}, fuera de la verdad: {', '.join(r['ejemplos_fuera'])}")
        md.append("")
    (AQUI / "resultados" / "f2_espanol.json").write_text(json.dumps(res, indent=2, ensure_ascii=False),
                                                         encoding="utf-8")
    (AQUI / "resultados" / "f2_espanol.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
