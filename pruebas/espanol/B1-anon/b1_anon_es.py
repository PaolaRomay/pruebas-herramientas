#!/usr/bin/env python3
"""B1u / B1e: PostgreSQL Anonymizer sobre los subconjuntos en español (C1u / C1e, 162 pacientes por base).

Variantes:
  nativas  solo funciones de la extensión, como en la documentación: nombres con anon.pseudo_first_name /
           pseudo_last_name (la extensión no trae datos falsos en español: solo en_US, fr_FR, pt_BR, ar_SA, ja_JP,
           zh_CN, zh_TW), documentos y números con anon.partial, correo con anon.dummy_free_email, dirección con
           anon.fake_address, localidad con anon.pseudo_city, fechas con anon.dnoise (por fila). El texto libre no se
           toca (la extensión no detecta datos en texto).
  espanol  funciones propias (masc_es.sql, sobre masc.sql de B1m / B1s): nombres y apellidos de listas en español
           (del generador para UY, de Faker es_ES para ES) respetando el sexo, documentos con dígito o letra de
           control válidos (cédula, DNI / NIE, NSS), teléfonos con el mismo prefijo, correo coherente con el nombre,
           otra calle, localidad generalizada al departamento / provincia, código postal a 2 dígitos, fechas
           desplazadas por paciente. Además, el texto libre (`consulta.observaciones`): GLiNER2 detecta (etapa 2)
           y cada fragmento se reemplaza con la MISMA función que su columna, para que el seudónimo del texto
           coincida con el de las columnas.
Ids internos (enteros autoincrementales sin significado fuera de la base) y datos de salud quedan iguales.

Las reglas salen de la verdad congelada (`_bases/verdad/<pais>/verdad_columnas.csv`): toda columna `ident_*`, las
fechas y los lugares tienen regla; el script falla si alguna queda sin regla.

Uso:  .venv/bin/python pruebas/espanol/B1-anon/b1_anon_es.py --pais uy --variante espanol
Salida: resultados/<pais>_<variante>.json (solo conteos y métricas)
"""
import argparse
import csv
import datetime
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import psycopg2

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(RAIZ / "pruebas/espanol/_bases"))
import datos_pais as D  # noqa: E402

SAL = "sal-secreta-b1-espanol-2026-12-07"   # se publica para poder medir; en un sistema real, fuera del repo
REGION = {"uy": "departamento", "es": "provincia"}


def psql(db, q, usuario="postgres"):
    r = subprocess.run(["docker", "exec", "-i", "salud-anon", "psql", "-U", usuario, "-X", "-q", "-At", "-v",
                        "ON_ERROR_STOP=1", "-d", db, "-f", "-"], input=q.encode(), capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode()[-2000:])
    return r.stdout.decode().strip()


def conectar(db):
    c = psycopg2.connect(host="127.0.0.1", port=55434, user="postgres", password="postgres", dbname=db)
    c.autocommit = True
    return c


def plano(t):
    return t.lower().translate(str.maketrans("áéíóúüñàèìòùç", "aeiouunaeiouc"))


def listas(pais):
    if pais == "uy":
        f, m, a, calles = D.NOMBRES_UY_F, D.NOMBRES_UY_M, D.APELLIDOS_UY, D.CALLES_UY
    else:
        from faker.providers.person.es_ES import Provider as P
        f, m, a, calles = list(P.first_names_female), list(P.first_names_male), list(P.last_names), D.CALLES_ES
    ambiguos = [x for x in f if x in set(m)]   # nombres de mujer y de hombre: se reemplazan entre ellos
    if len(ambiguos) < 3:
        ambiguos = []
    return {"nombre_f": [x for x in f if x not in ambiguos], "nombre_m": [x for x in m if x not in ambiguos],
            "nombre_x": ambiguos, "apellido": a, "calle": calles}


# ------------------------------------------------------------------ reglas por columna

