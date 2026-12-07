-- Funciones de enmascaramiento en español para B1u / B1e (esquema `masc_es`, declarado TRUSTED para anon).
-- Usan masc.h (hash con la sal secreta de la base) de pruebas/salud/B1-anon/masc.sql, que se carga antes.
-- Todas son deterministas: el mismo valor original da el mismo seudónimo en cualquier tabla o texto.
create schema if not exists masc_es;

-- Listas de reemplazo por país (nombres por sexo, apellidos, calles); las carga b1_anon_es.py.
create table if not exists masc_es.lista (pais text, tipo text, i int, valor text, clave text,
                                          primary key (pais, tipo, i));
create index if not exists lista_clave on masc_es.lista (pais, tipo, clave);

create or replace function masc_es.plano(t text) returns text language sql immutable parallel safe
  as $$ select translate(lower(t), 'áéíóúüñàèìòùç', 'aeiouunaeiouc') $$;

-- (el parámetro no puede llamarse «clave»: en la consulta ganaría la columna homónima de la tabla)
create or replace function masc_es.elegir(p text, t text, k text) returns text language sql stable parallel safe
  as $$ select valor from masc_es.lista where pais = p and tipo = t and i =
          (masc.h(t || masc_es.plano(k)) % (select count(*) from masc_es.lista where pais = p and tipo = t))::int $$;

-- Como elegir, pero nunca devuelve el mismo valor (con listas de ~25 nombres pasaría 1 de cada 25 veces).
create or replace function masc_es.otro(p text, t text, base text) returns text language plpgsql stable as $$
declare r text := masc_es.elegir(p, t, base);
begin
  if masc_es.plano(r) = base then r := masc_es.elegir(p, t, base || '#'); end if;
  if masc_es.plano(r) = base then r := masc_es.elegir(p, t, base || '##'); end if;
  return r;
end $$;

-- Una palabra de un nombre: si es un nombre de mujer, otro de mujer; si es de hombre, otro de hombre; si no, un
-- apellido. Las partículas y los títulos quedan. La puntuación pegada a la palabra se conserva.
create or replace function masc_es.palabra(p text, w text) returns text language plpgsql stable parallel safe as $$
declare m text[]; base text;
begin
  m := regexp_match(w, '^([^[:alpha:]]*)(.*?)([^[:alpha:]]*)$');
  base := masc_es.plano(m[2]);
  if base = '' or base in ('dr', 'dra', 'sr', 'sra', 'de', 'da', 'del', 'la', 'las', 'los', 'y', 'e', 'san') then
    return w;
  end if;
  if exists (select 1 from masc_es.lista where pais = p and tipo = 'nombre_x' and clave = base) then
    return m[1] || masc_es.otro(p, 'nombre_x', base) || m[3];   -- de mujer y de hombre (José, Reyes): otro ambiguo
  elsif exists (select 1 from masc_es.lista where pais = p and tipo = 'nombre_f' and clave = base) then
    return m[1] || masc_es.otro(p, 'nombre_f', base) || m[3];
  elsif exists (select 1 from masc_es.lista where pais = p and tipo = 'nombre_m' and clave = base) then
    return m[1] || masc_es.otro(p, 'nombre_m', base) || m[3];
  end if;
  return m[1] || masc_es.otro(p, 'apellido', base) || m[3];
end $$;

create or replace function masc_es.nombres(p text, t text) returns text language sql stable parallel safe
  as $$ select case when t is null or t = '' then t else
          (select string_agg(masc_es.palabra(p, w), ' ' order by i)
           from regexp_split_to_table(t, '\s+') with ordinality x(w, i)) end $$;

-- Pone los dígitos `nuevos` en las posiciones de los dígitos de `t` (conserva puntos, guiones, espacios, prefijos).
create or replace function masc_es.poner_digitos(t text, nuevos text) returns text language plpgsql immutable as $$
declare r text := ''; k int := 1; c text;
begin
  foreach c in array regexp_split_to_array(t, '') loop
    if c ~ '[0-9]' and k <= length(nuevos) then r := r || substr(nuevos, k, 1); k := k + 1; else r := r || c; end if;
  end loop;
  return r;
end $$;

-- Cédula uruguaya: 7 dígitos seudónimos + dígito verificador correcto, con la misma forma escrita.
create or replace function masc_es.dv_cedula(n7 text) returns int language sql immutable as $$
  select (10 - (2 * substr(n7, 1, 1)::int + 9 * substr(n7, 2, 1)::int + 8 * substr(n7, 3, 1)::int
               + 7 * substr(n7, 4, 1)::int + 6 * substr(n7, 5, 1)::int + 3 * substr(n7, 6, 1)::int
               + 4 * substr(n7, 7, 1)::int) % 10) % 10 $$;
create or replace function masc_es.cedula(t text) returns text language plpgsql stable as $$
declare d text := regexp_replace(t, '\D', '', 'g'); n7 text;
begin
  if t is null or length(d) not in (7, 8) then return t; end if;
  n7 := (1000000 + masc.h('ci' || lpad(d, 8, '0')) % 6000000)::text;
  return masc_es.poner_digitos(t, right(n7 || masc_es.dv_cedula(n7)::text, length(d)));
end $$;

-- DNI / NIE: número seudónimo + letra de control correcta; un NIE sigue siendo NIE (misma letra inicial).
create or replace function masc_es.dni_nie(t text) returns text language plpgsql stable as $$
declare u text := upper(regexp_replace(t, '[\s-]', '', 'g')); letras text := 'TRWAGMYFPDXBNJZSQVHLCKE';
        pre text; n text;
