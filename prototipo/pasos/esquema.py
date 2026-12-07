"""Paso 1 · Leer el esquema del catálogo de PostgreSQL: tablas, columnas y tipos, claves primarias, FK declaradas
y cantidad de filas. Salida: esquema.json."""
from . import comun


def ejecutar(ctx, params):
    con = comun.conectar(ctx.perfil["db"])
    cur = con.cursor()
    esq = tuple(ctx.perfil["esquemas"])
    cur.execute("""select c.table_schema || '.' || c.table_name, c.column_name, c.data_type, c.udt_name
                   from information_schema.columns c join information_schema.tables t
                     on t.table_schema = c.table_schema and t.table_name = c.table_name and t.table_type = 'BASE TABLE'
                   where c.table_schema in %s order by 1, c.ordinal_position""", (esq,))
    tablas = {}
    for t, col, tipo, udt in cur.fetchall():
        tablas.setdefault(t, {"columnas": [], "pk": [], "filas": 0})["columnas"].append(
            {"nombre": col, "tipo": tipo if tipo != "USER-DEFINED" else udt, "udt": udt})
    cur.execute("""select n.nspname || '.' || c.relname, array_agg(a.attname order by k.ord)
                   from pg_constraint p join pg_class c on c.oid = p.conrelid join pg_namespace n on n.oid = c.relnamespace
                   cross join unnest(p.conkey) with ordinality k(att, ord)
                   join pg_attribute a on a.attrelid = c.oid and a.attnum = k.att
                   where p.contype = 'p' and n.nspname in %s group by 1, p.oid""", (esq,))
    for t, pk in cur.fetchall():
        if t in tablas:
            tablas[t]["pk"] = list(pk)
    cur.execute("""select n.nspname || '.' || c.relname, a.attname, nf.nspname || '.' || cf.relname, af.attname,
                          array_length(p.conkey, 1)
                   from pg_constraint p join pg_class c on c.oid = p.conrelid join pg_namespace n on n.oid = c.relnamespace
                   join pg_class cf on cf.oid = p.confrelid join pg_namespace nf on nf.oid = cf.relnamespace
                   join pg_attribute a on a.attrelid = c.oid and a.attnum = p.conkey[1]
                   join pg_attribute af on af.attrelid = cf.oid and af.attnum = p.confkey[1]
                   where p.contype = 'f' and n.nspname in %s order by 1, 2""", (esq,))
    fks = [{"hijo": h, "columna": c, "padre": p, "referencia": r, "columnas_en_la_fk": n}
           for h, c, p, r, n in cur.fetchall()]
    for t in tablas:
        cur.execute(f"select count(*) from {t}")
        tablas[t]["filas"] = cur.fetchone()[0]
    con.close()
    comun.escribir_json(ctx.ruta("esquema.json"), {"tablas": tablas, "fks_declaradas": fks})
    return {"tablas": len(tablas), "columnas": sum(len(t["columnas"]) for t in tablas.values()),
            "fk_declaradas": len(fks), "filas": sum(t["filas"] for t in tablas.values())}


def cargar(ctx):
    return comun.leer_json(ctx.ruta("esquema.json"))
