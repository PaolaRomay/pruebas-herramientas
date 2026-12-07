-- Funciones del prototipo para PostgreSQL Anonymizer (esquema `flujo`, TRUSTED para anon). Se cargan después de
-- pruebas/salud/B1-anon/masc.sql y pruebas/espanol/B1-anon/masc_es.sql, y usan su hash con la sal (masc.h).
create schema if not exists flujo;

-- Paciente de cada fila de las tablas que no tienen la clave del paciente: se llena ANTES de enmascarar, siguiendo
-- las relaciones aprobadas (tabla, valor de la primera columna del camino -> clave original del paciente).
create table if not exists flujo.mapa (tabla text, valor text, paciente text, primary key (tabla, valor));
create or replace function flujo.paciente(t text, v text) returns text language sql stable parallel safe
  as $$ select paciente from flujo.mapa where tabla = t and valor = v $$;

-- Desplazamiento de fechas por paciente (el de B1: entre -180 y +180 días, el mismo para todas sus fechas), con la
-- clave como texto (sirve para enteros y para UUID). Sin paciente: igual se desplaza, con una clave fija.
create or replace function flujo.desplazar(t timestamp, clave text) returns timestamp language sql stable parallel safe
  as $$ select t + make_interval(days => masc.dias(coalesce(clave, '?'))) $$;
create or replace function flujo.desplazar(t timestamptz, clave text) returns timestamptz language sql stable parallel safe
  as $$ select t + make_interval(days => masc.dias(coalesce(clave, '?'))) $$;
create or replace function flujo.desplazar(t date, clave text) returns date language sql stable parallel safe
  as $$ select t + masc.dias(coalesce(clave, '?')) $$;
create or replace function flujo.desplazar(t text, clave text) returns text language sql stable parallel safe
  as $$ select masc.desplazar(t, coalesce(clave, '?')) $$;

-- Ids enteros: permutación con clave (a·x + b mod p, p primo < 2^31). Es una biyección: no hay colisiones, cabe en
-- un integer y el mismo id da el mismo seudónimo en todas las tablas. No conserva el largo (con ids chicos, como
-- 1..2000, conservar el largo produce colisiones seguras).
create or replace function flujo.id_perm(x bigint) returns bigint language sql stable parallel safe
  as $$ select case when x is null then null else
          ((x::numeric * (1 + masc.h('perm-a') % 2147483628) + masc.h('perm-b') % 2147483629) % 2147483629)::bigint
          end $$;

-- Ids guardados como número con decimales (Synthea guarda algunos ids como double precision).
create or replace function flujo.id_perm(x double precision) returns double precision language sql stable parallel safe
  as $$ select flujo.id_perm(x::bigint)::double precision $$;
create or replace function flujo.id_perm(x numeric) returns numeric language sql stable parallel safe
  as $$ select flujo.id_perm(x::bigint)::numeric $$;

-- Generalizaciones numéricas genéricas (cualquier tipo numérico).
create or replace function flujo.redondear(x double precision) returns double precision language sql immutable
  parallel safe as $$ select round(x::numeric, 1)::double precision $$;
create or replace function flujo.centenas(x numeric) returns numeric language sql immutable parallel safe
  as $$ select floor(x / 100) * 100 $$;

security label for anon on schema flujo is 'TRUSTED';
grant usage on schema flujo to enmascarador;
grant select on flujo.mapa to enmascarador;
