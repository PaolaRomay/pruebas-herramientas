"""Paso 6b · Generalizar los cuasi-identificadores con ARX (f05), después de enmascarar y antes de validar.

El enmascarado de f01 cambia los identificadores pero deja sexo, edad, estado civil o ubicación gruesa como están, y
la validación rechaza la salida por riesgo de inferencia. Este paso arma un registro por paciente con esos datos, le
pide a ARX la generalización mínima que cumple k-anonimato (con un límite de supresión) y la aplica sobre la base
como recodificación global: el mismo valor se generaliza igual en todas las filas.

Cuasi-identificadores (sin mirar la verdad ni los nombres; salen del catálogo aprobado y de reglas.csv):
  - DEMOGRAFICO que quedó como estaba;
  - LOCATION que quedó (ubicación gruesa) o que sigue diciendo algo (código postal recortado, coordenada redondeada);
    las ubicaciones que se generalizaron a otra columna («generalizada a X») copian a X al final;
  - DATE_TIME de la tabla del paciente con ≥ 90 % de valores (la fecha de nacimiento, no la de muerte);
  solo en tablas con camino al paciente. En tablas con varias filas por paciente, el registro toma la primera.
Jerarquías genéricas (por tipo, no por nombre):
  - número: valor → intervalo de ancho s → 2s → 4s → * (s «redondo», cerca de rango / 20);
  - fecha: valor → año → 5 años → 10 → 20 → *;
  en los dos se escribe el menor valor real del grupo (no se inventan valores fuera del dominio);
  - texto: valor → primera palabra (si agrupa algo) → *.
  El nivel más alto se escribe como '*' en texto y NULL en el resto (si la columna no admite nulos, el menor valor
  real de la columna, una constante). Los pacientes suprimidos por ARX quedan con
  todos sus cuasi-identificadores en el nivel más alto (no se borran: se rompería la integridad).
Salida: generalizar.json (cuasi-identificadores, niveles, suprimidos, riesgo de ARX antes y después).
"""
import csv
import json
import math
import subprocess
import time

from . import comun
from .anonimizar import caminos_al_paciente, grafo

NUMERICOS = {"smallint", "integer", "bigint", "numeric", "real", "double precision"}
ENTEROS = {"smallint", "integer", "bigint"}
FECHAS = {"date", "timestamp without time zone", "timestamp with time zone"}
JAR = comun.RAIZ / "pruebas" / "B3-arx" / "salidas_grandes" / "lib" / "libarx-3.9.2.jar"
IMAGEN = "eclipse-temurin:21-jdk"
NA = "NA"
TODO = "(todo)"   # nivel más alto en ARX: no «*», que ARX usa para marcar las filas suprimidas


def cuasi_identificadores(ctx, caminos, esquema):
    ancla = ctx.perfil["ancla"]["tabla"]
    tipos = {(t, c["nombre"]): c["tipo"] for t, i in esquema["tablas"].items() for c in i["columnas"]}
    qi, seguidores = [], []
    for r in comun.leer_csv(ctx.ruta("reglas.csv")):
        t, c, ent, clase = r["tabla"], r["columna"], r["entidad"], r["clase"]
        if t not in caminos:
            continue
        if ent == "DEMOGRAFICO" and clase.startswith("queda"):
            qi.append((t, c))
        elif ent == "LOCATION":
            if clase.startswith(("queda", "código postal", "coordenada")):
                qi.append((t, c))
            elif clase.startswith("generalizada a "):
                seguidores.append((t, c, clase.removeprefix("generalizada a ")))
        elif ent == "DATE_TIME" and t == ancla:
            n, con = comun.psql_anon(ctx.db_anon, f'select count(*), count("{c}") from {t}').split("|")
            if int(n) and int(con) / int(n) >= 0.9:
                qi.append((t, c))
    return [(t, c, tipos[(t, c)]) for t, c in qi], seguidores


def consulta_paciente(ctx, t, cam):
    """FROM + expresión de la clave del paciente para las filas de t (siguiendo el camino, ya enmascarado igual)."""
    if not cam:
        return f"{t} x0", f'x0."{ctx.perfil["ancla"]["clave"]}"::text'
    joins = [f'join {p} x{i + 1} on x{i + 1}."{ref}" = x{i}."{c}"' for i, (h, c, p, ref) in enumerate(cam[:-1])]
    return f"{t} x0 " + " ".join(joins), f'x{len(cam) - 1}."{cam[-1][1]}"::text'


# ------------------------------------------------------------------ jerarquías

def paso_redondo(x):
    if x <= 0:
        return 1
    e = 10 ** math.floor(math.log10(x))
    return next(m * e for m in (1, 2, 5, 10) if m * e >= x)