def regla(pais, variante, tabla, col):
    p = f"''{pais}''"
    if variante == "nativas":
        semilla = {"paciente": "id_paciente", "contacto_emergencia": "id_contacto", "profesional": "id_profesional"}
        s = semilla.get(tabla, "1")
        r = {
            "nombre": f"anon.pseudo_first_name({s})", "primer_apellido": f"anon.pseudo_last_name({s})",
            "segundo_apellido": f"anon.pseudo_last_name({s}, ''2'')", "apellidos": f"anon.pseudo_last_name({s})",
            "nombre_completo": "anon.dummy_name()",   # una regla = una llamada: no se puede concatenar
            "correo": "anon.dummy_free_email()", "direccion": "anon.fake_address()",
            "localidad": f"anon.pseudo_city({s})", "codigo_postal": "anon.partial(codigo_postal, 2, ''XXX'', 0)",
            "telefono": "anon.partial(telefono, 3, ''******'', 2)",
        }
        if col in r:
            return r[col]
        if col in ("cedula", "dni_nie"):   # únicas: anon.partial repite valores y la anonimización entera falla
            return f"anon.hash({col})"
        if col in ("documento", "nss", "cip", "credencial_civica", "nro_afiliado",
                   "nro_registro_msp", "nro_colegiado"):
            return f"anon.partial({col}, 1, ''******'', 1)"
        if col in ("fecha_nacimiento", "fecha_inicio", "fecha_fin", "fecha"):
            return f"anon.dnoise({col}, ''180 days''::interval)"
        if col == "fecha_hora":
            return "anon.dnoise(fecha_hora, ''180 days''::interval)"
        if col in (REGION[pais], "comunidad_autonoma"):
            return None
        return "SIN REGLA"
    clave_pac = {"paciente": "id_paciente", "consulta": "paciente_id",
                 "receta": "masc_es.paciente_consulta(id_consulta)",
                 "resultado_lab": "masc_es.paciente_consulta(consulta)"}
    r = {"nombre": f"masc_es.nombres({p}, nombre)", "primer_apellido": f"masc_es.nombres({p}, primer_apellido)",
         "segundo_apellido": f"masc_es.nombres({p}, segundo_apellido)", "apellidos": f"masc_es.nombres({p}, apellidos)",
         "nombre_completo": f"masc_es.nombres({p}, nombre_completo)", "correo": f"masc_es.correo({p}, correo)",
         "direccion": f"masc_es.direccion({p}, direccion)", "localidad": f"masc_es.igual({REGION[pais]})",
         "codigo_postal": "masc_es.cp(codigo_postal)", "telefono": "masc_es.telefono(telefono)",
         "cedula": "masc_es.cedula(cedula)", "dni_nie": "masc_es.dni_nie(dni_nie)", "nss": "masc_es.nss(nss)",
         "credencial_civica": "masc_es.credencial(credencial_civica)", "cip": "masc_es.alnum(cip)",
         "nro_afiliado": "masc_es.alnum(nro_afiliado)", "nro_registro_msp": "masc_es.alnum(nro_registro_msp)",
         "nro_colegiado": "masc_es.alnum(nro_colegiado)",
         "documento": "masc_es.cedula(documento)" if pais == "uy" else "masc_es.dni_nie(documento)"}
    if col in r:
        return r[col]
    if col in ("fecha_nacimiento", "fecha_hora", "fecha_inicio", "fecha_fin", "fecha") and tabla in clave_pac:
        return f"masc.desplazar({col}, {clave_pac[tabla]})"
    if col in (REGION[pais], "comunidad_autonoma"):
        return None
    return "SIN REGLA"


def necesita_regla(fila):
    if fila["sensible"] != "si":
        return False
    if fila["categoria"].startswith("ident_") and fila["categoria"] != "ident_opaco":
        return True
    return fila["categoria"] == "cuasi" and (fila["entidad_esperada"] in ("DATE_TIME", "LOCATION")
                                             or fila["columna"] == "codigo_postal")


# ------------------------------------------------------------------ texto libre

