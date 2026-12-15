-- Función propia para la variante "consistentes": PostgreSQL Anonymizer no trae una función nativa
-- para regiones/provincias/departamentos (solo fake_city, fake_postcode, fake_address, etc.).
--
-- En vez de inventar nombres de la nada, se arma el reemplazo a partir de los 372 valores reales y
-- distintos que ya existen en la columna (son nombres de división administrativa de verdad: "Alberta",
-- "Andhra Pradesh", "Apulia"...). Cada fila elige uno determinísticamente según su propio valor
-- original y una sal, igual que hacen fake_city()/fake_first_name() con su propio diccionario interno.

create schema if not exists masc;

create table if not exists masc.distritos as
    select distinct district as d from address where district <> '';

create or replace function masc.fake_district(original text, sal text default 'sal-b1-pagila-2026-12-15')
returns text language sql stable as $$
    select d from masc.distritos order by md5(d || original || sal) limit 1
$$;
