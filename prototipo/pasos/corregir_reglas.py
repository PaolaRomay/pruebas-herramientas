"""Paso 6c de f02c · Corrector GENÉRICO: hace cumplir las reglas aprobadas en el paso «reglas», por tipo de regla.

A diferencia de corregir.py (f02b), no tiene nada escrito para una base: solo conoce los 4 tipos del formato común
(reglas_negocio.py) y las relaciones del alcance de la síntesis.

  categorías _RARE_   se sortean entre los valores reales de la columna (los que vio el sintetizador);
  dependencia         dentro de una tabla: el dependiente pasa a ser el que corresponde al determinante en los datos
                      reales (el subconjunto que vio el sintetizador). Si varios determinantes fijan el mismo
                      dependiente, el primero (el de menos valores) lo fija y los otros se sortean entre los reales de
                      ese dependiente. Las cadenas (localidad → provincia → comunidad) se recorren en orden;
  orden, misma tabla  se intercambian los dos valores;
  orden, entre tablas la columna de la tabla hija (descendiente por las relaciones) se lleva al valor del ancestro
                      (al día, si la hija es una fecha sin hora) y las fechas de la hija que dependen de ella por otra
                      regla de orden se corren lo mismo (conserva duraciones);
  condicion, rango    la fila de la tabla más profunda se borra si es una hoja (nadie la referencia); si no, queda
                      contada como no corregida.
Se repite hasta 3 veces o hasta que no queden violaciones. Al final aplica el posproceso de identidad (las funciones
del país de f01), que en f02c va DESPUÉS de corregir para que las dependencias se arreglen con valores reales.

Parámetros: activo (true; con false solo aplica el posproceso), posprocesar (true), reglas_de (f01-recomendado),
pasadas (3).
Salida: corregir_reglas.json (violaciones por regla antes y después, filas cambiadas y borradas por tipo).
"""
import time
from collections import deque

import numpy as np
import pandas as pd

from . import comun
from . import reglas_negocio as R
from .corregir import es_texto, leer, reescribir
from .sintetizar import posprocesar
from .validar import definiciones


def _partes(c):
    t, col = c.rsplit(".", 1)
    return t.split(".")[-1], col


