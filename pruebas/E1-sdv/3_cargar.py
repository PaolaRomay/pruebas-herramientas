"""E1: arma el esquema de las 4 tablas (country, city, address, customer) en una base
nueva `e1_sdv` (DDL real de Pagila, sin la FK de customer.store_id hacia `store`, fuera de
alcance de esta prueba) y carga ahí las filas sintéticas generadas por 2_entrenar_y_muestrear.py.

Requiere, antes de correr este script:
  docker exec pagila-db psql -U postgres -c "drop database if exists e1_sdv;"
  docker exec pagila-db psql -U postgres -c "create database e1_sdv;"
  docker exec pagila-db pg_dump -U postgres -d e3_entrenamiento --schema-only \
      -t public.country -t public.city -t public.address -t public.customer > /tmp/e1_schema.sql
  # a mano: sacar el bloque de la FK customer_store_id_fkey y los "DEFAULT nextval(...)"
  # (pg_dump con -t no trae las secuencias de esas 4 tablas), y crear la función
  # public.last_updated() que usan los triggers de Pagila (vive fuera de estas 4 tablas).
  docker exec pagila-db psql -U postgres -d e1_sdv -f /tmp/e1_schema_fix.sql
"""
import random
import uuid as uuidlib

import pandas as pd
import sqlalchemy as sa

BASE = "pruebas/E1-sdv/entrada"

if __name__ == "__main__":
    eng = sa.create_engine("postgresql+psycopg2://postgres:postgres@127.0.0.1:55432/e1_sdv")

    co = pd.read_parquet(f"{BASE}/sint_country.parquet")
    ci = pd.read_parquet(f"{BASE}/sint_city.parquet")
    a = pd.read_parquet(f"{BASE}/sint_address.parquet")
    c = pd.read_parquet(f"{BASE}/sint_customer.parquet")

    # columnas técnicas que no se le pidió a SDV que modele (no son parte de la persona)
    random.seed(42)
    c["store_id"] = [random.choice([1, 2]) for _ in range(len(c))]
    c["uuid"] = [str(uuidlib.uuid4()) for _ in range(len(c))]
    for df in (co, ci, a, c):
        df["last_update"] = pd.Timestamp.now()

    with eng.begin() as conn:
        co.to_sql("country", conn, if_exists="append", index=False)
        ci.to_sql("city", conn, if_exists="append", index=False)
        a.to_sql("address", conn, if_exists="append", index=False)
        c.to_sql("customer", conn, if_exists="append", index=False)
    print("cargado:", len(co), len(ci), len(a), len(c))