def texto_libre(db, pais):
    """Detecta con GLiNER2 y reemplaza con las funciones de las columnas. Devuelve conteos."""
    import importlib.util
    s = importlib.util.spec_from_file_location("det", RAIZ / "pruebas/espanol/AT-texto-libre/detectar.py")
    det = importlib.util.module_from_spec(s)
    s.loader.exec_module(det)
    con = conectar(db)
    cur = con.cursor()
    cur.execute(f"select c.id_consulta, c.paciente_id, c.observaciones, p.{REGION[pais]}, masc.dias(c.paciente_id::text) "
                "from consulta c join paciente p on p.id_paciente = c.paciente_id order by 1")
    filas = cur.fetchall()
    docs = [{"id": str(i), "texto": t or ""} for i, _, t, _, _ in filas]
    t0 = time.time()
    pred = det.gliner("es", pais, docs)
    t_det = time.time() - t0
    func_doc = "masc_es.cedula(%s)" if pais == "uy" else "masc_es.dni_nie(%s)"
    nuevos, n_reemp, por_tipo = [], 0, {}
    for (i, pac, texto, region, dias), pr in zip(filas, pred):
        spans = sorted((s for s in pr["spans"] if s["score"] >= 0.3), key=lambda s: (s["inicio"], -s["fin"]))
        elegidos, fin = [], -1
        for s in spans:   # sin solapamientos: el primero y más largo
            if s["inicio"] >= fin:
                elegidos.append(s)
                fin = s["fin"]
        for s in reversed(elegidos):
            tipo = s["tipo"]
            if tipo in ("DOCUMENTO", "ID", "TELEFONO", "LUGAR") and re.search(r"\d", texto[s["inicio"]:s["fin"]]):
                # los números se extienden a los caracteres numéricos pegados (el «-0» final de la cédula), y un
                # número etiquetado como lugar (GLiNER confunde cédulas con códigos postales) se trata como número
                while s["fin"] < len(texto) and re.match(r"[\d.\-]", texto[s["fin"]]) and \
                        re.match(r"[\d]", texto[s["fin"] + 1:s["fin"] + 2] or "x"):
                    s["fin"] += 2 if texto[s["fin"]] in ".-" else 1
                if tipo == "LUGAR":
                    tipo = "ID"
            v = texto[s["inicio"]:s["fin"]]
            if tipo == "PERSONA":
                cur.execute("select masc_es.nombres(%s, %s)", (pais, v))
            elif tipo in ("DOCUMENTO", "ID"):
                d = re.sub(r"\D", "", v)
                if pais == "uy" and len(d) == 8 and D.cedula_valida(v):
                    cur.execute("select masc_es.cedula(%s)", (v,))
                elif pais == "es" and D.dni_nie_valido(v):
                    cur.execute("select masc_es.dni_nie(%s)", (v,))
                elif pais == "es" and len(d) == 12:
                    cur.execute("select masc_es.nss(%s)", (v,))
                else:
                    cur.execute("select masc_es.alnum(%s)", (v,))
            elif tipo == "TELEFONO":
                cur.execute("select masc_es.telefono(%s)", (v,))
            elif tipo == "CORREO":
                cur.execute("select masc_es.correo(%s, %s)", (pais, v))
            elif tipo == "DIRECCION":
                cur.execute("select masc_es.direccion(%s, %s)", (pais, v))
            elif tipo == "LUGAR":
                cur.execute("select %s", (region,))
            elif tipo == "FECHA":
                m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", v.strip())
                if not m:
                    continue
                try:
                    f = datetime.date(int(m[3]), int(m[2]), int(m[1])) + datetime.timedelta(days=dias)
                except ValueError:
                    continue
                cur.execute("select %s", (f.strftime("%d/%m/%Y"),))
            else:      # EDAD, CENTRO, PROFESION: quedan
                continue
            nuevo = cur.fetchone()[0]
            texto = texto[:s["inicio"]] + nuevo + texto[s["fin"]:]
            n_reemp += 1
            por_tipo[tipo] = por_tipo.get(tipo, 0) + 1
        nuevos.append((texto, i))
    cur.executemany("update consulta set observaciones = %s where id_consulta = %s", nuevos)
    con.close()
    return {"consultas": len(filas), "fragmentos_reemplazados": n_reemp, "por_tipo": por_tipo,
            "segundos_deteccion": round(t_det, 1)}


# ------------------------------------------------------------------ mediciones