def jerarquia(valores, tipo, nulo=True):
    """Devuelve (filas de la jerarquía para ARX, función (valor original, nivel) -> valor a escribir, nivel más alto).

    En números y fechas se escribe el MENOR valor real del grupo (no el inicio del intervalo): así no se inventan
    valores fuera del dominio (una edad 18 no pasa a 15) y se conserva el formato de la columna."""
    vals = sorted(v for v in set(valores) if v != NA)
    if tipo in FECHAS or (tipo == "text" and vals and all(len(v) >= 10 and v[4] == "-" and v[:4].isdigit() for v in vals)):
        x = {v: int(v[:4]) for v in vals}
        anchos = [1, 5, 10, 20]
        etiqueta = lambda a, w: str(a) if w == 1 else f"{a // w * w}-{a // w * w + w - 1}"  # noqa: E731
        clave = lambda v, w: x[v] // w  # noqa: E731
    elif tipo in NUMERICOS:
        x = {v: float(v) for v in vals}
        rango = (max(x.values()) - min(x.values())) if x else 0
        s = paso_redondo(rango / 20)
        if tipo in ENTEROS:
            s = max(1, round(s))
        anchos = [s, 2 * s, 4 * s]
        fmt = lambda y: str(int(y)) if float(y).is_integer() else repr(round(y, 6))  # noqa: E731
        etiqueta = lambda y, w: f"[{fmt(math.floor(y / w) * w)},{fmt(math.floor(y / w) * w + w)})"  # noqa: E731
        clave = lambda v, w: math.floor(x[v] / w)  # noqa: E731
    else:
        primera = {v: v.replace("/", " ").split(" ")[0] for v in vals}
        usa = len(set(primera.values())) < len(vals)
        filas = [[v, primera[v], TODO] if usa else [v, TODO] for v in vals]
        alto = 2 if usa else 1
        escribir = lambda v, n: v if n == 0 else ("*" if n >= alto else primera[v])  # noqa: E731
        filas.append([NA] * alto + [TODO])   # sin valor: queda sin valor, pero arriba se junta con todos
        return filas, escribir, alto
    menor = {}   # (nivel, grupo) -> menor valor real del grupo
    for v in vals:
        for n, w in enumerate(anchos, 1):
            k = (n, clave(v, w))
            if k not in menor or x[v] < x[menor[k]]:
                menor[k] = v
    filas = [[v] + [etiqueta(x[v], w) for w in anchos] + [TODO] for v in vals]
    alto = len(anchos) + 1
    # nivel más alto: sin valor; si la columna no admite nulos, el menor valor real de la columna (una constante)
    tope = None if nulo or not vals else min(vals, key=lambda v: x[v])
    escribir = lambda v, n: v if n == 0 else (tope if n >= alto else menor[(n, clave(v, anchos[n - 1]))])  # noqa: E731
    filas.append([NA] * alto + [TODO])   # sin valor: queda sin valor, pero arriba se junta con todos
    return filas, escribir, alto


# ------------------------------------------------------------------ ARX