class Corrector:
    def __init__(self, ctx, tablas, d, real):
        self.tablas, self.d, self.real = tablas, d, real
        self.padres = {t: [(c, p, tablas[p][1]) for c, p, *_ in tablas[t][2] if p in tablas] for t in tablas}
        self.hojas = {t for t in tablas if not any(p == t for x in self.padres.values() for _, p, _ in x)}
        self.rng = np.random.default_rng(1)
        self.n = {}
        self.cambiadas = set()

    # --- relaciones
    def camino_arriba(self, hija, ancestro):
        """Saltos hija → ... → ancestro siguiendo las claves foráneas, o None."""
        cola, vistos = deque([(hija, [])]), {hija}
        while cola:
            t, cam = cola.popleft()
            if t == ancestro:
                return cam
            for c, p, pk in self.padres[t]:
                if p not in vistos:
                    vistos.add(p)
                    cola.append((p, cam + [(t, c, p, pk)]))
        return None

    def del_ancestro(self, hija, cam, col):
        """Para cada fila de la hija, el valor de `col` del ancestro al final del camino."""
        clave = self.d[hija][cam[0][1]]
        for i, (t, c, p, pk) in enumerate(cam):
            padre = self.d[p].drop_duplicates(pk).set_index(pk)
            if i == len(cam) - 1:
                return clave.map(padre[col])
            clave = clave.map(padre[cam[i + 1][1]])
        return clave

    def profundidad(self, t):
        return max((1 + self.profundidad(p) for _, p, _ in self.padres[t]), default=0)

    def cuenta(self, k, v):
        if v:
            self.n[k] = self.n.get(k, 0) + int(v)

    # --- dependencias
    def dependencias(self, reglas):
        deps = []
        for r in reglas:
            (ta, a), (tb, b) = _partes(r["determinante"]), _partes(r["dependiente"])
            if ta == tb and ta in self.d and a in self.d[ta] and b in self.d[ta]:
                deps.append((ta, a, b))
        # orden topológico: primero las reglas cuyo determinante no es dependiente de otra
        hechas, orden = set(), []
        while len(orden) < len(deps):
            listas = [x for x in deps if x not in orden and not any(y[2] == x[1] and y not in orden for y in deps)]
            if not listas:
                listas = [x for x in deps if x not in orden]
            orden += listas
        fijado = set()
        for t, a, b in orden:
            df, rl = self.d[t], self.real[t]
            pares = rl[[a, b]].dropna().astype(str)
            if pares.empty:
                continue
            fa, fb = df[a].astype(str), df[b].astype(str)
            if (t, b) not in fijado:     # el determinante fija el dependiente
                mapa = pares.groupby(a)[b].agg(lambda s: s.value_counts().index[0])
                nuevo = fa.map(mapa)
                m = nuevo.notna() & df[a].notna() & (nuevo != fb)
                df.loc[m, b] = nuevo[m].astype(df[b].dtype) if not es_texto(df[b]) else nuevo[m]
                self.cuenta(f"dependencia {t}.{a} -> {b}: dependiente fijado", m.sum())
                fijado.add((t, b))
                fb = df[b].astype(str)
            validos = set(map(tuple, pares.drop_duplicates().to_numpy()))
            malos = [i for i, x, y in zip(df.index, fa, fb) if (x, y) not in validos and pd.notna(df.at[i, a])]
            por_dep = pares.groupby(b)[a].apply(list)
            hechos = 0
            for i in malos:          # el determinante se sortea entre los reales de ese dependiente
                opciones = por_dep.get(str(df.at[i, b]))
                if opciones:
                    df.at[i, a] = type(df.at[i, a])(self.rng.choice(opciones)) if not es_texto(df[a]) else self.rng.choice(opciones)
                    hechos += 1
            self.cuenta(f"dependencia {t}.{a} -> {b}: determinante sorteado", hechos)
            if hechos or (t, b) in fijado:
                self.cambiadas.add(t)

    # --- orden
    def orden(self, reglas):
        misma, entre = [], []
        for r in reglas:
            (ta, a), (tb, b) = _partes(r["menor"]), _partes(r["mayor"])
            if ta not in self.d or tb not in self.d:
                continue
            (misma if ta == tb else entre).append((ta, a, tb, b))
        for t, a, _, b in misma:
            df = self.d[t]
            m = df[a].notna() & df[b].notna() & (R._dias(df[b]) < R._dias(df[a]))
            df.loc[m, [a, b]] = df.loc[m, [b, a]].to_numpy()
            self.cuenta(f"orden {t}.{a} <= {b}: intercambiadas", m.sum())
            if m.any():
                self.cambiadas.add(t)
        arrastre = {}   # columnas de la misma tabla que deben quedar >= otra: se corren juntas
        for t, a, _, b in misma:
            arrastre.setdefault((t, a), []).append(b)
        filas = []
        for ta, a, tb, b in entre:
            if self.camino_arriba(tb, ta) is not None:     # la hija es la del «mayor»
                filas.append((self.profundidad(tb), tb, b, ta, a, ">="))
            elif self.camino_arriba(ta, tb) is not None:   # la hija es la del «menor»
                filas.append((self.profundidad(ta), ta, a, tb, b, "<="))
            else:
                self.cuenta(f"orden {ta}.{a} <= {tb}.{b}: sin relación hija-ancestro (no corregida)", 1)
        for _, hija, col, anc, acol, sentido in sorted(filas):
            df = self.d[hija]
            ref = self.del_ancestro(hija, self.camino_arriba(hija, anc), acol)
            if not pd.api.types.is_datetime64_any_dtype(df[col]) or not pd.api.types.is_datetime64_any_dtype(ref):
                continue
            sin_hora = (df[col].dropna().dt.normalize() == df[col].dropna()).all()
            ref = ref.dt.normalize() if sin_hora else ref
            v, rv = R._dias(df[col]), R._dias(ref)
            m = df[col].notna() & ref.notna() & ((v < rv) if sentido == ">=" else (v > rv))
            delta = (ref - df[col]).where(m)
            df.loc[m, col] = ref[m]
            for otra in arrastre.get((hija, col), []):
                mm = m & df[otra].notna()
                df.loc[mm, otra] = df.loc[mm, otra] + delta[mm]
            self.cuenta(f"orden {anc}.{acol} {'<=' if sentido == '>=' else '>='} {hija}.{col}: llevada al ancestro", m.sum())
            if m.any():
                self.cambiadas.add(hija)

    # --- condiciones y rangos: se borran filas hoja
    def borrar(self, reglas, rels):
        datos_q = {f"{self.tablas[t][0]}.{t}": x for t, x in self.d.items()}
        for r in reglas:
            cols = R._columnas(r)
            ts = [_partes(c)[0] for c in cols]
            if any(t not in self.d for t in ts):
                continue
            hondo = max(ts, key=self.profundidad)
            if not all(t == hondo or self.camino_arriba(hondo, t) is not None for t in ts):
                self.cuenta(f"{r['tipo']} {R.describir(r)}: tablas sin relación (no corregida)", 1)
                continue
            df = self.d[hondo]
            valores = {}
            for c in cols:
                t, col = _partes(c)
                valores[c] = df[col] if t == hondo else self.del_ancestro(hondo, self.camino_arriba(hondo, t), col)
            if r["tipo"] == "condicion":
                si = R._empieza(valores[r["si"]["columna"]].fillna(""), r["si"]["prefijos"])
                e = r["entonces"]
                col = valores[e["columna"]].fillna("")
                ok = ~R._empieza(col, e["prohibidos"]) if "prohibidos" in e else R._empieza(col, e["valores"])
                malas = si & ~ok
            else:
                anios = (R._dias(valores[r["hasta"]]) - R._dias(valores[r["desde"]])) / 365.25
                m = anios.notna()
                if r.get("si"):
                    m &= R._empieza(valores[r["si"]["columna"]].fillna(""), r["si"]["prefijos"])
                fuera = pd.Series(False, index=df.index)
                if r.get("min") is not None:
                    fuera |= anios < r["min"]
                if r.get("max") is not None:
                    fuera |= anios > r["max"]
                malas = m & fuera
            if not malas.any():
                continue
            if hondo in self.hojas:
                self.d[hondo] = df[~malas.to_numpy()].reset_index(drop=True)
                self.cuenta(f"{r['tipo']} {R.describir(r)}: filas borradas de {hondo}", malas.sum())
                self.cambiadas.add(hondo)
            else:
                self.cuenta(f"{r['tipo']} {R.describir(r)}: {hondo} no es hoja (no corregida)", malas.sum())


