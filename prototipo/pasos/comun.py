"""Utilidades comunes de los pasos del prototipo: contexto de la corrida, carga de los scripts de las pruebas
(sin copiarlos ni modificarlos) y acceso a las dos instancias de PostgreSQL."""
import csv
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import psycopg2

RAIZ = Path(__file__).resolve().parents[2]
PROTO = RAIZ / "prototipo"
PY = str(RAIZ / ".venv" / "bin" / "python")
PUERTO_ORIGEN, PUERTO_ANON = 55432, 55434   # pagila-db (bases de origen y subconjuntos), salud-anon (anonimizadas)

_modulos = {}


def modulo(rel, nombre=None):
    """Importa un script de las pruebas por su ruta relativa a la raíz del repo (una sola vez)."""
    if rel in _modulos:
        return _modulos[rel]
    ruta = RAIZ / rel
    sys.path.insert(0, str(ruta.parent))
    s = importlib.util.spec_from_file_location(nombre or ruta.stem, ruta)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    _modulos[rel] = m
    return m


def conectar(db, puerto=PUERTO_ORIGEN, autocommit=True):
    c = psycopg2.connect(host="127.0.0.1", port=puerto, user="postgres", password="postgres", dbname=db)
    c.autocommit = autocommit
    return c


def motor(db, puerto=PUERTO_ORIGEN):
    import sqlalchemy as sa
    return sa.create_engine(f"postgresql+psycopg2://postgres:postgres@127.0.0.1:{puerto}/{db}")


def psql_anon(db, q, usuario="postgres"):
    r = subprocess.run(["docker", "exec", "-i", "salud-anon", "psql", "-U", usuario, "-X", "-q", "-At", "-v",
                        "ON_ERROR_STOP=1", "-d", db, "-f", "-"], input=q.encode(), capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode()[-2000:])
    return r.stdout.decode().strip()


def escribir_json(ruta, datos):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


def leer_json(ruta):
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def escribir_csv(ruta, filas, campos):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        w.writerows(filas)


def leer_csv(ruta):
    return list(csv.DictReader(open(ruta, encoding="utf-8")))


class Contexto:
    """Una corrida de un flujo sobre una base. Cada paso escribe en `dir` (resultados chicos, van al repo) o en
    `grandes` (fuera del repo) y lee lo que dejaron los pasos anteriores."""

    def __init__(self, flujo, nombre_base, perfil):
        self.flujo, self.base, self.perfil = flujo, nombre_base, perfil
        self.dir = PROTO / "flujos" / flujo / "resultados" / nombre_base
        self.grandes = PROTO / "flujos" / flujo / "salidas_grandes" / nombre_base
        self.dir.mkdir(parents=True, exist_ok=True)
        self.grandes.mkdir(parents=True, exist_ok=True)
        corto = flujo.split("-")[0]
        self.db_sub = f"{corto}_{nombre_base}_sub"     # subconjunto (pagila-db)
        self.db_anon = f"{corto}_{nombre_base}_anon"   # salida anonimizada (salud-anon)

    def ruta(self, *partes):
        return self.dir.joinpath(*partes)


# ------------------------------------------------------------------ base «sistema»: configuración y reglas

SISTEMA = "sistema"
ESQUEMA_SISTEMA = """
create table if not exists configuracion (
    id serial primary key, fecha timestamptz default now(), flujo text, base text, paso text,
    parametros jsonb, cambiados_al_correr jsonb);
create table if not exists reglas_negocio (
    id serial primary key, fecha timestamptz default now(), flujo text, base text, regla jsonb, tipo text,
    descripcion text, origen text, filas_evaluables int, cumplimiento numeric, umbral numeric, verificada bool,
    aprobada bool, aprobada_por text, en_alcance bool, activa bool default true);
"""


def sistema():
    """Conexión a la base «sistema» (pagila-db), que guarda la configuración de cada corrida y las reglas de negocio.
    Se crea si no existe."""
    c = conectar("postgres")
    cur = c.cursor()
    cur.execute("select 1 from pg_database where datname = %s", (SISTEMA,))
    if not cur.fetchone():
        cur.execute(f"create database {SISTEMA}")
    c.close()
    con = conectar(SISTEMA)
    con.cursor().execute(ESQUEMA_SISTEMA)
    return con


def guardar_configuracion(flujo, base, paso, params, cambiados):
    con = sistema()
    try:
        con.cursor().execute("insert into configuracion (flujo, base, paso, parametros, cambiados_al_correr) "
                             "values (%s, %s, %s, %s, %s)",
                             (flujo, base, paso, json.dumps(params, default=str), json.dumps(cambiados, default=str)))
    finally:
        con.close()
