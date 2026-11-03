#!/usr/bin/env python3
"""Prueba B2: Presidio como anonimizador, con cifrado reversible.

Sobre una copia de `e3_entrenamiento` (Pagila sin los 200 clientes de control, con TODAS sus restricciones),
se aplican los operadores de Presidio (vía presidio-structured) a las columnas de identidad de `customer` y
`address`, y se mide lo que pide el plan para «Anonimizar»:
  - si las FK siguen resolviendo (la carga con restricciones no rechaza nada);
  - si se conserva la relación entre columnas;
  - si es reversible (ciclo completo: cifrar, guardar, leer, descifrar y comparar con el original);
  - el tiempo.
Además mide lo que decide si sirve para mantener JOINs por valor: que el mismo valor dé siempre la misma salida,
dentro de una corrida y entre corridas.

Variantes (el mismo conjunto de columnas en todas):
  reemplazo       operador `replace` (etiqueta <PERSON>, <EMAIL_ADDRESS>...)
  hash_aleatoria  `hash` sha256, sal aleatoria por valor (el comportamiento por defecto)
  hash_fija       `hash` sha256 con una sal fija
  aes             `encrypt` de Presidio: AES-CBC con IV aleatorio
  aes_det         cifrado AES propio, con IV derivado del valor (HMAC), en el mismo formato de Presidio,
                  así que `decrypt` de Presidio lo descifra

La clave se genera al azar y se guarda en salidas_grandes/ (no se sube al repo).

Uso (desde la raíz del repo, con el entorno activado, la base levantada y e3_entrenamiento preparada):
    python pruebas/E3-chequeos-propios/evaluar_bd.py preparar
    python pruebas/B2-presidio-cifrado/b2_cifrado.py
    python pruebas/B2-presidio-cifrado/b2_cifrado.py --sin-e3        # solo las métricas propias
"""
import argparse
import base64
import datetime
import hashlib
import hmac
import os
import platform
import subprocess
import sys
import time
from importlib.metadata import version
from pathlib import Path

import pandas as pd
import sqlalchemy as sa
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from presidio_anonymizer import DeanonymizeEngine
from presidio_anonymizer.entities import OperatorConfig, OperatorResult
from presidio_structured import StructuredEngine
from presidio_structured.config import StructuredAnalysis

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
ADMIN = "postgresql+psycopg2://postgres:postgres@127.0.0.1:55432/postgres"
def url(base): return f"postgresql+psycopg2://postgres:postgres@127.0.0.1:55432/{base}"

BASE_ORIGEN = "e3_entrenamiento"
TABLAS = {  # tabla: (clave, {columna: entidad de Presidio})
    "customer": ("customer_id", {"first_name": "PERSON", "last_name": "PERSON", "email": "EMAIL_ADDRESS"}),
    "address": ("address_id", {"address": "LOCATION", "phone": "PHONE_NUMBER"}),
}


# ---------------------------------------------------------------- cifrado determinista propio
def aes_det(clave, texto):
    """AES-CBC con IV = HMAC(clave, valor)[:16]; mismo formato que el `encrypt` de Presidio (iv + texto, base64)."""
    k_iv = hashlib.sha256(b"iv|" + clave).digest()
    iv = hmac.new(k_iv, texto.encode(), hashlib.sha256).digest()[:16]
    pad = padding.PKCS7(128).padder()
    datos = pad.update(texto.encode()) + pad.finalize()
    enc = Cipher(algorithms.AES(clave), modes.CBC(iv)).encryptor()
    return base64.urlsafe_b64encode(iv + enc.update(datos) + enc.finalize()).decode()


def operadores(variante, clave):
    if variante == "reemplazo":
        return {"DEFAULT": OperatorConfig("replace")}
    if variante == "hash_aleatoria":
        return {"DEFAULT": OperatorConfig("hash", {"hash_type": "sha256"})}
    if variante == "hash_fija":
        return {"DEFAULT": OperatorConfig("hash", {"hash_type": "sha256", "salt": hashlib.sha256(b"sal|" + clave).hexdigest()[:32]})}
    if variante == "aes":
        return {"DEFAULT": OperatorConfig("encrypt", {"key": clave})}
    if variante == "aes_det":
        return {"DEFAULT": OperatorConfig("custom", {"lambda": lambda x: aes_det(clave, x)})}
    raise ValueError(variante)


REVERSIBLES = ("aes", "aes_det")


def anonimizar(df, columnas, variante, clave):
    analisis = StructuredAnalysis(entity_mapping=columnas)
    return StructuredEngine().anonymize(df.copy(), analisis, operators=operadores(variante, clave))


def descifrar(valores, clave):
    motor = DeanonymizeEngine()
    out = []
    for v in valores:
        r = motor.deanonymize(text=v, entities=[OperatorResult(start=0, end=len(v), entity_type="PERSON", text=v, operator="encrypt")],
                              operators={"DEFAULT": OperatorConfig("decrypt", {"key": clave})})
        out.append(r.text)
    return out


