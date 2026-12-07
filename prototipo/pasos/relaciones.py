"""Paso 2 · Relaciones no declaradas con Metanome (BINDER) y filtros de nombre.

Corre pruebas/salud/F2-relaciones-herramientas/metanome_relaciones.py sin cambios (su salida va a la carpeta de la
corrida) y se queda con la unión de los filtros pedidos sobre las propuestas «clave»:
  ampliado   el de F2m / F2s (nombres en inglés: subject_id, patient -> patients.id);
  espanol    el de F2u / F2e (id_paciente, paciente_id, cod_profesional -> profesional.id_profesional).
Salida: relaciones_propuestas.csv (formato de subconjunto_salud.py) y relaciones.json.
"""
import os
import subprocess
import time

from . import comun

F2 = comun.RAIZ / "pruebas/salud/F2-relaciones-herramientas"


def ejecutar(ctx, params):
    filtros = params.get("filtros", ["ampliado", "espanol"])
    salida = ctx.ruta("relaciones", "metanome")
    t0 = time.time()
    r = subprocess.run([comun.PY, str(F2 / "metanome_relaciones.py"), ctx.perfil["db"], ",".join(ctx.perfil["esquemas"]),
                        os.path.relpath(salida, F2)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-1500:])
    segundos = time.time() - t0
    esp = comun.modulo("pruebas/espanol/F2-relaciones/f2_espanol.py")
    clave = [x for x in comun.leer_csv(salida / "relaciones_clave.csv")]
    elegidas = {}
    for f in filtros:
        if f == "espanol":
            filas = [x for x in clave if esp.por_nombre_es((x["tabla"], x["columna"], *x["apunta_a"].rsplit(".", 1)))]
        else:
            filas = comun.leer_csv(salida / f"relaciones_{f}.csv")
        for x in filas:
            k = (x["tabla"], x["columna"], x["apunta_a"])
            elegidas.setdefault(k, {**x, "filtro": []})["filtro"].append(f)
    filas = []
    for x in elegidas.values():
        x["filtro"] = "+".join(x["filtro"])
        filas.append(x)
    campos = ["tabla", "columna", "apunta_a", "declarada", "filas", "nulos", "distintos", "huerfanas", "se_cumple",
              "filtro"]
    comun.escribir_csv(ctx.ruta("relaciones_propuestas.csv"), filas, campos)
    resumen = comun.leer_json(salida / "resumen.json")
    res = {"segundos_metanome": round(segundos, 1), "inds_binder": resumen["propuestas"]["todas"],
           "propuestas_clave": resumen["propuestas"]["clave"], "filtros": filtros,
           "propuestas": len(filas), "declaradas_entre_las_propuestas": sum(x["declarada"] == "sí" for x in filas),
           "no_declaradas_propuestas": sum(x["declarada"] != "sí" for x in filas)}
    comun.escribir_json(ctx.ruta("relaciones.json"), res)
    return res
