"""Reglas de negocio descubiertas, verificadas y aprobadas (propuesta del 2026-12-16, DECISIONES 107).

Tres pasos, sin reglas escritas a mano para la base:
  1. proponer   el perfilado: HyFD (Metanome, dependencias funcionales), Hydra (Metanome, restricciones de negación
                exactas; con un cambio propio de una línea para comparar con < y <= dentro de una fila) y un perfilador
                propio de pares (orden aproximado entre dos fechas o dos números); y el LLM local (reglas con sentido a
                partir del esquema). DCFinder (aproximadas) se probó y se descartó: con el mismo cambio devuelve una
                restricción vacía (R1, 2026-12-16);
  2. verificar  cada regla se mide sobre la base real y queda si la cumple al menos el `umbral` de las filas
                evaluables (parámetro de la corrida);
  3. aprobar    lo hace el usuario; en las pruebas, simulado (aceptar todo lo verificado).

Formato común de una regla (dict, se guarda como JSON):
  orden        {"tipo": "orden", "menor": "t.c", "mayor": "t.c", "estricta": false}
               fechas comparadas por día; las columnas pueden estar en tablas unidas por una relación aprobada
  dependencia  {"tipo": "dependencia", "determinante": "t.c", "dependiente": "t.c"}
  condicion    {"tipo": "condicion", "si": {"columna": "t.c", "prefijos": [...]},
                "entonces": {"columna": "t.c", "valores": [...] | "prohibidos": [...]}}
               (valores y prohibidos también se comparan por prefijo)
  rango_anios  {"tipo": "rango_anios", "si": {...} | null, "desde": "t.c", "hasta": "t.c", "min": a, "max": b}
Cada regla lleva además "origen" (hyfd, hydra, pares, llm; varios separados por «+»).

Las tablas se unen siguiendo las relaciones aprobadas del flujo (`relaciones_aprobadas.csv`), sin conocer la base.
"""
import json
import subprocess
import time
from collections import deque
from pathlib import Path

import numpy as np
import pandas as pd

from . import comun

EXT = (comun.RAIZ.parent / "herramientas-externas" / "metanome").resolve()
CLI = "metanome-cli-1.2-SNAPSHOT.jar"
ALGORITMOS = {
    "hyfd": ("HyFD-1.2-SNAPSHOT.jar", "de.metanome.algorithms.hyfd.HyFD", "INPUT_GENERATOR"),
    "hydra": ("hydra-1.2-SNAPSHOT.jar", "de.hpi.naumann.dc.algorithms.hybrid.HydraMetanome", "INPUT"),
}
IMAGEN_JAVA = "eclipse-temurin:21-jre"
OPUESTO = {"LESS": ">=", "LESS_EQUAL": ">", "GREATER": "<=", "GREATER_EQUAL": "<"}
DIA0 = pd.Timestamp("1800-01-01")   # todas las fechas en días positivos: Hydra solo compara columnas con
                                    # promedios parecidos


# ------------------------------------------------------------------ datos y esquema

def leer_base(db, puerto=comun.PUERTO_ORIGEN, esquemas=("public",), solo=None):
    """Las tablas de los esquemas pedidos (o solo las de `solo`, «esq.tabla»), con el tipo de cada columna (fecha,
    numero, texto)."""
    with comun.conectar(db, puerto) as con:
        cur = con.cursor()
        cur.execute("""select table_schema || '.' || table_name, column_name, data_type from information_schema.columns
                       where table_schema = any(%s) order by table_schema, table_name, ordinal_position""",
                    (list(esquemas),))
        tipos = {}
        for t, c, dt in cur.fetchall():
            if solo and t not in solo:
                continue
            tipos.setdefault(t, {})[c] = ("fecha" if dt.startswith(("date", "timestamp")) else
                                          "numero" if dt in ("integer", "bigint", "smallint", "numeric", "real",
                                                             "double precision") else "texto")
        cur.execute("""select n.nspname || '.' || c.relname, a.attname from pg_constraint p
                       join pg_class c on c.oid = p.conrelid join pg_namespace n on n.oid = c.relnamespace
                       join pg_attribute a on a.attrelid = c.oid and a.attnum = any(p.conkey)
                       where p.contype in ('p', 'u') and n.nspname = any(%s)""", (list(esquemas),))
        claves = {(t, c) for t, c in cur.fetchall()}
    datos = {}
    with comun.motor(db, puerto).connect() as conn:
        for t in tipos:
            df = pd.read_sql(f'select * from {t}', conn)
            for c, k in tipos[t].items():
                if k == "fecha":
                    df[c] = pd.to_datetime(df[c], errors="coerce", utc=True).dt.tz_localize(None)
            datos[t] = df
    return datos, tipos, claves


