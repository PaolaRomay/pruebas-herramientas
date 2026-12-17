"""Paso 6 de f02 · Sintetizar en lugar de anonimizar: MOSTLY AI aprende el subconjunto y genera una base nueva, y
después las funciones del país reemplazan nombres, documentos, contacto y ubicación fina.

Alcance: las tablas y columnas que necesita el destino. Se usan las de las pruebas por herramienta (D2m / D2s para
MIMIC y Synthea, D2u / D2e para la clínica), las mismas que mide el paso 7, para poder comparar «herramienta sola»
con «dentro del flujo». En un sistema real, el alcance lo elige el usuario.

1. Exporta el subconjunto (paso 5) a Parquet: solo el alcance; las fechas guardadas como texto pasan a fecha.
2. Entrena MOSTLY AI y genera tantos pacientes como tiene el subconjunto (mostly_sintetizar.py, en ../.venv; mismo
   uso del SDK que D2, 5 minutos máximo por tabla).
3. Carga lo sintético en salud-anon con el esquema del subconjunto (solo el alcance, sin FK ni NOT NULL: la
   integridad la mide el paso 7). Las claves sintéticas son textos («mostly…»): las enteras se renumeran 1..n, igual
   en la tabla y en sus hijas.
4. Posproceso con las reglas que el generador de f01 decidió para esas columnas desde el catálogo aprobado, solo las
   de identidad (nombre, documento, teléfono, correo, dirección, código postal, coordenadas, ubicación generalizada).
   Las fechas, los ids y lo que «queda» no se tocan: ya son sintéticos. La prueba en español mostró que los
   sintetizadores inventan nombres letra por letra y documentos inválidos, y rompen la coherencia geográfica.
Salida: sintetizar.json, reglas.csv (las aplicadas).
"""
import json
import subprocess
import time

from . import comun
from .anonimizar import iniciar
from .validar import definiciones

POSPROCESO = ("nombre", "documento", "teléfono", "correo", "dirección", "código postal", "coordenada",
              "generalizada a", "ciudad falsa")
ENTEROS = {"smallint", "integer", "bigint"}


def exportar(ctx, tablas, dest):
    import pandas as pd
    dest.mkdir(parents=True, exist_ok=True)
    eng = comun.motor(ctx.db_sub)
    formatos, filas = {}, {}
    with eng.connect() as c:
        for t, (esq, pk, fks, cols, filtro) in tablas.items():
            where = f" where {filtro}" if filtro else ""
            df = pd.read_sql(f"select {', '.join(cols)} from {esq}.{t}{where}", c)
            for col in df.columns:   # fechas guardadas como texto ISO (Synthea) -> fecha; se recuerda el formato
                v = df[col].dropna()
                es_texto = df[col].dtype == object or pd.api.types.is_string_dtype(df[col])   # pandas 3: StringDtype
                if es_texto and len(v) and v.astype(str).str.match(r"^\d{4}-\d{2}-\d{2}").all():
                    largo = v.astype(str).str.len().max()
                    formatos[(t, col)] = "%Y-%m-%d" if largo == 10 else "%Y-%m-%dT%H:%M:%SZ"
                    df[col] = pd.to_datetime(df[col].replace("", None), utc=True).dt.tz_localize(None)
            df.to_parquet(dest / f"{t}.parquet", index=False)
            filas[t] = len(df)
    return formatos, filas


