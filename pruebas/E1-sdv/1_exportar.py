"""E1: exporta las 4 tablas del registro persona (country, city, address, customer) de
e3_entrenamiento a parquet, para entrenar SDV sin necesitar la base de datos abierta."""
import pandas as pd
import sqlalchemy as sa

COLUMNAS = {
    "country": ["country_id", "country"],
    "city": ["city_id", "city", "country_id"],
    "address": ["address_id", "address", "address2", "district", "city_id", "postal_code", "phone"],
    "customer": ["customer_id", "first_name", "last_name", "email", "address_id",
                 "activebool", "create_date", "active"],
}

if __name__ == "__main__":
    eng = sa.create_engine("postgresql+psycopg2://postgres:postgres@127.0.0.1:55432/e3_entrenamiento")
    with eng.connect() as c:
        for t, cols in COLUMNAS.items():
            df = pd.read_sql(sa.text(f"select {', '.join(cols)} from {t}"), c)
            df.to_parquet(f"pruebas/E1-sdv/entrada/{t}.parquet", index=False)
            print(t, df.shape)