def relaciones(ruta_csv):
    """[(tabla hija, columna, tabla padre, columna padre)] de las relaciones aprobadas que se cumplen."""
    out = []
    for r in comun.leer_csv(ruta_csv):
        if r.get("se_cumple", "sí") not in ("sí", "si", "True", "true"):
            continue
        esq, tp, cp = r["apunta_a"].rsplit(".", 2)
        out.append((r["tabla"], r["columna"], f"{esq}.{tp}", cp))
    return out


def columnas_id(tipos, claves, rels, catalogo=None):
    """Claves, columnas de relaciones y texto libre: no son candidatas a reglas."""
    fuera = set(claves)
    for th, ch, tp, cp in rels:
        fuera |= {(th, ch), (tp, cp)}
    for r in catalogo or []:
        if str(r.get("texto_libre")) == "True":
            fuera.add((r["tabla"], r["columna"]))
    return fuera


# ------------------------------------------------------------------ unir tablas por las relaciones

def camino(rels, a, b):
    """Camino más corto (sin dirección) entre dos tablas por las relaciones aprobadas: [(t1, c1, t2, c2), ...]."""
    if a == b:
        return []
    ady = {}
    for th, ch, tp, cp in rels:
        ady.setdefault(th, []).append((tp, (th, ch, tp, cp)))
        ady.setdefault(tp, []).append((th, (tp, cp, th, ch)))
    vistos, cola = {a: []}, deque([a])
    while cola:
        x = cola.popleft()
        for y, arista in ady.get(x, []):
            if y not in vistos:
                vistos[y] = vistos[x] + [arista]
                if y == b:
                    return vistos[y]
                cola.append(y)
    return None


def unir(datos, rels, columnas):
    """Un DataFrame con las columnas «t.c» pedidas, uniendo desde la primera tabla por los caminos más cortos.
    None si alguna tabla no tiene camino."""
    tablas = list(dict.fromkeys(c.rsplit(".", 1)[0] for c in columnas))
    base = tablas[0]
    df = datos[base].add_prefix(base + ".")
    unidas = {base}
    for t in tablas[1:]:
        if t in unidas:
            continue
        cam = None
        for u in unidas:
            c = camino(rels, u, t)
            if c is not None and (cam is None or len(c) < len(cam)):
                cam = c
        if cam is None:
            return None
        for t1, c1, t2, c2 in cam:
            if t2 in unidas:
                continue
            df = df.merge(datos[t2].add_prefix(t2 + "."), left_on=f"{t1}.{c1}", right_on=f"{t2}.{c2}", how="left")
            unidas.add(t2)
    return df[list(dict.fromkeys(columnas))]


# ------------------------------------------------------------------ 1. proponer: perfilado (Metanome)

