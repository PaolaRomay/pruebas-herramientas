#!/usr/bin/env python3
"""R1u / R1e · ¿Se pueden descubrir las reglas de negocio sin escribirlas a mano?

Corre los pasos 1 y 2 del motor de reglas del prototipo (prototipo/pasos/reglas_negocio.py) sobre la clínica:
  1. proponer   HyFD (dependencias funcionales), Hydra (restricciones exactas, con el cambio propio de una línea),
                un perfilador propio de pares (orden aproximado) y el LLM local (Gemma 4 12B) con el esquema y 5
                valores por columna;
  2. verificar  cada propuesta se mide sobre los datos y queda si la cumple al menos `--umbral` de las filas.
y compara con las 7 reglas que declaramos a mano en conjuntos_es.reglas (la verdad; el motor no la ve).

Dos alcances: la base completa (2 000 pacientes) y el subconjunto de f01 (162 pacientes), que es lo que ve la
síntesis en f02. Las relaciones y el texto libre salen de lo aprobado en f01 (no de la verdad).

Uso: .venv/bin/python pruebas/espanol/R1-perfilado-reglas/r1_reglas.py --pais uy [--umbral 0.95]
"""
import argparse
import json
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(RAIZ))
from prototipo.pasos import comun, reglas_negocio as R  # noqa: E402

REGION = {"uy": "departamento", "es": "provincia"}


def verdad(pais):
    """Las 7 reglas de conjuntos_es.reglas, en el formato común (solo para medir)."""
    p, c, d, r = "public.paciente", "public.consulta", "public.diagnostico", "public.receta"
    reg = REGION[pais]
    return [
        ("receta: fin >= inicio", ("orden", f"{r}.fecha_inicio", f"{r}.fecha_fin")),
        ("consulta después del nacimiento", ("orden", f"{p}.fecha_nacimiento", f"{c}.fecha_hora")),
        ("receta desde su consulta", ("orden", f"{c}.fecha_hora", f"{r}.fecha_inicio")),
        ("diagnóstico de mujer en hombre o al revés", ("condicion", f"{d}.codigo_cie10", f"{p}.sexo")),
        ("embarazo entre 15 y 45 años", ("rango_anios", f"{p}.fecha_nacimiento", f"{c}.fecha_hora")),
        (f"localidad dentro de su {reg}", ("dependencia", f"{p}.localidad", f"{p}.{reg}")),
        (f"código postal de su {reg}", ("dependencia", f"{p}.codigo_postal", f"{p}.{reg}")),
    ]


def coincide(regla, patron):
    tipo, a, b = patron
    if regla["tipo"] != tipo:
        return False
    if tipo == "orden":
        return (regla["menor"], regla["mayor"]) == (a, b)
    if tipo == "dependencia":
        return (regla["determinante"], regla["dependiente"]) == (a, b)
    if tipo == "condicion":
        return {regla["si"]["columna"], regla["entonces"]["columna"]} == {a, b}
    # embarazo: el rango tiene que estar condicionado por el diagnóstico (una edad 0–120 genérica no cuenta)
    return ((regla["desde"], regla["hasta"]) == (a, b) and bool(regla.get("si"))
            and regla["si"]["columna"] == "public.diagnostico.codigo_cie10")


def correr(db, pais, alcance, args, salida):
    f01 = RAIZ / "prototipo" / "flujos" / "f01-recomendado" / "resultados" / f"clinica_{pais}"
    rels = R.relaciones(f01 / "relaciones_aprobadas.csv")
    catalogo = comun.leer_csv(f01 / "catalogo_aprobado.csv")
    datos, tipos, claves = R.leer_base(db)
    fuera = R.columnas_id(tipos, claves, rels, catalogo)
    trabajo = AQUI / "salidas_grandes" / f"{pais}_{alcance}"
    perf, info_perf = R.perfilar(datos, tipos, rels, fuera, trabajo, umbral=args.umbral)
    llm, info_llm = ([], {"segundos": 0}) if args.sin_llm else R.proponer_llm(
        datos, tipos, rels, fuera, crudo=salida / f"llm_{pais}_{alcance}.json")
    props = R.juntar(perf + llm)
    t0 = time.time()
    ver = R.verificar(datos, rels, props, umbral=args.umbral)
    seg_ver = time.time() - t0
    filas = []
    for nombre, patron in verdad(pais):
        hits = [x for x in ver if coincide(x, patron)]
        filas.append({"regla": nombre, "propuesta_por": sorted({o for h in hits for o in h["origen"].split("+")}),
                      "verificada": any(h["verificada"] for h in hits),
                      "cumplimiento": max((h["cumplimiento"] or 0 for h in hits), default=None),
                      "formas": [R.describir(h) for h in hits]})
    por_origen = {}
    for o in ("hyfd", "hydra", "pares", "llm"):
        xs = [x for x in ver if o in x["origen"].split("+")]
        por_origen[o] = {"propuestas": len(xs), "verificadas": sum(x["verificada"] for x in xs)}
    verificadas = [x for x in ver if x["verificada"]]
    de_la_verdad = sum(any(coincide(x, p) for _, p in verdad(pais)) for x in verificadas)
    res = {"db": db, "alcance": alcance, "umbral": args.umbral,
           "filas_por_tabla": {t: len(d) for t, d in datos.items()},
           "perfilado": info_perf, "llm": info_llm, "verificacion_segundos": round(seg_ver, 1),
           "propuestas": len(props), "verificadas": len(verificadas),
           "verificadas_de_la_verdad": de_la_verdad, "verificadas_fuera_de_la_verdad": len(verificadas) - de_la_verdad,
           "por_origen": por_origen, "reglas_declaradas": filas}
    (salida / f"reglas_{pais}_{alcance}.json").write_text(
        json.dumps(sorted(ver, key=lambda x: (not x["verificada"], x["tipo"], R.describir(x))), ensure_ascii=False,
                   indent=1, default=str), encoding="utf-8")
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pais", choices=["uy", "es"], required=True)
    ap.add_argument("--umbral", type=float, default=0.95)
    ap.add_argument("--sin-llm", action="store_true")
    ap.add_argument("--alcance", choices=["completa", "subconjunto", "las_dos"], default="las_dos")
    args = ap.parse_args()
    salida = AQUI / "resultados"
    salida.mkdir(exist_ok=True)
    bases = {"completa": f"clinica_{args.pais}", "subconjunto": f"f01_clinica_{args.pais}_sub"}
    alcances = list(bases) if args.alcance == "las_dos" else [args.alcance]
    out = {}
    for a in alcances:
        print(f"== {args.pais} {a}", flush=True)
        out[a] = correr(bases[a], args.pais, a, args, salida)
        for f in out[a]["reglas_declaradas"]:
            print(f"  {'OK ' if f['verificada'] else '-- '}{f['regla']}: {f['propuesta_por']} {f['cumplimiento']}")
        print(f"  propuestas {out[a]['propuestas']}, verificadas {out[a]['verificadas']} "
              f"({out[a]['verificadas_fuera_de_la_verdad']} fuera de la verdad); {out[a]['por_origen']}")
    (salida / f"r1_{args.pais}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