# ---------------------------------------------------------------- base de datos
def crear_copia(nombre):
    eng = sa.create_engine(ADMIN, isolation_level="AUTOCOMMIT")
    with eng.connect() as c:
        c.execute(sa.text(f'drop database if exists "{nombre}" with (force)'))
        c.execute(sa.text(f'create database "{nombre}" template "{BASE_ORIGEN}"'))
    eng.dispose()


def leer(eng, tabla):
    clave, cols = TABLAS[tabla]
    return pd.read_sql(f'select "{clave}", ' + ", ".join(f'"{c}"' for c in cols) + f' from public."{tabla}" order by "{clave}"', eng)


def escribir(eng, tabla, df):
    clave, cols = TABLAS[tabla]
    sets = ", ".join(f'"{c}" = :{c}' for c in cols)
    errores, t0 = 0, time.time()
    with eng.begin() as c:
        for fila in df.to_dict("records"):
            try:
                with c.begin_nested():
                    c.execute(sa.text(f'update public."{tabla}" set {sets} where "{clave}" = :{clave}'), fila)
            except Exception:
                errores += 1
    return errores, time.time() - t0


def huella(eng, tabla):
    clave, cols = TABLAS[tabla]
    lista = ", ".join('"' + c + '"' for c in cols)
    q = ("select md5(string_agg(concat_ws('|', \"" + clave + "\", " + lista + "), '#' order by \"" + clave + "\")) "
         "from public.\"" + tabla + "\"")
    with eng.connect() as c:
        return c.execute(sa.text(q)).scalar()


# ---------------------------------------------------------------- métricas
def relacion_nombre_email(df):
    ok = [str(e).lower().startswith(f"{str(n).lower()}.{str(ap).lower()}")
          for n, ap, e in zip(df.first_name, df.last_name, df.email)]
    return sum(ok) / len(ok)


def metricas_columna(orig, anon_a, anon_b, col):
    o, a, b = orig[col].astype(str), anon_a[col].astype(str), anon_b[col].astype(str)
    g = pd.DataFrame({"o": o, "a": a}).groupby("o").a.agg(["nunique", "size"])
    grupos = g[g["size"] > 1]
    return dict(columna=col, distintos_antes=o.nunique(), distintos_despues=a.nunique(),
                grupos_con_repetidos=len(grupos),
                grupos_misma_salida=f"{int((grupos['nunique'] == 1).sum())}/{len(grupos)}",
                filas_igual_entre_corridas=round(float((a == b).mean()), 3),
                largo_medio_antes=round(float(o.str.len().mean()), 1), largo_medio_despues=round(float(a.str.len().mean()), 1),
                largo_max_despues=int(a.str.len().max()))


def join_entre_corridas(a, b, col, clave):
    m = a[[clave, col]].merge(b[[clave, col]], on=col, suffixes=("_a", "_b"))
    ok = int((m[f"{clave}_a"] == m[f"{clave}_b"]).sum())
    return dict(emparejados_bien=f"{ok}/{len(a)}", filas_del_join=len(m),
                falsos_por_fila=round((len(m) - ok) / len(a), 2))


