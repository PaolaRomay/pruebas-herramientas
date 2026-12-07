"""Paso 4 · Revisión humana (simulada) del catálogo de columnas sensibles y de las relaciones.

modo `aceptar_todo`: el revisor aprueba lo que propusieron los pasos 2, 3a y 3b sin cambios (el peor caso realista:
alguien que confía en el sistema). Lo que se aprueba queda en catalogo_aprobado.csv y relaciones_aprobadas.csv, que
son la única entrada de los pasos siguientes.

Además MIDE lo aprobado contra la verdad de la base (eso no lo ve el flujo): precisión y exhaustividad de las columnas
y cuántas relaciones no declaradas de la verdad quedaron aprobadas. Es «lo que el revisor tendría que corregir».
"""
from . import comun


def verdad_columnas(ctx):
    pos, evaluables = set(), set()
    for r in comun.leer_csv(comun.RAIZ / ctx.perfil["verdad"]["columnas"]):
        if r.get("categoria") == "no_evaluable":
            continue
        k = (f"{r['esquema']}.{r['tabla']}", r["columna"])
        evaluables.add(k)
        if r["sensible"] == "si":
            pos.add(k)
    return pos, evaluables


def verdad_relaciones(ctx):
    v = ctx.perfil["verdad"]["relaciones"]
    out = set()
    if v.startswith("fk:"):
        con = comun.conectar(v[3:])
        cur = con.cursor()
        cur.execute("""select n.nspname || '.' || c.relname, a.attname, nf.nspname || '.' || cf.relname || '.' || af.attname
                       from pg_constraint p join pg_class c on c.oid = p.conrelid join pg_namespace n on n.oid = c.relnamespace
                       join pg_class cf on cf.oid = p.confrelid join pg_namespace nf on nf.oid = cf.relnamespace
                       join pg_attribute a on a.attrelid = c.oid and a.attnum = p.conkey[1]
                       join pg_attribute af on af.attrelid = cf.oid and af.attnum = p.confkey[1]
                       where p.contype = 'f' and array_length(p.conkey, 1) = 1""")
        out = {tuple(r) for r in cur.fetchall()}
        con.close()
        return out
    esq = ctx.perfil["esquemas"][0]
    for r in comun.leer_csv(comun.RAIZ / v):
        t = r["tabla"] if "." in r["tabla"] else f"{esq}.{r['tabla']}"
        a = r["apunta_a"] if r["apunta_a"].count(".") == 2 else f"{esq}.{r['apunta_a']}"
        out.add((t, r["columna"], a))
    return out


def ejecutar(ctx, params):
    det = comun.leer_csv(ctx.ruta("detecciones.csv"))
    tl = {(r["tabla"], r["columna"]): r for r in comun.leer_csv(ctx.ruta("texto_libre.csv"))}
    esquema = comun.leer_json(ctx.ruta("esquema.json"))
    aprobado = []
    for r in det:
        k = (r["tabla"], r["columna"])
        texto = k in tl and tl[k]["marcada"] == "True"
        if r["marcada"] == "True" or texto:
            aprobado.append({"tabla": r["tabla"], "columna": r["columna"], "tipo": r["tipo"],
                             "entidad": r["entidad"] or ("TEXTO_LIBRE" if texto else ""),
                             "origen": ("llm" if r["marcada_llm"] == "True" else "presidio" if r["marcada"] == "True"
                                        else "gliner2"),
                             "texto_libre": texto})
    comun.escribir_csv(ctx.ruta("catalogo_aprobado.csv"), aprobado,
                       ["tabla", "columna", "tipo", "entidad", "origen", "texto_libre"])
    props = comun.leer_csv(ctx.ruta("relaciones_propuestas.csv"))
    comun.escribir_csv(ctx.ruta("relaciones_aprobadas.csv"), props, list(props[0]) if props else ["tabla"])

    # --- medición contra la verdad (no la usa el flujo)
    pos, evaluables = verdad_columnas(ctx)
    marc = {(r["tabla"], r["columna"]) for r in aprobado} & evaluables
    vp = len(marc & pos)
    prec = vp / len(marc) if marc else 0.0
    rec = vp / len(pos) if pos else 0.0
    perdidas = sorted(f"{t}.{c}" for t, c in pos - marc)
    vr = verdad_relaciones(ctx)
    decl = {(f["hijo"], f["columna"], f"{f['padre']}.{f['referencia']}") for f in esquema["fks_declaradas"]}
    aprob = {(r["tabla"], r["columna"], r["apunta_a"]) for r in props} | decl
    no_decl = vr - decl
    res = {"modo": params.get("modo", "aceptar_todo"), "columnas_aprobadas": len(aprobado),
           "relaciones_aprobadas": len(props),
           "medicion_contra_la_verdad": {
               "columnas": {"sensibles_en_la_verdad": len(pos), "evaluables": len(evaluables),
                            "aprobadas_evaluables": len(marc), "verdaderos_positivos": vp,
                            "precision": round(prec, 3), "exhaustividad": round(rec, 3),
                            "f1": round(2 * prec * rec / (prec + rec), 3) if prec + rec else 0.0,
                            "sensibles_no_aprobadas": perdidas},
               "relaciones": {"no_declaradas_en_la_verdad": len(no_decl),
                              "encontradas": len(no_decl & aprob),
                              "propuestas_fuera_de_la_verdad": len(aprob - vr - decl),
                              "no_encontradas": sorted(".".join(x[:2]) + " -> " + x[2] for x in no_decl - aprob)}}}
    comun.escribir_json(ctx.ruta("revision.json"), res)
    return res