COHERENCIA = {
    "receta: fin >= inicio": "select count(*) from receta where fecha_fin < fecha_inicio",
    "consulta después del nacimiento": "select count(*) from consulta c join paciente p on p.id_paciente = c.paciente_id "
                                       "where c.fecha_hora::date < p.fecha_nacimiento",
    "receta desde la consulta": "select count(*) from receta r join consulta c using (id_consulta) "
                                "where r.fecha_inicio < c.fecha_hora::date",
    "resultado desde la consulta": "select count(*) from resultado_lab r join consulta c on c.id_consulta = r.consulta "
                                   "where r.fecha < c.fecha_hora::date",
}


def medir(db, pais, res):
    con = conectar(db)
    cur = con.cursor()
    doc = "cedula" if pais == "uy" else "dni_nie"
    valido = D.cedula_valida if pais == "uy" else D.dni_nie_valido
    espanoles = {plano(x) for x in D.NOMBRES_UY_F + D.NOMBRES_UY_M}
    from faker.providers.person.es_ES import Provider as P
    espanoles |= {plano(x) for x in list(P.first_names_female) + list(P.first_names_male)}
    fem = {plano(x) for x in D.NOMBRES_UY_F + list(P.first_names_female)}
    masc = {plano(x) for x in D.NOMBRES_UY_M + list(P.first_names_male)}
    cur.execute(f"select v.nombre, v.primer_apellido, v.{doc}, v.telefono, v.correo, v.fecha_nacimiento, p.nombre, "
                f"p.primer_apellido, p.{doc}, p.telefono, p.correo, p.fecha_nacimiento, p.sexo, "
                f"p.fecha_nacimiento - v.fecha_nacimiento from verif.pac v join paciente p using (id_paciente)")
    filas = cur.fetchall()
    n = len(filas)
    tel_ok = re.compile(r"^(\+598 9\d|09\d|[24]\d{3})" if pais == "uy" else r"^(\+34 [679]|[679]\d\d)")
    m = {"pacientes": n,
         "nombre_igual": sum(f[0] == f[6] for f in filas), "apellido_igual": sum(f[1] == f[7] for f in filas),
         "telefonos": sum(bool(f[3]) for f in filas),
         "documento_igual": sum(f[2] == f[8] for f in filas), "telefono_igual": sum(bool(f[3]) and f[3] == f[9] for f in filas),
         "correo_igual": sum(bool(f[4]) and f[4] == f[10] for f in filas),
         "documento_valido": sum(bool(f[8]) and valido(f[8]) for f in filas),
         "documento_valido_origen": sum(bool(f[2]) and valido(f[2]) for f in filas),
         "documentos_distintos": len({f[8] for f in filas}),
         "telefono_formato_del_pais": sum(bool(f[9]) and bool(tel_ok.match(f[9])) for f in filas),
         "telefono_formato_origen": sum(bool(f[3]) and bool(tel_ok.match(f[3])) for f in filas),
         "nombre_en_espanol": sum(plano(f[6].split()[0]) in espanoles for f in filas),
         "nombre_coherente_con_sexo": sum((plano(f[6].split()[0]) in fem) if f[12] == "F" else
                                          (plano(f[6].split()[0]) in masc) for f in filas),
         "correo_coherente_con_nombre": sum(bool(f[10]) and plano(f[6].split()[0]).replace(" ", "") in f[10]
                                            for f in filas),
         "correos": sum(bool(f[10]) for f in filas)}
    if pais == "es":
        cur.execute("select p.nss, v.nss from paciente p join verif.pac v using (id_paciente)")
        x = cur.fetchall()
        m["nss_valido"] = f"{sum(bool(a) and len(re.sub(r'[^0-9]', '', a)) == 12 and int(re.sub(r'[^0-9]', '', a)[:10]) % 97 == int(re.sub(r'[^0-9]', '', a)[10:]) for a, _ in x)} de {sum(bool(b) for _, b in x)}"
        m["nss_igual"] = sum(bool(b) and a == b for a, b in x)
    else:
        cur.execute("select p.credencial_civica from paciente p")
        x = [a for (a,) in cur.fetchall() if a]
        m["credencial_formato"] = f"{sum(bool(re.fullmatch(r'[A-S][AB][A-J] [0-9]{1,5}', a)) for a in x)} de {len(x)}"
        cur.execute("select documento from contacto_emergencia where documento is not null and documento <> ''")
        x = [a for (a,) in cur.fetchall()]
        m["contacto_documento_valido"] = f"{sum(D.cedula_valida(a) for a in x)} de {len(x)}"
    res["directos"] = m
    # Desplazamiento de fechas por paciente: nacimiento y consultas.
    cur.execute("""select count(*), count(*) filter (where n = 1) from (
                     select paciente_id, count(distinct d) n from (
                       select c.paciente_id, c.fecha_hora::date - v.fecha_hora::date d from consulta c
                         join verif.cons v using (id_consulta)
                       union all select p.id_paciente, p.fecha_nacimiento - v.fecha_nacimiento from paciente p
                         join verif.pac v using (id_paciente)) y group by 1) z""")
    tot, uno = cur.fetchone()
    res["fechas_por_paciente"] = {"pacientes": tot, "con_un_solo_desplazamiento": uno}
    # Texto libre: ¿quedan los valores originales? ¿coincide el seudónimo con el de las columnas?
    verdad = {}
    for l in open(RAIZ / f"pruebas/espanol/_bases/salidas_grandes/{pais}/verdad_texto.jsonl", encoding="utf-8"):
        d = json.loads(l)
        verdad[d["id"]] = d["spans"]
    cur.execute("select c.id_consulta, c.observaciones, c.paciente_id, p.nombre, p.primer_apellido, "
                f"p.{doc}, vp.nombre, vp.primer_apellido, vp.{doc} from consulta c join paciente p on p.id_paciente = c.paciente_id "
                "join verif.pac vp on vp.id_paciente = c.paciente_id")
    quedan, total, coh_nom, n_nom, coh_doc, n_doc, parcial = {}, {}, 0, 0, 0, 0, {}
    for i, obs, _, nom, ape, dc, vnom, vape, vdc in cur.fetchall():
        for s in verdad.get(i, []):
            t = s["tipo"]
            total[t] = total.get(t, 0) + 1
            quedan[t] = quedan.get(t, 0) + (s["valor"] in (obs or ""))
            if t.startswith("NOMBRE"):   # más estricto: queda alguna palabra del nombre (de 4 letras o más)
                palabras = [w for w in re.findall(r"\w+", s["valor"]) if len(w) >= 4]
                parcial[t] = parcial.get(t, 0) + any(re.search(rf"\b{re.escape(w)}\b", obs or "") for w in palabras)
            if t == "NOMBRE_PACIENTE" and s["valor"].startswith(vnom.split()[0]):
                n_nom += 1
                coh_nom += (nom.split()[0] in obs and ape.split()[-1] in obs)
            if t == "DOCUMENTO" and re.sub(r"\W", "", s["valor"]) == re.sub(r"\W", "", vdc or ""):
                n_doc += 1
                coh_doc += re.sub(r"\D", "", dc or "x") in re.sub(r"[^\dA-Z ]", "", obs or "").replace(" ", "")
    res["texto"] = {"fragmentos_verdad": sum(total.values()), "quedan_originales": sum(quedan.values()),
                    "quedan_por_tipo": {t: f"{quedan.get(t, 0)} de {n}" for t, n in sorted(total.items())},
                    "nombres_con_alguna_palabra_original": {t: f"{n} de {total[t]}" for t, n in sorted(parcial.items())},
                    "nombre_del_paciente_igual_que_en_la_columna": f"{coh_nom} de {n_nom}",
                    "documento_igual_que_en_la_columna": f"{coh_doc} de {n_doc}"}
    con.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pais", choices=["uy", "es"], required=True)
    ap.add_argument("--variante", choices=["nativas", "espanol"], required=True)
    a = ap.parse_args()
    origen, db = f"clinica_{a.pais}_c1_espanol", f"b1{a.pais[0]}_{a.variante}"
    res = {"prueba": f"B1{a.pais[0]}", "variante": a.variante, "origen": origen, "destino": db,
           "fecha": datetime.datetime.now().isoformat(timespec="seconds")}
    t0 = time.time()
    psql("postgres", f"drop database if exists {db} with (force); create database {db};")
    dump = subprocess.run(["docker", "exec", "pagila-db", "pg_dump", "-U", "postgres", "-Fc", "--no-owner",
                           "--no-privileges", origen], capture_output=True, check=True).stdout
    r = subprocess.run(["docker", "exec", "-i", "salud-anon", "pg_restore", "-U", "postgres", "--no-owner", "-d", db],
                       input=dump, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode()[-2000:])
    res["segundos_copia"] = round(time.time() - t0, 1)

    psql(db, f"""
        create extension if not exists anon;
        alter database {db} set anon.salt = '{SAL}';
        do $$ declare r record; begin
          for r in select c.relname from pg_class c join pg_namespace n on n.oid = c.relnamespace
                   where c.relkind = 'r' and n.nspname = 'public' loop
            execute format('alter table public.%I owner to enmascarador', r.relname); end loop;
          for r in select c.relname, k.conname from pg_constraint k join pg_class c on c.oid = k.conrelid
                   join pg_namespace n on n.oid = c.relnamespace where k.contype = 'f' and n.nspname = 'public' loop
            execute format('alter table public.%I alter constraint %I deferrable', r.relname, r.conname); end loop;
        end $$;
        select anon.init();
        grant usage on schema anon to enmascarador;
        grant select on all tables in schema anon to enmascarador;
        grant usage on schema public to enmascarador;""")
    psql(db, (RAIZ / "pruebas/salud/B1-anon/masc.sql").read_text())
    psql(db, (AQUI / "masc_es.sql").read_text())
    con = conectar(db)
    cur = con.cursor()
    for tipo, vals in listas(a.pais).items():
        cur.executemany("insert into masc_es.lista values (%s, %s, %s, %s, %s)",
                        [(a.pais, tipo, i, v, plano(v)) for i, v in enumerate(dict.fromkeys(vals))])
    doc = "cedula" if a.pais == "uy" else "dni_nie"
    extra = ", nss" if a.pais == "es" else ""
    cur.execute(f"""create schema verif;
        create table verif.pac as select id_paciente, nombre, primer_apellido, {doc}, telefono, correo,
                                         fecha_nacimiento{extra} from paciente;
        create table verif.cons as select id_consulta, paciente_id, fecha_hora from consulta;""")
    con.close()
    res["fk_declaradas"] = int(psql(db, "select count(*) from pg_constraint where contype = 'f'"))
    coh = {k: {"antes": int(psql(db, q))} for k, q in COHERENCIA.items()}

    if a.variante == "espanol":
        res["texto_libre"] = texto_libre(db, a.pais)

    etiquetas, reglas, sin = [], [], []
    for f in csv.DictReader(open(RAIZ / f"pruebas/espanol/_bases/verdad/{a.pais}/verdad_columnas.csv",
                                 encoding="utf-8")):
        if not necesita_regla(f):
            continue
        g = regla(a.pais, a.variante, f["tabla"], f["columna"])
        if g == "SIN REGLA":
            sin.append(f"{f['tabla']}.{f['columna']}")
        elif g:
            etiquetas.append(f"SECURITY LABEL FOR anon ON COLUMN public.{f['tabla']}.{f['columna']} "
                             f"IS 'MASKED WITH FUNCTION {g}';")
            reglas.append({"columna": f"{f['tabla']}.{f['columna']}", "categoria": f["categoria"],
                           "regla": g.replace("''", "'")})
    if sin:
        raise SystemExit(f"columnas sin regla: {sin}")
    psql(db, "\n".join(etiquetas))
    res["reglas"] = reglas
    res["columnas_enmascaradas"] = len(reglas)

    t0 = time.time()
    try:
        psql(db, "set role enmascarador; select anon.anonymize_database();")
        res["enmascarado"] = "ok"
    except RuntimeError as e:
        res["enmascarado"] = "error: " + str(e).strip().splitlines()[0][:300]
    res["segundos_enmascarar"] = round(time.time() - t0, 1)
    if res["enmascarado"] == "ok":
        for k, q in COHERENCIA.items():
            coh[k]["despues"] = int(psql(db, q))
        res["coherencia"] = coh
        res["fk_validas"] = int(psql(db, "select count(*) from pg_constraint where contype = 'f' and convalidated"))
        medir(db, a.pais, res)
    (AQUI / "resultados").mkdir(exist_ok=True)
    (AQUI / "resultados" / f"{a.pais}_{a.variante}.json").write_text(json.dumps(res, indent=2, ensure_ascii=False),
                                                                    encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "reglas"}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