def md(df):
    """DataFrame -> tabla Markdown (sin depender de tabulate)."""
    cols = [str(c) for c in df.columns]
    filas = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    filas += ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join(filas)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--variantes", default="reemplazo,hash_aleatoria,hash_fija,aes,aes_det")
    ap.add_argument("--sin-e3", action="store_true", help="no correr el evaluador común E3")
    ap.add_argument("--salida", default=str(AQUI / "resultados"))
    a = ap.parse_args()
    sal = Path(a.salida); sal.mkdir(parents=True, exist_ok=True)
    grande = AQUI / "salidas_grandes"; grande.mkdir(exist_ok=True)
    arch_clave = grande / "b2_clave.hex"
    if arch_clave.exists():
        clave = bytes.fromhex(arch_clave.read_text().strip())
    else:
        clave = os.urandom(32); arch_clave.write_text(clave.hex()); os.chmod(arch_clave, 0o600)

    metr, joins, relac, tiempos, filas_rev, e3_res = [], [], [], [], [], {}
    for variante in a.variantes.split(","):
        base = f"b2_{variante}"
        print(f"\n== {variante} ==", flush=True)
        crear_copia(base)
        eng = sa.create_engine(url(base))
        orig = {t: leer(eng, t) for t in TABLAS}
        huellas_ant = {t: huella(eng, t) for t in TABLAS}
        anon_a, anon_b, t_anon, errores, t_upd = {}, {}, 0.0, 0, 0.0
        for t, (clave_t, cols) in TABLAS.items():
            t0 = time.time(); anon_a[t] = anonimizar(orig[t], cols, variante, clave); t_anon += time.time() - t0
            anon_b[t] = anonimizar(orig[t], cols, variante, clave)          # segunda corrida independiente
            e, tu = escribir(eng, t, anon_a[t]); errores += e; t_upd += tu
        n_valores = sum(len(orig[t]) * len(TABLAS[t][1]) for t in TABLAS)
        for t, (clave_t, cols) in TABLAS.items():
            for c in cols:
                metr.append(dict(variante=variante, tabla=t, **metricas_columna(orig[t], anon_a[t], anon_b[t], c)))
        joins.append(dict(variante=variante, columna="customer.email", **join_entre_corridas(anon_a["customer"], anon_b["customer"], "email", "customer_id")))
        relac.append(dict(variante=variante, antes=round(relacion_nombre_email(orig["customer"]), 3),
                          despues=round(relacion_nombre_email(anon_a["customer"]), 3)))
        # integridad: las FK no se tocan; se cuenta lo que la base con restricciones rechazó y las huérfanas
        with eng.connect() as c:
            huerf = c.execute(sa.text("select count(*) from public.customer c left join public.address a using(address_id) "
                                      "where a.address_id is null")).scalar()
        # reversibilidad: se lee lo guardado en la base y se descifra
        rev = ""
        t_dec = 0.0
        if variante in REVERSIBLES:
            leido = {t: leer(eng, t) for t in TABLAS}
            ok = tot = 0
            t0 = time.time()
            for t, (clave_t, cols) in TABLAS.items():
                for c in cols:
                    d = descifrar(list(leido[t][c].astype(str)), clave)
                    ok += sum(x == y for x, y in zip(d, orig[t][c].astype(str))); tot += len(d)
            t_dec = time.time() - t0
            rev = f"{ok}/{tot}"
        tiempos.append(dict(variante=variante, valores=n_valores, anonimizar_s=round(t_anon, 2), ms_por_valor=round(1000 * t_anon / n_valores, 2),
                            update_s=round(t_upd, 2), descifrar_s=round(t_dec, 2) if rev else "", reversibles_ok=rev,
                            filas_rechazadas_por_restricciones=errores, direcciones_huerfanas=huerf))
        # E3 sobre la base anonimizada (antes de restaurar)
        if not a.sin_e3:
            s_e3 = sal / f"e3_{variante}"
            r = subprocess.run([sys.executable, str(RAIZ / "pruebas/E3-chequeos-propios/evaluar_bd.py"), "evaluar", "--candidata", base,
                                "--tipo", "anonimizada", "--bloques", "integridad,privacidad", "--salida", str(s_e3)],
                               capture_output=True, text=True)
            e3_res[variante] = (r.returncode, r.stdout[-400:] if r.returncode else "ok")
            print("  E3:", "ok" if r.returncode == 0 else r.stderr[-300:], flush=True)
        # restaurar y comparar con la original
        if variante in REVERSIBLES:
            for t, (clave_t, cols) in TABLAS.items():
                rest = leer(eng, t).copy()
                for c in cols:
                    rest[c] = descifrar(list(rest[c].astype(str)), clave)
                escribir(eng, t, rest)
            igual = all(huella(eng, t) == huellas_ant[t] for t in TABLAS)
            filas_rev.append(dict(variante=variante, base_restaurada_identica_a_la_original=igual))
            print("  restauración idéntica:", igual, flush=True)
        eng.dispose()

    pd.DataFrame(metr).to_csv(sal / "b2_metricas_por_columna.csv", index=False)
    pd.DataFrame(joins).to_csv(sal / "b2_join_entre_corridas.csv", index=False)
    pd.DataFrame(tiempos).to_csv(sal / "b2_tiempos_e_integridad.csv", index=False)
    pd.DataFrame(relac).to_csv(sal / "b2_relacion_nombre_email.csv", index=False)
    pd.DataFrame(filas_rev).to_csv(sal / "b2_restauracion.csv", index=False)

    L = ["# B2: Presidio con cifrado reversible\n", f"Corrida: {datetime.datetime.now():%Y-%m-%d %H:%M}\n", "## Entorno\n",
         f"- Equipo: {platform.machine()}, macOS {platform.mac_ver()[0]}, Python {platform.python_version()}",
         f"- presidio-anonymizer {version('presidio-anonymizer')}, presidio-structured {version('presidio-structured')}, pandas {version('pandas')}, "
         f"cryptography {version('cryptography')}",
         f"- Datos: copia de `{BASE_ORIGEN}` (799 clientes, 912 direcciones) con todas las restricciones; "
         "columnas protegidas: customer.first_name, last_name, email; address.address, phone\n",
         "## Tiempo, integridad y reversibilidad\n"]
    L.append(md(pd.DataFrame(tiempos)))
    L.append("\n## Misma salida para el mismo valor (por columna)\n")
    L.append(md(pd.DataFrame(metr).drop(columns=["tabla"])))
    L.append("\n## JOIN por email entre dos corridas independientes (equivale a anonimizar la misma persona en dos tablas)\n")
    L.append(md(pd.DataFrame(joins)))
    L.append("\n## Relación nombre ↔ email (fracción de filas en que el email empieza con nombre.apellido)\n")
    L.append(md(pd.DataFrame(relac)))
    L.append("\n## Restauración (descifrar todo y comparar la base con la original)\n")
    L.append(md(pd.DataFrame(filas_rev)))
    if e3_res:
        L.append("\n## E3 (integridad y privacidad)\n")
        L += [f"- {k}: {'ok' if v[0] == 0 else 'falló: ' + v[1]} (detalle en `e3_{k}/`)" for k, v in e3_res.items()]
    (sal / "b2_resumen.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    sys.exit(main())
