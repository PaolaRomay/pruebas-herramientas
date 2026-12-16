"""E1: entrena HMASynthesizer (SDV) sobre las 4 tablas exportadas por 1_exportar.py y
genera filas sintéticas. No necesita la base de datos abierta (corre contra los parquet);
en esta máquina (8 GB de RAM) conviene cerrar Docker antes de correrlo: tarda ~80 minutos."""
import pandas as pd
import time

BASE = "pruebas/E1-sdv/entrada"
TABLAS = ("country", "city", "address", "customer")

if __name__ == "__main__":
    data = {t: pd.read_parquet(f"{BASE}/{t}.parquet") for t in TABLAS}

    from sdv.metadata import Metadata
    from sdv.multi_table import HMASynthesizer

    meta = Metadata.detect_from_dataframes(data)
    # El detector automático marca address.city_id (una FK numérica) como texto de tipo
    # "ciudad" por el nombre de la columna, y por eso no encuentra sola la relación
    # city -> address: hay que corregirlo a mano.
    meta.update_column(table_name="city", column_name="city_id", sdtype="id")
    meta.update_column(table_name="address", column_name="city_id", sdtype="id")
    meta.add_relationship(parent_table_name="city", child_table_name="address",
                           parent_primary_key="city_id", child_foreign_key="city_id")
    meta.validate()
    meta.validate_data(data)

    t0 = time.time()
    synth = HMASynthesizer(meta, verbose=False)
    synth.fit(data)
    print("fit", round(time.time() - t0, 1), "s", flush=True)

    t0 = time.time()
    sint = synth.sample(scale=1.0)
    print("sample", round(time.time() - t0, 1), "s", flush=True)
    for t in sint:
        print(t, sint[t].shape, flush=True)
        sint[t].to_parquet(f"{BASE}/sint_{t}.parquet", index=False)
    print("LISTO", flush=True)