def crear_destino(ctx, tablas):
    """Esquema del subconjunto en salud-anon, reducido al alcance."""
    db = ctx.db_anon
    comun.psql_anon("postgres", f"drop database if exists {db} with (force); create database {db};")
    dump = subprocess.run(["docker", "exec", "pagila-db", "pg_dump", "-U", "postgres", "-Fc", "--schema-only",
                           "--no-owner", "--no-privileges", ctx.db_sub], capture_output=True, check=True).stdout
    r = subprocess.run(["docker", "exec", "-i", "salud-anon", "pg_restore", "-U", "postgres", "--no-owner", "-d", db],
                       input=dump, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode()[-2000:])
    alcance = {f"{e}.{t}": cols for t, (e, pk, fks, cols, f) in tablas.items()}
    esquemas = ", ".join(f"'{e}'" for e in ctx.perfil["esquemas"])
    con = comun.conectar(db, comun.PUERTO_ANON)
    cur = con.cursor()
    cur.execute(f"""select n.nspname, c.relname, k.conname from pg_constraint k join pg_class c on c.oid = k.conrelid
                    join pg_namespace n on n.oid = c.relnamespace where k.contype = 'f' and n.nspname in ({esquemas})""")
    for e, t, k in cur.fetchall():
        cur.execute(f'alter table "{e}"."{t}" drop constraint "{k}"')
    cur.execute(f"""select n.nspname || '.' || c.relname from pg_class c join pg_namespace n on n.oid = c.relnamespace
                    where c.relkind = 'r' and n.nspname in ({esquemas})""")
    for (t,) in cur.fetchall():
        if t not in alcance:
            cur.execute(f"drop table {t} cascade")
            continue
        cur.execute("select column_name, is_nullable from information_schema.columns "
                    "where table_schema || '.' || table_name = %s", (t,))
        for c, nul in cur.fetchall():
            if c not in alcance[t]:
                cur.execute(f'alter table {t} drop column "{c}" cascade')
            elif nul == "NO":
                try:
                    cur.execute(f'alter table {t} alter column "{c}" drop not null')
                except Exception:   # columna de la clave primaria: queda NOT NULL
                    pass
    con.close()


def cargar(ctx, tablas, sint, formatos, renumerar=True):
    import io
    con = comun.conectar(ctx.db_anon, comun.PUERTO_ANON)
    cur = con.cursor()
    tipos = {}
    for t, (e, pk, fks, cols, f) in tablas.items():
        cur.execute("select a.attname, format_type(a.atttypid, a.atttypmod) from pg_attribute a "
                    "where a.attrelid = %s::regclass and a.attnum > 0 and not a.attisdropped", (f"{e}.{t}",))
        tipos[t] = dict(cur.fetchall())
    # claves enteras: «mostly…» -> 1..n, igual en la tabla y en las hijas
    renumeradas = []
    for t, (e, pk, fks, cols, f) in tablas.items():
        if renumerar and pk and tipos[t][pk] in ENTEROS:
            mapa = {v: i for i, v in enumerate(sint[t][pk].dropna().unique(), 1)}
            sint[t][pk] = sint[t][pk].map(mapa)
            for h, (_, _, fks_h, _, _) in tablas.items():
                for col, padre, _ in fks_h:
                    if padre == t:
                        sint[h][col] = sint[h][col].map(mapa)
            renumeradas.append(f"{t}.{pk}")
    filas = {}
    for t, (e, pk, fks, cols, f) in tablas.items():
        if t not in sint:
            continue
        df = sint[t][cols].copy()
        for col in cols:
            if (t, col) in formatos:
                df[col] = df[col].dt.strftime(formatos[(t, col)])
        cur.execute("drop table if exists pg_temp.s; create temp table s (" +
                    ", ".join(f'"{c}" text' for c in cols) + ")")
        buf = io.StringIO()
        df.to_csv(buf, index=False, header=False, na_rep="\\N")
        buf.seek(0)
        cur.copy_expert("copy s from stdin with (format csv, null '\\N')", buf)
        exprs = [f'round("{c}"::numeric)::{tipos[t][c]}' if tipos[t][c] in ENTEROS else f'"{c}"::{tipos[t][c]}'
                 for c in cols]
        cur.execute(f"insert into {e}.{t} ({', '.join(chr(34) + c + chr(34) for c in cols)}) "
                    f"select {', '.join(exprs)} from s")
        filas[t] = cur.rowcount
    con.close()
    return filas, renumeradas