def correr_arx(dir_trabajo, k, supresion, nombres):
    lib = dir_trabajo / "lib"
    lib.mkdir(exist_ok=True)
    (lib / JAR.name).write_bytes(JAR.read_bytes())
    (dir_trabajo / "ArxGeneralizar.java").write_bytes((comun.PROTO / "pasos" / "ArxGeneralizar.java").read_bytes())
    cmd = (f"mkdir -p clases && javac -cp lib/{JAR.name} -d clases ArxGeneralizar.java && "
           f"java -Xmx2g -cp lib/{JAR.name}:clases ArxGeneralizar . {k} {supresion} {','.join(nombres)}")
    r = subprocess.run(["docker", "run", "--rm", "-v", f"{dir_trabajo}:/w", "-w", "/w", IMAGEN, "sh", "-c", cmd],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ARX: " + r.stderr[-800:])
    return json.loads(r.stdout.strip().splitlines()[-1])


# ------------------------------------------------------------------ paso

def ejecutar(ctx, params):
    t0 = time.time()
    k, supresion = params.get("k", 5), params.get("supresion", 0.1)
    esquema = comun.leer_json(ctx.ruta("esquema.json"))
    caminos = caminos_al_paciente(ctx, esquema, grafo(ctx, esquema))
    qi, seguidores = cuasi_identificadores(ctx, caminos, esquema)
    ancla = ctx.perfil["ancla"]["tabla"]
    con = comun.conectar(ctx.db_anon, comun.PUERTO_ANON)
    cur = con.cursor()
    # registro por paciente: todos los pacientes de la tabla ancla + la primera fila de cada tabla
    frm, pac = consulta_paciente(ctx, ancla, [])
    cur.execute(f"select distinct {pac} from {frm}")
    pacientes = sorted(r[0] for r in cur.fetchall())
    registro = {p: {} for p in pacientes}
    por_tabla = {}
    for i, (t, c, tipo) in enumerate(qi):
        por_tabla.setdefault(t, []).append((f"q{i}", c))
    for t, cols in por_tabla.items():
        frm, pac = consulta_paciente(ctx, t, caminos[t])
        sel = ", ".join(f'x0."{c}"::text' for _, c in cols)
        cur.execute(f"select distinct on (1) {pac}, {sel} from {frm} order by 1, x0.ctid")
        for fila in cur.fetchall():
            if fila[0] in registro:
                for (q, _), v in zip(cols, fila[1:]):
                    registro[fila[0]][q] = NA if v is None else v.replace(";", ",")
    nombres = [f"q{i}" for i in range(len(qi))]
    trabajo = ctx.grandes / "arx"
    trabajo.mkdir(parents=True, exist_ok=True)
    with open(trabajo / "registro.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["fila"] + nombres)
        for j, p in enumerate(pacientes):
            w.writerow([j] + [registro[p].get(q, NA) for q in nombres])
    escribir, altos, todos, nulo = {}, {}, {}, {}
    for q, (t, c, tipo) in zip(nombres, qi):
        # la jerarquía cubre todos los valores de la columna (también las filas que no son la primera del paciente)
        cur.execute(f'select distinct "{c}"::text from {t} where "{c}" is not null')
        todos[q] = [r[0] for r in cur.fetchall()]
        cur.execute("select is_nullable = 'YES' from information_schema.columns where table_schema || '.' || "
                    "table_name = %s and column_name = %s", (t, c))
        nulo[q] = cur.fetchone()[0]
        filas, escribir[q], altos[q] = jerarquia([v.replace(";", ",") for v in todos[q]], tipo, nulo[q])
        with open(trabajo / f"jerarquia_{q}.csv", "w", newline="", encoding="utf-8") as f:
            csv.writer(f, delimiter=";").writerows(filas)
    arx = correr_arx(trabajo, k, supresion, nombres)
    if not arx.get("solucion_encontrada"):
        raise RuntimeError(f"ARX no encontró una generalización con k = {k} y supresión {supresion}")
    # aplicar los niveles (recodificación global) con los valores originales de cada columna (no solo los del registro)
    cambios = {}
    for q, (t, c, tipo) in zip(nombres, qi):
        n = arx["niveles"][q]
        if n == 0:
            continue
        vals = todos[q]
        mapa = [(v, escribir[q](v.replace(";", ","), n)) for v in vals]
        cur.execute("drop table if exists pg_temp.m; create temp table m (v text, n text)")
        cur.executemany("insert into m values (%s, %s)", mapa)
        cur.execute(f'update {t} x set "{c}" = m.n::{tipo} from m where x."{c}"::text = m.v')
        cambios[f"{t}.{c}"] = {"nivel": n, "de": altos[q], "valores_distintos_antes": len(vals),
                               "valores_distintos_despues": len({x for _, x in mapa})}
    # pacientes suprimidos: todos sus cuasi-identificadores al nivel más alto
    sup = [pacientes[j] for j in arx.get("suprimidas", [])]
    if sup:
        for q, (t, c, tipo) in zip(nombres, qi):
            frm, pac = consulta_paciente(ctx, t, caminos[t])
            if tipo not in NUMERICOS | FECHAS:
                arriba = "'*'"
            elif nulo[q]:
                arriba = "null"
            else:
                arriba = f"(select min(\"{c}\") from {t})"
            cur.execute(f'update {t} y set "{c}" = {arriba} from (select x0.ctid as id from {frm} '
                        f"where {pac} = any(%s)) s where y.ctid = s.id", (sup,))
    # ubicaciones generalizadas a otra columna: copian el resultado
    for t, c, de in seguidores:
        cur.execute(f'update {t} set "{c}" = "{de}"::text')
    con.close()
    res = {"k": k, "limite_supresion": supresion, "pacientes": len(pacientes),
           "cuasi_identificadores": [f"{t}.{c}" for t, c, _ in qi],
           "seguidores": [f"{t}.{c} = {d}" for t, c, d in seguidores],
           "niveles": {f"{t}.{c}": f"{arx['niveles'][q]} de {altos[q]}" for q, (t, c, _) in zip(nombres, qi)},
           "columnas_generalizadas": cambios, "pacientes_suprimidos": len(sup),
           "arx": {x: arx.get(x) for x in ("arx", "algoritmo", "riesgo_antes", "riesgo_despues", "clases_equivalencia",
                                           "clase_min", "perdida_informacion", "segundos")},
           "segundos": round(time.time() - t0, 1)}
    comun.escribir_json(ctx.ruta("generalizar.json"), res)
    return {x: res[x] for x in ("cuasi_identificadores", "niveles", "pacientes_suprimidos")} | {
        "riesgo_maximo_arx": f"{arx['riesgo_antes']['riesgo_maximo']:.2f} → {arx['riesgo_despues']['riesgo_maximo']:.2f}"}
