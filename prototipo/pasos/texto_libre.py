"""Paso 3b · Columnas de texto libre con datos personales adentro: GLiNER2 sobre una muestra de cada columna de texto
largo. El LLM clasifica por columna y no ve lo que hay dentro de un texto (G1u / G1e: nunca pide enmascararlo), por
eso este paso es aparte.

Candidatas: columnas de texto cuyo largo medio en la muestra es >= `largo_minimo` caracteres y tienen espacios.
Una candidata se marca si en >= `fraccion_minima` de los valores muestreados GLiNER2 (el detector rápido de la
etapa 2, mismas etiquetas) encuentra un nombre, documento, número de identificación, teléfono, correo o dirección
con confianza >= `score_minimo`. Umbrales fijados antes de correr.
Salida: texto_libre.csv (sin valores) y texto_libre.json.
"""
import time

from . import comun

TIPOS = {"PERSONA", "DOCUMENTO", "ID", "TELEFONO", "CORREO", "DIRECCION"}
TEXTO = {"text", "character varying", "character"}


def ejecutar(ctx, params):
    largo_min = params.get("largo_minimo", 30)
    n = params.get("muestra", 50)
    frac_min = params.get("fraccion_minima", 0.2)
    score_min = params.get("score_minimo", 0.5)
    esquema = comun.leer_json(ctx.ruta("esquema.json"))
    con = comun.conectar(ctx.perfil["db"])
    cur = con.cursor()
    candidatas = {}
    for t, info in esquema["tablas"].items():
        for c in info["columnas"]:
            if c["tipo"] not in TEXTO:
                continue
            cur.execute(f'select v from (select distinct "{c["nombre"]}"::text v from {t} where "{c["nombre"]}" is not null) d '
                        f"order by md5(v || 'tl') limit {n}")
            vals = [r[0] for r in cur.fetchall()]
            if vals and sum(map(len, vals)) / len(vals) >= largo_min and sum(" " in v for v in vals) >= len(vals) / 2:
                candidatas[(t, c["nombre"])] = vals
    con.close()
    filas, t0 = [], time.time()
    if candidatas:
        det = comun.modulo("pruebas/espanol/AT-texto-libre/detectar.py")
        for (t, c), vals in candidatas.items():
            pred = det.gliner("es", ctx.base, [{"id": str(i), "texto": v} for i, v in enumerate(vals)])
            con_datos, tipos = 0, {}
            for p in pred:
                encontrados = {s["tipo"] for s in p["spans"] if s["tipo"] in TIPOS and s["score"] >= score_min}
                con_datos += bool(encontrados)
                for x in encontrados:
                    tipos[x] = tipos.get(x, 0) + 1
            frac = con_datos / len(vals)
            filas.append({"tabla": t, "columna": c, "muestras": len(vals), "con_datos_personales": con_datos,
                          "fraccion": round(frac, 3), "tipos": " ".join(f"{k}:{v}" for k, v in sorted(tipos.items())),
                          "marcada": frac >= frac_min})
            print(f"  [gliner2] {t}.{c}: {con_datos}/{len(vals)}", flush=True)
    comun.escribir_csv(ctx.ruta("texto_libre.csv"), filas,
                       ["tabla", "columna", "muestras", "con_datos_personales", "fraccion", "tipos", "marcada"])
    res = {"columnas_de_texto_largo": len(candidatas), "marcadas": sum(f["marcada"] for f in filas),
           "columnas_marcadas": [f"{f['tabla']}.{f['columna']}" for f in filas if f["marcada"]],
           "segundos": round(time.time() - t0, 1)}
    comun.escribir_json(ctx.ruta("texto_libre.json"), res)
    return res