def posprocesar(ctx, tablas, reglas_de):
    alcance = {(f"{e}.{t}", c) for t, (e, pk, fks, cols, f) in tablas.items() for c in cols}
    ruta = comun.PROTO / "flujos" / reglas_de / "resultados" / ctx.base / "reglas.csv"
    aplicar, filas = {}, []
    for r in comun.leer_csv(ruta):
        if (r["tabla"], r["columna"]) not in alcance:
            continue
        if r["regla"] and r["clase"].startswith(POSPROCESO):
            aplicar.setdefault(r["tabla"], []).append(f'"{r["columna"]}" = {r["regla"]}')
            filas.append(r)
        else:
            filas.append(dict(r, regla="", clase="sintético (sin posproceso): " + r["clase"]))
    for t, sets in aplicar.items():   # un UPDATE por tabla: todas las funciones ven los valores sintéticos
        comun.psql_anon(ctx.db_anon, f"update {t} set {', '.join(sets)};")
    comun.escribir_csv(ctx.ruta("reglas.csv"), filas, list(filas[0]) if filas else ["tabla"])
    return {t: len(s) for t, s in aplicar.items()}


def restricciones(ctx, tablas, datos=None, min_por_combinacion=20):
    """Reglas aprobadas (paso «reglas») que MOSTLY AI puede respetar al generar: dentro de una tabla, orden →
    Inequality, dependencias → FixedCombinations (una por grupo de columnas unidas, solo si cada combinación tiene en
    promedio `min_por_combinacion` filas: si no, MOSTLY AI las reemplaza todas por _RARE_). Cada columna en una sola
    restricción (lo exige el SDK); el resto queda para el corrector."""
    ruta = ctx.ruta("reglas_negocio.json")
    if not ruta.exists():
        return [], []
    nombre = {f"{e}.{t}": t for t, (e, *_r) in tablas.items()}
    usadas, out, fuera = set(), [], []
    reglas = [r for r in comun.leer_json(ruta) if r.get("aprobada") and r.get("en_alcance")]

    def partes(c):
        t, col = c.rsplit(".", 1)
        return nombre.get(t), col
    for r in reglas:
        if r["tipo"] != "orden":
            continue
        (ta, a), (tb, b) = partes(r["menor"]), partes(r["mayor"])
        if ta and ta == tb and not ({(ta, a), (tb, b)} & usadas):
            out.append({"type": "Inequality", "config": {"tableName": ta, "lowColumn": a, "highColumn": b}})
            usadas |= {(ta, a), (tb, b)}
        else:
            fuera.append(r)
    grupos = []   # dependencias dentro de una tabla: columnas unidas
    for r in reglas:
        if r["tipo"] != "dependencia":
            continue
        (ta, a), (tb, b) = partes(r["determinante"]), partes(r["dependiente"])
        if not ta or ta != tb:
            fuera.append(r)
            continue
        g = {(ta, a), (ta, b)}
        for x in [x for x in grupos if x & g]:
            g |= x
            grupos.remove(x)
        grupos.append(g)
    for g in grupos:
        if g & usadas:
            continue
        t = next(iter(g))[0]
        df = datos.get(t) if datos else None
        if df is not None:   # combinaciones casi únicas: MOSTLY AI las tapa con _RARE_ (f02c, primera corrida)
            combos = df[sorted(c for _, c in g)].drop_duplicates().shape[0]
            if len(df) / max(combos, 1) < min_por_combinacion:
                fuera.append({"tipo": "FixedCombinations sin apoyo", "columnas": sorted(c for _, c in g),
                              "filas_por_combinacion": round(len(df) / max(combos, 1), 1)})
                continue
        out.append({"type": "FixedCombinations", "config": {"tableName": t, "columns": sorted(c for _, c in g)}})
        usadas |= g
    return out, fuera


