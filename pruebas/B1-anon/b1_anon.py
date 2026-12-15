#!/usr/bin/env python3
"""B1: enmascaramiento estático con PostgreSQL Anonymizer sobre Pagila.

Variantes:
  nativas        solo funciones de la extensión, sin funciones propias — lo que haría alguien
                 siguiendo la documentación. `address.district` queda sin regla (no hay
                 `anon.fake_district()`): es el hallazgo central de esta variante.
  consistentes   agrega una función propia (`masc.sql`) para `address.district`, armada a partir de
                 los valores reales y distintos que ya tiene la columna.

Corre en el contenedor `pagila-anon` (perfil `anon` del docker-compose.yml), sobre una copia de
`e3_entrenamiento` (Pagila sin los 200 clientes de control de E3, igual que B2). El original en
pagila-db no se toca. Al final copia el resultado de vuelta a pagila-db para poder evaluarlo con el
evaluador común (E3).

Columnas enmascaradas: las "si" de `data/columnas_sensibles_borrador.csv` que tienen una función
disponible. Las fechas (quedaron "no" en la lista) no se tocan acá: su riesgo se mide en E.

Uso:  .venv/bin/python pruebas/B1-anon/b1_anon.py --variante nativas
      .venv/bin/python pruebas/B1-anon/b1_anon.py --variante consistentes
Salida: resultados/b1_<variante>.json
"""
import argparse
import csv
import datetime
import json
import subprocess
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
SAL = "sal-b1-pagila-2026-12-15"

# Regla de enmascaramiento por columna "si" de la lista congelada. None = no hay función disponible.
REGLAS = {
    ("customer", "first_name"): "FUNCTION anon.fake_first_name()",
    ("customer", "last_name"): "FUNCTION anon.fake_last_name()",
    ("customer", "email"): "FUNCTION anon.fake_email()",
    ("customer", "uuid"): "FUNCTION public.uuid_nuevo()",
    ("address", "address"): "FUNCTION anon.fake_address()",
    ("address", "address2"): "VALUE NULL",
    ("address", "district"): None,   # nativas: no hay anon.fake_district(); consistentes: la sobrescribe main()
    ("address", "postal_code"): "FUNCTION anon.fake_postcode()",
    ("address", "phone"): "FUNCTION anon.random_phone()",
    ("city", "city"): "FUNCTION anon.fake_city()",
    ("staff", "first_name"): "FUNCTION anon.fake_first_name()",
    ("staff", "last_name"): "FUNCTION anon.fake_last_name()",
    ("staff", "email"): "FUNCTION anon.fake_email()",
    ("staff", "username"): "FUNCTION anon.hash(username)",
    ("staff", "password"): "VALUE ''***''",
    ("staff", "picture"): "VALUE NULL",
    ("actor", "first_name"): "FUNCTION anon.fake_first_name()",
    ("actor", "last_name"): "FUNCTION anon.fake_last_name()",
    ("payment", "amount"): "FUNCTION anon.noise(amount, 0.2)",
}


def psql(cont, db, q, usuario="postgres"):
    r = subprocess.run(["docker", "exec", "-i", cont, "psql", "-U", usuario, "-X", "-q", "-At", "-v",
                        "ON_ERROR_STOP=1", "-d", db, "-f", "-"], input=q.encode(), capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode()[-2000:])
    return r.stdout.decode().strip()