def raras_reales(d, real, n):
    """_RARE_ (categoría poco frecuente que MOSTLY AI no reproduce) → un valor sorteado de la misma columna en los
    datos reales que vio el sintetizador, con su frecuencia. f02b sorteaba entre los sintéticos, que pueden ser todos
    _RARE_ (f02c, primera corrida)."""
    rng = np.random.default_rng(1)
    for t, df in d.items():
        for c in df.columns:
            if es_texto(df[c]):
                m = df[c] == "_RARE_"
                if m.any() and t in real and c in real[t]:
                    resto = real[t][c].dropna()
                    if len(resto):
                        df.loc[m, c] = rng.choice(resto.astype(str).to_numpy(dtype=object), m.sum())
                        n[f"{t}.{c}: categoría _RARE_ sorteada entre los reales"] = int(m.sum())


def violaciones(tablas, d, rels, reglas):
    datos_q = {f"{tablas[t][0]}.{t}": x for t, x in d.items()}
    out = {}
    for r in reglas:
        n, ok = R.evaluar(datos_q, rels, r)
        out[R.describir(r)] = n - ok
    return out


def ejecutar(ctx, params):
    t0 = time.time()
    tablas = definiciones(ctx)["tablas"]
    if not params.get("activo", True):   # paso fijo del sistema, desactivable por pedido: solo el posproceso
        pos = posprocesar(ctx, tablas, params.get("reglas_de", "f01-recomendado")) if params.get("posprocesar", True) else {}
        comun.escribir_json(ctx.ruta("corregir_reglas.json"), {"activo": False, "posproceso_columnas_por_tabla": pos})
        return {"activo": False}
    reglas = [r for r in comun.leer_json(ctx.ruta("reglas_negocio.json")) if r.get("aprobada") and r.get("en_alcance")]
    rels = [(f"{tablas[t][0]}.{t}", c, f"{tablas[p][0]}.{p}", tablas[p][1])
            for t in tablas for c, p, *_ in tablas[t][2] if p in tablas]
    d, formatos = leer(ctx, tablas)
    filas_antes = {t: len(x) for t, x in d.items()}
    real, _, _ = R.leer_base(ctx.db_sub, esquemas=sorted({e for e, *_r in tablas.values()}),
                             solo={f"{e}.{t}" for t, (e, *_r) in tablas.items()})
    real = {k.split(".")[-1]: v for k, v in real.items()}
    antes = violaciones(tablas, d, rels, reglas)
    c = Corrector(ctx, tablas, d, real)
    raras_reales(d, real, c.n)
    c.cambiadas |= {k.split(".")[0] for k in c.n if "_RARE_" in k}
    por_tipo = {k: [r for r in reglas if r["tipo"] == k] for k in ("orden", "dependencia", "condicion", "rango_anios")}
    pasadas = 0
    for pasadas in range(1, int(params.get("pasadas", 3)) + 1):
        c.dependencias(por_tipo["dependencia"])
        c.orden(por_tipo["orden"])
        c.borrar(por_tipo["condicion"] + por_tipo["rango_anios"], rels)
        if sum(violaciones(tablas, c.d, rels, reglas).values()) == 0:
            break
    despues = violaciones(tablas, c.d, rels, reglas)
    cambiadas = sorted(c.cambiadas & set(tablas))
    reescribir(ctx, tablas, c.d, cambiadas, formatos)
    pos = posprocesar(ctx, tablas, params.get("reglas_de", "f01-recomendado")) if params.get("posprocesar", True) else {}
    res = {"reglas_aplicadas": len(reglas), "pasadas": pasadas,
           "violaciones_antes": antes, "violaciones_despues": despues,
           "total_antes": sum(antes.values()), "total_despues": sum(despues.values()),
           "correcciones": c.n, "tablas_reescritas": cambiadas,
           "filas_antes": filas_antes, "filas_despues": {t: len(x) for t, x in c.d.items()},
           "posproceso_columnas_por_tabla": pos, "segundos": round(time.time() - t0, 1)}
    comun.escribir_json(ctx.ruta("corregir_reglas.json"), res)
    return {k: res[k] for k in ("reglas_aplicadas", "pasadas", "total_antes", "total_despues", "segundos")}