def ejecutar(ctx, params):
    import pandas as pd
    t0 = time.time()
    tablas = definiciones(ctx)["tablas"]
    trabajo = ctx.grandes / "sintesis"
    formatos, filas_real = exportar(ctx, tablas, trabajo / "entrada")
    ancla = ctx.perfil["ancla"]["tabla"].split(".")[-1]
    orden = [ancla] + [t for t in tablas if t != ancla]
    (trabajo / "tablas.json").write_text(json.dumps(
        [{"nombre": t, "pk": tablas[t][1], "fks": [[c, p] for c, p, _ in tablas[t][2]]} for t in orden]))
    pacientes = filas_real[ancla]
    entrada = {t: pd.read_parquet(trabajo / "entrada" / f"{t}.parquet") for t in tablas}
    restr, sin_restr = restricciones(ctx, tablas, entrada, params.get("min_filas_por_combinacion", 20)) \
        if params.get("restricciones") and not params.get("reusar_sintesis") else ([], [])
    if not params.get("reusar_sintesis"):
        (trabajo / "restricciones.json").write_text(json.dumps(restr))
    t1 = time.time()
    if params.get("reusar_sintesis"):   # experimento: misma salida sintética que otro flujo, sin volver a entrenar
        otro = comun.PROTO / "flujos" / params["reusar_sintesis"] / "salidas_grandes" / ctx.base / "sintesis"
        sint = {t: pd.read_parquet(otro / "sintetico" / f"{t}.parquet") for t in tablas}
        mostly = dict(json.loads((otro / "mostly.json").read_text()), reusada_de=params["reusar_sintesis"])
        restr = json.loads((otro / "restricciones.json").read_text()) if (otro / "restricciones.json").exists() else []
    else:
        if (trabajo / "mostly.json").exists():
            (trabajo / "mostly.json").unlink()
        py = comun.RAIZ.parent / ".venv" / "bin" / "python"
        semilla = params.get("semilla")
        r = subprocess.run([str(py), str(comun.PROTO / "pasos" / "mostly_sintetizar.py"), str(trabajo),
                            str(params.get("max_minutos_por_tabla", 5)), str(pacientes),
                            "-" if semilla is None else str(semilla)],
                           capture_output=True, text=True, cwd=comun.RAIZ)
        if not (trabajo / "mostly.json").exists() or r.returncode != 0:
            raise RuntimeError("MOSTLY AI: " + (r.stderr or r.stdout)[-1500:])
        mostly = json.loads((trabajo / "mostly.json").read_text())
        sint = {t: pd.read_parquet(trabajo / "sintetico" / f"{t}.parquet") for t in tablas}
    t_sint = time.time() - t1
    crear_destino(ctx, tablas)
    filas_sint, renumeradas = cargar(ctx, tablas, sint, formatos)
    iniciar(ctx)
    # f02c corrige antes del posproceso de identidad (que lo hace el paso corregir_reglas al final)
    pos = posprocesar(ctx, tablas, params.get("reglas_de", "f01-recomendado")) if params.get("posprocesar", True) else {}
    res = {"base_destino": ctx.db_anon, "herramienta": "MOSTLY AI (SDK local)", "alcance": {
               t: len(v[3]) for t, v in tablas.items()}, "pacientes": pacientes,
           "filas_real": filas_real, "filas_sinteticas": filas_sint, "claves_renumeradas": renumeradas,
           "fechas_como_texto": sorted(f"{t}.{c}" for t, c in formatos),
           "posproceso_columnas_por_tabla": pos, "restricciones": restr,
           "reglas_para_el_corrector": len(sin_restr), "mostly": mostly,
           "segundos": {"sintetizar": round(t_sint, 1), "total": round(time.time() - t0, 1)}}
    comun.escribir_json(ctx.ruta("sintetizar.json"), res)
    return {k: res[k] for k in ("pacientes", "filas_real", "filas_sinteticas", "posproceso_columnas_por_tabla")} | {
        "segundos": res["segundos"]}