def uno(cont, db, q):
    out = psql(cont, db, q)
    return out.splitlines()[-1] if out else ""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--variante", choices=["nativas", "consistentes"], default="nativas")
    a = ap.parse_args()
    reglas = dict(REGLAS)
    if a.variante == "consistentes":
        reglas[("address", "district")] = "FUNCTION masc.fake_district(district)"
    DB = f"b1_{a.variante}"
    res = {"prueba": "B1", "variante": a.variante, "origen": "e3_entrenamiento", "destino": DB,
           "fecha": datetime.datetime.now().isoformat(timespec="seconds")}

    # 1. Copia de e3_entrenamiento (en pagila-db) al contenedor anon.
    t0 = time.time()
    psql("pagila-anon", "postgres", f"drop database if exists {DB} with (force); create database {DB};")
    dump = subprocess.run(["docker", "exec", "pagila-db", "pg_dump", "-U", "postgres", "-Fc", "--no-owner",
                           "--no-privileges", "e3_entrenamiento"], capture_output=True, check=True).stdout
    r = subprocess.run(["docker", "exec", "-i", "pagila-anon", "pg_restore", "-U", "postgres", "--no-owner",
                        "-d", DB], input=dump, capture_output=True)
    if r.returncode != 0 and b"already exists" not in r.stderr:
        raise RuntimeError(r.stderr.decode()[-2000:])
    res["segundos_copia"] = round(time.time() - t0, 1)

    # 2. Preparación: extensión, sal, datos falsos.
    psql("pagila-anon", DB, f"""
        create extension if not exists anon cascade;
        alter database {DB} set anon.salt = '{SAL}';
        select anon.init();
        create or replace function public.uuid_nuevo() returns uuid language sql as
          'select gen_random_uuid()';
        security label for anon on schema public is 'TRUSTED';
        do $$ begin
          if not exists (select 1 from pg_roles where rolname = 'enmascarador') then
            create role enmascarador login;
          end if;
        end $$;
        grant all privileges on all tables in schema public to enmascarador;
        grant all privileges on all sequences in schema public to enmascarador;
        grant usage on schema anon to enmascarador;
        grant select on all tables in schema anon to enmascarador;
        grant execute on all functions in schema anon to enmascarador;
        grant execute on function public.uuid_nuevo() to enmascarador;""")

    if a.variante == "consistentes":
        # masc.distritos se arma con los valores reales de district *antes* de enmascarar nada.
        psql("pagila-anon", DB, (AQUI / "masc.sql").read_text())
        psql("pagila-anon", DB, """
            security label for anon on schema masc is 'TRUSTED';
            grant usage on schema masc to enmascarador;
            grant select on masc.distritos to enmascarador;
            grant execute on function masc.fake_district(text, text) to enmascarador;""")

    # 3. Línea de base: FK y tabla de verificación (valores originales) antes de enmascarar.
    fks_antes = uno("pagila-anon", DB, "select count(*) from pg_constraint where contype = 'f';")
    psql("pagila-anon", DB, """
        create schema verif;
        create table verif.customer as select customer_id, first_name, last_name, email, uuid from customer;
        create table verif.staff as select staff_id, first_name, last_name, username, password from staff;
        create table verif.payment as select payment_id, amount from payment;
        create table verif.address as select address_id, district from address;""")

    # 4. Reglas desde la lista congelada (solo lo marcado "si" con función nativa disponible).
    tipos = {}
    for l in psql("pagila-anon", DB, "select table_name, column_name from information_schema.columns "
                                     "where table_schema = 'public'").splitlines():
        t, c = l.split("|")
        tipos[(t, c)] = True
    etiquetas, aplicadas, sin_funcion = [], [], []
    with open(RAIZ / "data" / "columnas_sensibles_borrador.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["sensible"] != "si":
                continue
            k = (row["tabla"], row["columna"])
            if k not in tipos:
                continue
            regla = reglas.get(k)
            if regla is None:
                sin_funcion.append(f"{k[0]}.{k[1]}")
                continue
            etiquetas.append(f"SECURITY LABEL FOR anon ON COLUMN {k[0]}.{k[1]} IS 'MASKED WITH {regla}';")
            aplicadas.append({"columna": f"{k[0]}.{k[1]}", "regla": regla})
    psql("pagila-anon", DB, "\n".join(etiquetas))
    res["columnas_con_regla"] = aplicadas
    res["columnas_sin_funcion_nativa"] = sin_funcion

    # 5. Enmascaramiento estático.
    t0 = time.time()
    try:
        psql("pagila-anon", DB, "set role enmascarador; select anon.anonymize_database();")
        res["enmascarado"] = "ok"
    except RuntimeError as e:
        res["enmascarado"] = "error: " + str(e).strip().splitlines()[-1][:300]
    res["segundos_enmascarar"] = round(time.time() - t0, 1)

    if res["enmascarado"] == "ok":
        # 6. Integridad: FK siguen siendo las mismas y válidas.
        res["fk_antes"] = int(fks_antes)
        res["fk_despues"] = int(uno("pagila-anon", DB,
            "select count(*) from pg_constraint where contype = 'f' and convalidated;"))

        # 7. Formato y originales que quedan.
        res["customer"] = _medir_customer("pagila-anon", DB)
        res["staff"] = _medir_staff("pagila-anon", DB)
        res["payment"] = _medir_payment("pagila-anon", DB)
        res["address_district"] = _medir_district("pagila-anon", DB)

        # 8. Copiar el resultado de vuelta a pagila-db para evaluarlo con E3. Solo el esquema public
        #    (sin anon ni verif): pagila-db (PG 16) no puede restaurar un dump de pagila-anon (PG 18)
        #    en formato custom, y tampoco tiene instalada la extensión anon.
        t0 = time.time()
        psql("pagila-db", "postgres", f"drop database if exists {DB} with (force); create database {DB};")
        dump2 = subprocess.run(["docker", "exec", "pagila-anon", "pg_dump", "-U", "postgres", "--format=plain",
                                "--no-owner", "--no-privileges", "-n", "public", DB],
                               capture_output=True, check=True).stdout
        # El dump de PG 18 trae cosas que el psql/servidor de pagila-db (PG 16) no entiende todavía:
        # los meta-comandos \restrict / \unrestrict y el parámetro transaction_timeout.
        dump2 = b"\n".join(l for l in dump2.splitlines()
                           if not l.startswith(b"\\restrict") and not l.startswith(b"\\unrestrict")
                           and not l.startswith(b"SET transaction_timeout")
                           and l.strip() != b"CREATE SCHEMA public;"
                           and b"SECURITY LABEL FOR anon" not in l)
        r2 = subprocess.run(["docker", "exec", "-i", "pagila-db", "psql", "-U", "postgres", "-X", "-v",
                            "ON_ERROR_STOP=1", "-d", DB], input=dump2, capture_output=True)
        if r2.returncode != 0:
            raise RuntimeError(r2.stderr.decode()[-2000:])
        res["segundos_copia_de_vuelta"] = round(time.time() - t0, 1)

    salida = AQUI / "resultados"
    salida.mkdir(exist_ok=True)
    (salida / f"{DB}.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(res, indent=2, ensure_ascii=False))


def _medir_customer(cont, db):
    n, iguales_nombre, iguales_correo, distintos_nombre, uuid_validos = uno(cont, db, """
        select count(*),
          count(*) filter (where c.first_name = v.first_name and c.last_name = v.last_name),
          count(*) filter (where c.email = v.email),
          count(distinct c.first_name || ' ' || c.last_name),
          count(*) filter (where c.uuid is not null)
        from customer c join verif.customer v using (customer_id);""").split("|")
    emails_validos = uno(cont, db, "select count(*) from customer where email ~ '^[^@]+@[^@]+\\.[^@]+$';")
    return {"clientes": int(n), "nombre_completo_igual_al_original": int(iguales_nombre),
            "correo_igual_al_original": int(iguales_correo),
            "nombres_completos_distintos": int(distintos_nombre), "de": int(n),
            "correos_con_formato_valido": int(emails_validos), "uuid_no_nulos": int(uuid_validos)}


def _medir_staff(cont, db):
    n, iguales_usuario, iguales_pass = uno(cont, db, """
        select count(*), count(*) filter (where s.username = v.username),
               count(*) filter (where s.password = v.password)
        from staff s join verif.staff v using (staff_id);""").split("|")
    return {"empleados": int(n), "usuario_igual_al_original": int(iguales_usuario),
            "password_igual_al_original": int(iguales_pass)}


def _medir_district(cont, db):
    n, iguales, distintos, vacios = uno(cont, db, """
        select count(*), count(*) filter (where a.district = v.district),
               count(distinct a.district), count(*) filter (where a.district = '' or a.district is null)
        from address a join verif.address v using (address_id);""").split("|")
    return {"direcciones": int(n), "district_igual_al_original": int(iguales),
            "districts_distintos_generados": int(distintos), "district_vacio": int(vacios)}


def _medir_payment(cont, db):
    n, negativos, iguales = uno(cont, db, """
        select count(*), count(*) filter (where p.amount < 0),
               count(*) filter (where p.amount = v.amount)
        from payment p join verif.payment v using (payment_id);""").split("|")
    return {"pagos": int(n), "monto_negativo": int(negativos), "monto_igual_al_original": int(iguales)}


if __name__ == "__main__":
    main()