begin
  if t is null or length(u) <> 9 then return t; end if;
  if left(u, 1) in ('X', 'Y', 'Z') then
    pre := left(u, 1);
    n := lpad((masc.h('nie' || u) % 10000000)::text, 7, '0');
    return pre || n || substr(letras, (((position(pre in 'XYZ') - 1)::text || n)::bigint % 23 + 1)::int, 1);
  end if;
  n := lpad((1000000 + masc.h('dni' || u) % 98999999)::text, 8, '0');
  return n || substr(letras, (n::bigint % 23 + 1)::int, 1);
end $$;

-- NSS: misma provincia (2 dígitos) + número seudónimo + control (mod 97) correcto.
create or replace function masc_es.nss(t text) returns text language plpgsql stable as $$
declare d text := regexp_replace(t, '\D', '', 'g'); b text;
begin
  if t is null or length(d) <> 12 then return t; end if;
  b := left(d, 2) || lpad((masc.h('nss' || d) % 100000000)::text, 8, '0');
  return masc_es.poner_digitos(t, b || lpad((b::bigint % 97)::text, 2, '0'));
end $$;

-- Credencial cívica: serie de tres letras (misma regla del generador) y número seudónimos.
create or replace function masc_es.credencial(t text) returns text language sql stable as $$
  select case when t is null or t = '' then t else
    substr('ABCDEFGHIJKLMNOPQRS', (masc.h('cc1' || t) % 19)::int + 1, 1) ||
    substr('AB', (masc.h('cc2' || t) % 2)::int + 1, 1) ||
    substr('ABCDEFGHIJ', (masc.h('cc3' || t) % 10)::int + 1, 1) || ' ' || (1 + masc.h('cc4' || t) % 59999)::text end $$;

-- Mismo formato alfanumérico: cada dígito por un dígito y cada letra por una letra (CIP, n.º de afiliado,
-- registro profesional, colegiado).
create or replace function masc_es.alnum(t text) returns text language sql stable as $$
  select case when t is null or t = '' then t else
    (select string_agg(case when c ~ '[0-9]' then (masc.h('an' || t || i::text) % 10)::text
                            when c ~ '[A-Z]' then chr(65 + (masc.h('al' || t || i::text) % 26)::int)
                            when c ~ '[a-z]' then chr(97 + (masc.h('al' || t || i::text) % 26)::int)
                            else c end, '' order by i)
     from unnest(string_to_array(t, null)) with ordinality u(c, i)) end $$;

-- Teléfono: mismo prefijo de país y mismos dos primeros dígitos del número nacional (móvil / fijo, operador); el
-- resto seudónimo, calculado sobre el número nacional (096 837 623 y +598 96 837 623 dan el mismo seudónimo).
create or replace function masc_es.telefono(t text) returns text language plpgsql stable as $$
declare d text := regexp_replace(t, '\D', '', 'g'); cc text := ''; cero text := ''; n text; nuevo text;
begin
  if t is null or length(d) < 6 then return t; end if;
  if t ~ '^\s*\+598' then cc := '598'; elsif t ~ '^\s*\+34' then cc := '34'; end if;
  n := substr(d, length(cc) + 1);
  if cc = '' and left(n, 1) = '0' then cero := '0'; n := substr(n, 2); end if;
  nuevo := left(n, 2) || lpad((masc.h('tel' || n) % (10 ^ (length(n) - 2))::bigint)::text, length(n) - 2, '0');
  return masc_es.poner_digitos(t, cc || cero || nuevo);
end $$;

-- Correo «nombre.apellido[nn]@dominio»: las palabras del usuario pasan por la misma tabla que los nombres (queda
-- coherente con las columnas nombre y apellido); los números se reemplazan; el dominio (el proveedor) queda.
create or replace function masc_es.correo(p text, t text) returns text language sql stable as $$
  select case when t is null or t = '' or position('@' in t) = 0 then t else
    (select string_agg(replace(masc_es.plano(masc_es.palabra(p, w)), ' ', ''), '.' order by i)
     from regexp_split_to_table(regexp_replace(split_part(t, '@', 1), '[0-9]+$', ''), '\.') with ordinality x(w, i))
    || coalesce((select (masc.h('co' || t) % 99 + 1)::text where split_part(t, '@', 1) ~ '[0-9]+$'), '')
    || '@' || split_part(t, '@', 2) end $$;

-- Dirección: otra calle del país y otro número; si tenía apartamento (UY), otro apartamento.
create or replace function masc_es.direccion(p text, t text) returns text language sql stable as $$
  select case when t is null or t = '' then t else
    masc_es.elegir(p, 'calle', t) || case when p = 'es' then ', ' else ' ' end ||
    (case when p = 'es' then 1 + masc.h('nro' || t) % 199 else 100 + masc.h('nro' || t) % 4900 end)::text ||
    case when t ~* 'apto' then ' apto. ' || (1 + masc.h('ap' || t) % 12)::text ||
                               lpad((masc.h('ap2' || t) % 10)::text, 2, '0') else '' end end $$;

create or replace function masc_es.cp(t text) returns text language sql immutable as $$
  select case when t is null or t = '' then t else left(t, 2) || repeat('0', length(t) - 2) end $$;

create or replace function masc_es.igual(t text) returns text language sql immutable as $$ select t $$;

-- Paciente de una consulta (para desplazar las fechas de recetas y resultados con el desplazamiento del paciente).
create or replace function masc_es.paciente_consulta(c int) returns bigint language sql stable as $$
  select paciente_id::bigint from public.consulta where id_consulta = c $$;

security label for anon on schema masc_es is 'TRUSTED';
grant usage on schema masc_es to enmascarador;
grant select on masc_es.lista to enmascarador;