def _metanome(alg, csvs, trabajo, config):
    jar, clase, clave = ALGORITMOS[alg]
    (trabajo / "archivos.txt").write_text("".join(f"{c.relative_to(trabajo)}\n" for c in csvs))
    salida = f"{alg}_{csvs[0].stem}"
    cmd = ["docker", "run", "--rm", "-v", f"{EXT}:/m:ro", "-v", f"{trabajo}:/w", "-w", "/w", IMAGEN_JAVA,
           "java", "-Xmx4g", "-cp", f"/m/{CLI}:/m/{jar}", "de.metanome.cli.App", "--algorithm", clase,
           "--files", "load:archivos.txt", "--file-key", clave, "--separator", ",", "--header", "-o", f"file:{salida}"]
    for k, v in config.items():
        cmd += ["--algorithm-config", f"{k}:{v}"]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"{alg} {csvs[0].name}: {p.stderr[-800:]}")
    res = trabajo / "results"
    out = []
    for f in res.glob(f"{salida}_*"):
        out += [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
        f.unlink()
    return out


def vistas(datos, tipos, rels, fuera):
    """Vistas para el perfilado.
    - categóricas (HyFD): por tabla, columnas de texto y números con pocos valores, sin ids ni texto libre;
    - ordenables (Hydra y el perfilador de pares): por tabla y por cada relación (hija + padre), fechas en días y números."""
    cat, num = {}, {}
    for t, df in datos.items():
        cols = [c for c in df.columns if (t, c) not in fuera]
        cs = [c for c in cols if tipos[t][c] == "texto" or (tipos[t][c] == "numero" and df[c].nunique() <= 50)]
        cs = [c for c in cs if df[c].nunique() > 1]
        if len(cs) >= 2:
            cat[t] = df[cs].rename(columns=lambda c: f"{t}.{c}")
        ns = [c for c in cols if tipos[t][c] in ("fecha", "numero") and df[c].nunique() > 1]
        if len(ns) >= 2:
            num[t] = [f"{t}.{c}" for c in ns]
    for th, ch, tp, cp in rels:
        a = [f"{th}.{c}" for c in datos[th].columns if (th, c) not in fuera and tipos[th][c] in ("fecha", "numero")
             and datos[th][c].nunique() > 1]
        b = [f"{tp}.{c}" for c in datos[tp].columns if (tp, c) not in fuera and tipos[tp][c] in ("fecha", "numero")
             and datos[tp][c].nunique() > 1]
        if a and b:
            num[f"{th}>{tp}"] = a + b
    return cat, num


def _a_numeros(df, tipos):
    out = pd.DataFrame(index=df.index)
    for c in df.columns:
        t, col = c.rsplit(".", 1)
        out[c] = (df[c] - DIA0).dt.days.astype("Int64") if tipos[t][col] == "fecha" else df[c]
    return out


def _nombre(c):
    return c.replace(".", "__").replace(">", "_a_")


def pares(df, tipos, umbral):
    """Perfilador propio: para cada par de columnas del mismo tipo (fechas o números), el orden que se cumple en al
    menos `umbral` de las filas con los dos valores."""
    out = []
    cols = list(df.columns)
    for i, a in enumerate(cols):
        for b in cols[i + 1:]:
            ta, tb = (tipos[x.rsplit(".", 1)[0]][x.rsplit(".", 1)[1]] for x in (a, b))
            if ta != tb:
                continue
            x, y = df[a], df[b]
            m = x.notna() & y.notna()
            n = int(m.sum())
            if n < 20:
                continue
            for menor, mayor, ok in ((a, b, (x[m] <= y[m]).mean()), (b, a, (y[m] <= x[m]).mean())):
                if ok >= umbral:
                    out.append({"tipo": "orden", "menor": menor, "mayor": mayor, "estricta": False, "origen": "pares"})
    return out


def perfilar(datos, tipos, rels, fuera, trabajo, umbral=0.95):
    """Propuestas del perfilado (reglas en el formato común) y tiempos."""
    trabajo = Path(trabajo)
    (trabajo / "csv").mkdir(parents=True, exist_ok=True)
    cat, num = vistas(datos, tipos, rels, fuera)
    props, tiempos, crudos = [], {"hyfd": 0.0, "hydra": 0.0, "pares": 0.0}, {"hyfd": 0, "hydra": 0, "pares": 0}
    for t, df in cat.items():
        f = trabajo / "csv" / f"{_nombre(t)}.csv"
        df.rename(columns=_nombre).to_csv(f, index=False)
        t0 = time.time()
        res = _metanome("hyfd", [f], trabajo, {"MAX_DETERMINANT_SIZE": 1})
        tiempos["hyfd"] += time.time() - t0
        crudos["hyfd"] += len(res)
        for r in res:
            izq = r["determinant"]["columnIdentifiers"]
            if len(izq) != 1:
                continue
            a = izq[0]["columnIdentifier"].replace("__", ".")
            dep = r["dependant"]
            b = (dep["columnIdentifiers"][0] if "columnIdentifiers" in dep else dep)["columnIdentifier"].replace("__", ".")
            if df[a].nunique() >= 0.9 * df[a].notna().sum():
                continue           # determinante (casi) único en la tabla: determina todo, no dice nada
            props.append({"tipo": "dependencia", "determinante": a, "dependiente": b, "origen": "hyfd"})
    for v, cols in num.items():
        df = unir(datos, rels, cols)
        if df is None:
            continue
        f = trabajo / "csv" / f"{_nombre(v)}.csv"
        nums = _a_numeros(df, tipos)
        nums.rename(columns=_nombre).to_csv(f, index=False)
        t0 = time.time()
        ps = pares(nums, tipos, umbral)
        tiempos["pares"] += time.time() - t0
        crudos["pares"] += len(ps)
        props += ps
        t0 = time.time()
        res = _metanome("hydra", [f], trabajo, {"NO_CROSS_COLUMN": "false"})
        tiempos["hydra"] += time.time() - t0
        crudos["hydra"] += len(res)
        for r in res:
            preds = r["predicates"]
            if len(preds) != 1:
                continue           # el corrector solo sabe de reglas de una comparación
            p = preds[0]
            if p.get("index1") != 0 or p.get("index2") != 0 or "column2" not in p:
                continue           # comparaciones entre dos filas: no son reglas de una fila
            a = p["column1"]["columnIdentifier"].replace("__", ".")
            b = p["column2"]["columnIdentifier"].replace("__", ".")
            ta, tb = (tipos[x.rsplit(".", 1)[0]][x.rsplit(".", 1)[1]] for x in (a, b))
            if ta != tb:
                continue           # una fecha contra un número no tiene sentido
            if p["op"] == "UNEQUAL":   # ¬(a ≠ b): a = b, dos órdenes
                props += [{"tipo": "orden", "menor": a, "mayor": b, "estricta": False, "origen": "hydra"},
                          {"tipo": "orden", "menor": b, "mayor": a, "estricta": False, "origen": "hydra"}]
                continue
            if p["op"] not in OPUESTO:
                continue
            op = OPUESTO[p["op"]]  # la restricción niega «a op_original b»: vale «a op b»
            menor, mayor = (a, b) if op in ("<", "<=") else (b, a)
            props.append({"tipo": "orden", "menor": menor, "mayor": mayor, "estricta": op in ("<", ">"),
                          "origen": "hydra"})
    return props, {"segundos": {k: round(v, 1) for k, v in tiempos.items()}, "resultados_crudos": crudos,
                   "vistas_categoricas": len(cat), "vistas_ordenables": len(num)}


# ------------------------------------------------------------------ 1. proponer: LLM

def _ancestros(rels, t):
    """Tablas a las que se llega desde t subiendo por las relaciones (sin t)."""
    out, pila = [], [t]
    while pila:
        x = pila.pop()
        for th, _, tp, _ in rels:
            if th == x and tp != t and tp not in out:
                out.append(tp)
                pila.append(tp)
    return out


def condicionales(datos, tipos, rels, fuera, umbral=0.95, minimo=20, max_valores=500, max_destino=10,
                  margen=0.2, angosto=0.5):
    """Buscador propio de reglas condicionales aproximadas (f02d). Para cada tabla, se une con sus ancestros y:
    - condición: para cada valor `a` de una columna categórica A con ≥ `minimo` filas, si una columna categórica B
      de pocos valores (≤ `max_destino`) toma un mismo valor `b` en ≥ `umbral` de esas filas, y `b` en toda la vista
      es al menos `margen` menos frecuente (si no, no dice nada), queda «si A = a entonces B = b». Los valores de A
      con el mismo (B, b) se juntan en una regla;
    - rango de años: para cada par de fechas (x ≤ y en ≥ `umbral` de las filas), los años entre x e y por valor `a`
      de A; si el intervalo central (`umbral` de las filas, redondeado a años) mide como mucho `angosto` del de toda
      la vista, queda «si A = a, entre min y max años». Los valores con el mismo intervalo se juntan.
    Devuelve propuestas en el formato común, con origen «condicionales»."""
    props = []
    cola = (1 - umbral) / 2
    # columnas de relación que son códigos (diagnostico.codigo_cie10 → cie10): acá sí sirven; los ids quedan afuera
    # igual por el mínimo de filas por valor
    fuera = set(fuera) - {(th, ch) for th, ch, _, _ in rels}
    for t in datos:
        anc = _ancestros(rels, t)
        def cols_de(x, pred):
            return [f"{x}.{c}" for c in datos[x].columns if (x, c) not in fuera and pred(x, c)]
        cat = lambda x, c: tipos[x][c] == "texto" and 1 < datos[x][c].nunique() <= max_valores  # noqa: E731
        fuentes = cols_de(t, cat)
        if not fuentes:
            continue
        destinos = [c for x in [t] + anc for c in cols_de(x, lambda x, c: tipos[x][c] in ("texto", "numero")
                                                          and 1 < datos[x][c].nunique() <= max_destino)]
        fechas = [c for x in [t] + anc for c in cols_de(x, lambda x, c: tipos[x][c] == "fecha")]
        df = unir(datos, rels, fuentes + destinos + fechas)
        if df is None:
            continue
        for a in fuentes:
            cuenta = df[a].value_counts()
            todos = [str(v) for v in cuenta.index]
            # las reglas comparan por prefijo: un valor que es prefijo de otro («Hemoglobina») no se puede expresar
            apoyados = [v for v in cuenta[cuenta >= minimo].index
                        if not any(o != str(v) and o.startswith(str(v)) for o in todos)]
            if not len(apoyados):
                continue
            sub = df[df[a].isin(apoyados)]
            for b in destinos:
                if b == a:
                    continue
                d = df[[a, b]].dropna().astype(str)
                if len(d) and d.groupby(a)[b].agg(lambda s: s.value_counts().iloc[0]).sum() / len(d) >= umbral:
                    continue   # A → B vale para todos los valores: es una dependencia (HyFD), no una condición
                base = df[b].astype(str).value_counts(normalize=True)
                grupos = {}
                for va, g in sub.groupby(a):
                    vc = g[b].dropna().astype(str).value_counts(normalize=True)
                    if len(vc) and vc.iloc[0] >= umbral and base.get(vc.index[0], 0) <= umbral - margen:
                        grupos.setdefault(vc.index[0], []).append(str(va))
                for vb, vas in grupos.items():
                    props.append({"tipo": "condicion", "si": {"columna": a, "prefijos": sorted(vas)},
                                  "entonces": {"columna": b, "valores": [vb]}, "origen": "condicionales"})
            for x in fechas:
                for y in fechas:
                    if x == y:
                        continue
                    anios = (_dias(df[y]) - _dias(df[x])) / 365.25
                    ok = anios.dropna()
                    if len(ok) < minimo or (ok >= 0).mean() < umbral:
                        continue
                    ancho_total = ok.quantile(1 - cola) - ok.quantile(cola)
                    grupos = {}
                    for va, g in anios[df[a].isin(apoyados)].groupby(df[a]):
                        g = g.dropna()
                        if len(g) < minimo:
                            continue
                        lo, hi = int(np.floor(g.quantile(cola))), int(np.ceil(g.quantile(1 - cola)))
                        if ancho_total > 0 and (hi - lo) <= angosto * ancho_total:
                            grupos.setdefault((lo, hi), []).append(str(va))
                    for (lo, hi), vas in grupos.items():
                        props.append({"tipo": "rango_anios", "si": {"columna": a, "prefijos": sorted(vas)},
                                      "desde": x, "hasta": y, "min": lo, "max": hi, "origen": "condicionales"})
    return props


INSTRUCCION = """Sos analista de datos. Abajo está el esquema de una base de datos (tablas, columnas con su tipo y
algunos valores de ejemplo, y las relaciones entre tablas). Proponé las REGLAS DE NEGOCIO que todo dato válido de
esta base debería cumplir, para poder generar datos sintéticos coherentes. Solo reglas con sentido para el dominio,
no casualidades. Usá exclusivamente estos tipos:

- orden: la columna «menor» no puede ser posterior / mayor que la columna «mayor» (por ejemplo, una fecha de fin no
  anterior a la de inicio; un evento hijo no anterior a su evento padre). Las dos columnas pueden estar en tablas
  distintas si hay relación entre ellas.
- dependencia: el valor de «determinante» fija el valor de «dependiente» (por ejemplo, una ciudad pertenece a una
  sola región).
- condicion: si la columna «si_columna» empieza con alguno de los «si_prefijos», la columna «entonces_columna» debe
  empezar con alguno de los «entonces_valores», o no puede empezar con ninguno de los «entonces_prohibidos» (usá uno
  de los dos). Por ejemplo, un código de diagnóstico que solo corresponde a un sexo.
- rango_anios: los años entre la fecha «desde» y la fecha «hasta» deben estar entre «min» y «max», opcionalmente
  solo cuando se cumple «si» (por ejemplo, una edad válida para cierto diagnóstico).

Nombrá cada columna como tabla.columna, exactamente como aparecen abajo. Para condicion y rango_anios, los prefijos
y valores deben ser valores reales de esas columnas. No incluyas las relaciones entre tablas (que un id exista en
otra tabla): ya se controlan aparte."""

ESQUEMA_JSON = {
    "type": "object",
    "properties": {"reglas": {"type": "array", "items": {
        "type": "object",
        "properties": {
            "tipo": {"type": "string", "enum": ["orden", "dependencia", "condicion", "rango_anios"]},
            "descripcion": {"type": "string"},
            "menor": {"type": "string"}, "mayor": {"type": "string"},
            "determinante": {"type": "string"}, "dependiente": {"type": "string"},
            "si_columna": {"type": "string"}, "si_prefijos": {"type": "array", "items": {"type": "string"}},
            "entonces_columna": {"type": "string"}, "entonces_valores": {"type": "array", "items": {"type": "string"}},
            "entonces_prohibidos": {"type": "array", "items": {"type": "string"}},
            "desde": {"type": "string"}, "hasta": {"type": "string"},
            "min": {"type": "number"}, "max": {"type": "number"}},
        "required": ["tipo", "descripcion"]}}},
    "required": ["reglas"]}


def proponer_llm(datos, tipos, rels, fuera, modelo="gemma4:12b-it-qat", muestras=5, crudo=None):
    a2 = comun.modulo("pruebas/salud/A2-llm-local/a2_llm_salud.py")
    lineas = []
    for t, df in datos.items():
        lineas.append(f"Tabla {t} ({len(df)} filas)")
        for c in df.columns:
            if (t, c) in fuera and tipos[t][c] == "texto" and df[c].nunique() > 0.9 * len(df):
                vs = "(identificador)"
            else:
                v = df[c].dropna()
                v = v.astype(str).value_counts().index[:muestras] if tipos[t][c] == "texto" else v.astype(str).head(muestras)
                vs = " | ".join(x[:40] for x in v)
            lineas.append(f"  - {t}.{c} ({tipos[t][c]}): {vs}")
    lineas.append("Relaciones:")
    lineas += [f"  - {th}.{ch} -> {tp}.{cp}" for th, ch, tp, cp in rels]
    prompt = INSTRUCCION + "\n\n" + "\n".join(lineas)
    t0 = time.time()
    r = a2.preguntar(modelo, prompt, ESQUEMA_JSON, {"temperature": 0, "seed": 1, "num_ctx": 16384})
    seg = time.time() - t0
    contenido = r["message"]["content"]
    if crudo:
        Path(crudo).write_text(contenido, encoding="utf-8")
    try:
        crudas = json.loads(contenido)["reglas"]
    except (json.JSONDecodeError, KeyError):
        crudas = []
    cols = {f"{t}.{c}" for t in tipos for c in tipos[t]}
    props, invalidas, relacion = [], 0, 0
    for x in crudas:
        tp = x.get("tipo")
        if tp == "orden":
            reg = {"tipo": "orden", "menor": x.get("menor"), "mayor": x.get("mayor"), "estricta": False}
            usa = [reg["menor"], reg["mayor"]]
        elif tp == "dependencia":
            reg = {"tipo": "dependencia", "determinante": x.get("determinante"), "dependiente": x.get("dependiente")}
            usa = [reg["determinante"], reg["dependiente"]]
        elif tp == "condicion":
            ent = {"columna": x.get("entonces_columna")}
            if x.get("entonces_prohibidos"):
                ent["prohibidos"] = x["entonces_prohibidos"]
            elif x.get("entonces_valores"):
                ent["valores"] = x["entonces_valores"]
            else:
                invalidas += 1
                continue
            if not x.get("si_prefijos"):
                invalidas += 1
                continue
            reg = {"tipo": "condicion", "si": {"columna": x.get("si_columna"), "prefijos": x["si_prefijos"]},
                   "entonces": ent}
            usa = [reg["si"]["columna"], reg["entonces"]["columna"]]
        elif tp == "rango_anios":
            si = ({"columna": x["si_columna"], "prefijos": x.get("si_prefijos") or []}
                  if x.get("si_columna") and x.get("si_prefijos") else None)
            reg = {"tipo": "rango_anios", "si": si, "desde": x.get("desde"), "hasta": x.get("hasta"),
                   "min": x.get("min"), "max": x.get("max")}
            usa = [reg["desde"], reg["hasta"]] + ([si["columna"]] if si else [])
        else:
            invalidas += 1
            continue
        if not all(u in cols for u in usa) or len(set(usa)) < 2:
            invalidas += 1
            continue
        if tp == "dependencia" and any({f"{th}.{ch}", f"{tp_}.{cp}"} == set(usa) for th, ch, tp_, cp in rels):
            relacion += 1
            continue
        reg["descripcion"] = x.get("descripcion", "")
        reg["origen"] = "llm"
        props.append(reg)
    return props, {"segundos": round(seg, 1), "propuestas_crudas": len(crudas), "invalidas": invalidas,
                   "eran_relaciones": relacion}


# ------------------------------------------------------------------ 2. verificar

def clave(r):
    """Identidad de una regla (para juntar la misma regla propuesta por varios orígenes)."""
    if r["tipo"] == "orden":
        return ("orden", r["menor"], r["mayor"])
    if r["tipo"] == "dependencia":
        return ("dependencia", r["determinante"], r["dependiente"])
    if r["tipo"] == "condicion":
        e = r["entonces"]
        return ("condicion", r["si"]["columna"], tuple(sorted(r["si"]["prefijos"])), e["columna"],
                "prohibidos" in e, tuple(sorted(map(str, e.get("valores") or e.get("prohibidos") or []))))
    return ("rango_anios", r["desde"], r["hasta"], r.get("si") and r["si"]["columna"],
            r.get("si") and tuple(sorted(r["si"]["prefijos"])), r["min"], r["max"])


def juntar(props):
    out = {}
    for r in props:
        k = clave(r)
        if k in out:
            ors = set(out[k]["origen"].split("+")) | {r["origen"]}
            out[k]["origen"] = "+".join(sorted(ors))
            out[k]["estricta"] = out[k].get("estricta", False) and r.get("estricta", False)
        else:
            out[k] = dict(r)
    return list(out.values())


def _columnas(r):
    if r["tipo"] == "orden":
        return [r["menor"], r["mayor"]]
    if r["tipo"] == "dependencia":
        return [r["determinante"], r["dependiente"]]
    if r["tipo"] == "condicion":
        return [r["si"]["columna"], r["entonces"]["columna"]]
    return [r["desde"], r["hasta"]] + ([r["si"]["columna"]] if r.get("si") else [])


def _dias(s):
    return (s - DIA0).dt.days if pd.api.types.is_datetime64_any_dtype(s) else pd.to_numeric(s, errors="coerce")


def _empieza(s, prefijos):
    s = s.astype(str)
    m = pd.Series(False, index=s.index)
    for p in prefijos:
        m |= s.str.startswith(str(p))
    return m


def evaluar(datos, rels, r):
    """(filas evaluables, filas que cumplen) de una regla sobre unos datos."""
    cols = _columnas(r)
    df = unir(datos, rels, cols)
    if df is None:
        return 0, 0
    if r["tipo"] == "orden":
        a, b = _dias(df[r["menor"]]), _dias(df[r["mayor"]])
        ok = a.notna() & b.notna()
        cumple = (a < b) if r.get("estricta") else (a <= b)
        return int(ok.sum()), int((cumple & ok).sum())
    if r["tipo"] == "dependencia":
        d = df[[r["determinante"], r["dependiente"]]].dropna().astype(str)
        if d.empty:
            return 0, 0
        mayoria = d.groupby(r["determinante"])[r["dependiente"]].agg(lambda s: s.value_counts().iloc[0]).sum()
        return len(d), int(mayoria)
    if r["tipo"] == "condicion":
        si = _empieza(df[r["si"]["columna"]].fillna(""), r["si"]["prefijos"])
        e = r["entonces"]
        col = df[e["columna"]].fillna("")
        val = ~_empieza(col, e["prohibidos"]) if "prohibidos" in e else _empieza(col, e["valores"])
        return int(si.sum()), int((si & val).sum())
    anios = (_dias(df[r["hasta"]]) - _dias(df[r["desde"]])) / 365.25
    m = anios.notna()
    if r.get("si"):
        m &= _empieza(df[r["si"]["columna"]].fillna(""), r["si"]["prefijos"])
    lo, hi = r.get("min"), r.get("max")
    cumple = pd.Series(True, index=df.index)
    if lo is not None:
        cumple &= anios >= lo
    if hi is not None:
        cumple &= anios <= hi
    return int(m.sum()), int((cumple & m).sum())


def verificar(datos, rels, props, umbral=0.95, minimo=20):
    """Agrega a cada regla su cumplimiento en los datos reales y si pasa el umbral."""
    out = []
    for r in props:
        n, ok = evaluar(datos, rels, r)
        r = dict(r, filas_evaluables=n, filas_que_cumplen=ok,
                 cumplimiento=round(ok / n, 4) if n else None)
        r["verificada"] = bool(n >= minimo and ok / n >= umbral)
        out.append(r)
    return out


def describir(r):
    if r["tipo"] == "orden":
        return f"{r['menor']} {'<' if r.get('estricta') else '<='} {r['mayor']}"
    if r["tipo"] == "dependencia":
        return f"{r['determinante']} -> {r['dependiente']}"
    if r["tipo"] == "condicion":
        e = r["entonces"]
        que = f"no empieza con {e['prohibidos']}" if "prohibidos" in e else f"empieza con {e['valores']}"
        return f"si {r['si']['columna']} empieza con {r['si']['prefijos']} entonces {e['columna']} {que}"
    si = f"si {r['si']['columna']} empieza con {r['si']['prefijos']}: " if r.get("si") else ""
    return f"{si}años de {r['desde']} a {r['hasta']} entre {r.get('min')} y {r.get('max')}"
