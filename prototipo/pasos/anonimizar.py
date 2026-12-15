"""Paso 6 · Anonimización con PostgreSQL Anonymizer, con reglas GENERADAS desde el catálogo aprobado.

A diferencia de B1 (reglas escritas a mano columna por columna a partir de la verdad), acá cada regla sale de la
entidad que aprobó el revisor, del tipo de la columna y de un perfil de sus valores (cardinalidad, forma), con las
funciones de B1m / B1s (masc.sql), de B1u / B1e (masc_es.sql) y del prototipo (flujo.sql):

  PERSON                          nombres palabra por palabra (masc_es.nombres; listas del país: UY del generador,
                                  ES de Faker es_ES, EN de Faker en_US)
  DOCUMENTO_IDENTIDAD             cédula o DNI / NIE con control válido si los valores lo son; si no, mismo formato
  SEGURIDAD_SOCIAL                NSS con control (ES, 12 dígitos) o mismo formato
  US_SSN, licencia, pasaporte     mismo formato (masc.mismo_formato)
  PHONE_*, EMAIL_ADDRESS          correo coherente con los nombres, o teléfono con el mismo prefijo
  LOCATION                        coordenadas redondeadas; código postal a 2 dígitos (o centenas); dirección: otra
                                  calle (UY / ES) o una falsa (EN); ciudad / localidad: generalizada a la ubicación
                                  más gruesa aprobada de la misma fila (departamento, provincia, condado)
  DATE_TIME                       desplazada por paciente (la clave del paciente se busca siguiendo las relaciones
                                  aprobadas); sin camino al paciente, ruido de ±180 días
  ID_PERSONA, PROFESIONAL         ids enteros: permutación con clave (sin colisiones); UUID: masc.uuid_hash; otro
                                  texto: mismo formato
  ECONOMICO numérico              ruido del 10 %
  SALUD, DEMOGRAFICO, categorías  quedan (se necesitan para la utilidad; generalizarlas es de f05 / ARX). Una columna
                                  identificadora con <= 20 valores distintos se trata como categoría; una ubicación
                                  con >= 5 filas por valor queda, y las más finas se generalizan a ella.
  Número marcado como teléfono,   se trata como id (Presidio marca ids enteros como teléfonos y la cascada los
  documento o nombre              agrega).

Consistencia: las columnas unidas por una relación aprobada (o una FK) reciben la MISMA función, aunque el detector
haya marcado solo una de ellas; si no, la relación se rompe al enmascarar.
Texto libre (paso 3b): GLiNER2 detecta y cada fragmento se reemplaza con la misma función que su tipo de columna
(como en B1u / B1e), antes de enmascarar las columnas.
Salida: reglas.csv, anonimizar.json; la base anonimizada queda en el contenedor salud-anon.
"""
import datetime
import re
import subprocess
import time

from . import comun

SAL = "sal-secreta-prototipo-2026-12-07"   # se publica para poder medir; en un sistema real, fuera del repo
NUMERICOS = {"smallint", "integer", "bigint", "numeric", "real", "double precision"}
FECHAS = {"date", "timestamp without time zone", "timestamp with time zone"}
CAT_MAX = 20      # identificador con <= 20 valores distintos: es una categoría
GRUPO_LUGAR = 5   # ubicación con >= 5 filas por valor en promedio: queda; si no, se generaliza


# ------------------------------------------------------------------ preparación de la base

def copiar_e_iniciar(ctx):
    db = ctx.db_anon
    comun.psql_anon("postgres", f"drop database if exists {db} with (force); create database {db};")
    dump = subprocess.run(["docker", "exec", "pagila-db", "pg_dump", "-U", "postgres", "-Fc", "--no-owner",
                           "--no-privileges", ctx.db_sub], capture_output=True, check=True).stdout
    r = subprocess.run(["docker", "exec", "-i", "salud-anon", "pg_restore", "-U", "postgres", "--no-owner", "-d", db],
                       input=dump, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode()[-2000:])
    iniciar(ctx)


def iniciar(ctx):
    """Extensión anon con la sal, dueño enmascarador, FK diferibles, funciones de B1 / B1u-e / flujo y listas del
    país, sobre la base ctx.db_anon ya creada (la usan anonimizar y sintetizar)."""
    db = ctx.db_anon
    esquemas = ", ".join(f"'{e}'" for e in ctx.perfil["esquemas"])
    comun.psql_anon(db, f"""
        create extension if not exists anon;
        alter database {db} set anon.salt = '{SAL}';
        do $$ declare r record; begin
          for r in select n.nspname, c.relname from pg_class c join pg_namespace n on n.oid = c.relnamespace
                   where c.relkind = 'r' and n.nspname in ({esquemas}) loop
            execute format('alter table %I.%I owner to enmascarador', r.nspname, r.relname); end loop;
          for r in select n.nspname, c.relname, k.conname from pg_constraint k join pg_class c on c.oid = k.conrelid
                   join pg_namespace n on n.oid = c.relnamespace where k.contype = 'f' and n.nspname in ({esquemas}) loop
            execute format('alter table %I.%I alter constraint %I deferrable', r.nspname, r.relname, r.conname); end loop;
        end $$;
        select anon.init();
        grant usage on schema anon to enmascarador;
        grant select on all tables in schema anon to enmascarador;""" +
        "".join(f"\ngrant usage on schema {e} to enmascarador;" for e in ctx.perfil["esquemas"]))
    comun.psql_anon(db, (comun.RAIZ / "pruebas/salud/B1-anon/masc.sql").read_text())
    comun.psql_anon(db, "set check_function_bodies = off;\n" +   # masc_es.paciente_consulta nombra public.consulta
                    (comun.RAIZ / "pruebas/espanol/B1-anon/masc_es.sql").read_text())
    comun.psql_anon(db, (comun.PROTO / "pasos/flujo.sql").read_text())
    pais = ctx.perfil["pais"]
    b1 = comun.modulo("pruebas/espanol/B1-anon/b1_anon_es.py")
    if pais in ("uy", "es"):
        listas = b1.listas(pais)
    else:
        from faker import Faker
        from faker.providers.person.en_US import Provider as P
        f = Faker("en_US")
        f.seed_instance(1)
        mujer, hombre = list(P.first_names_female), list(P.first_names_male)
        amb = [x for x in mujer if x in set(hombre)]
        listas = {"nombre_f": [x for x in mujer if x not in amb], "nombre_m": [x for x in hombre if x not in amb],
                  "nombre_x": amb, "apellido": list(P.last_names), "calle": [f.street_name() for _ in range(300)]}
    con = comun.conectar(db, comun.PUERTO_ANON)
    cur = con.cursor()
    for tipo, vals in listas.items():
        cur.executemany("insert into masc_es.lista values (%s, %s, %s, %s, %s) on conflict do nothing",
                        [(pais, tipo, i, v, b1.plano(v)) for i, v in enumerate(dict.fromkeys(vals))])
    con.close()


def numerar_filas(ctx, esquema):
    """Solo para MEDIR (paso 7): numera las filas y guarda una copia original en el esquema verif, que el paso 7
    compara fila a fila con la salida y después BORRA junto con la columna _fila (no queda en la base entregada)."""
    q = ["create schema verif;"]
    for t in esquema["tablas"]:
        q.append(f'alter table {t} add column _fila bigserial; create table verif."{t}" as select * from {t};')
    comun.psql_anon(ctx.db_anon, "\n".join(q))
    return len(esquema["tablas"])


# ------------------------------------------------------------------ relaciones y clave del paciente

def grafo(ctx, esquema):
    rel = [(f["hijo"], f["columna"], f["padre"], f["referencia"]) for f in esquema["fks_declaradas"]]
    for r in comun.leer_csv(ctx.ruta("relaciones_aprobadas.csv")):
        p, c = r["apunta_a"].rsplit(".", 1)
        rel.append((r["tabla"], r["columna"], p, c))
    return sorted(set(rel))


def caminos_al_paciente(ctx, esquema, rel):
    """Para cada tabla, el camino hijo -> padre más corto hasta la clave del paciente: [(tabla, col, padre, ref)]."""
    ancla, clave = ctx.perfil["ancla"]["tabla"], ctx.perfil["ancla"]["clave"]
    caminos = {ancla: []}
    frontera = [ancla]
    while frontera:   # BFS desde la ancla hacia los hijos
        nueva = []
        for padre in frontera:
            for h, c, p, ref in rel:
                if p == padre and h not in caminos and (padre != ancla or ref == clave) and \
                        (padre == ancla or ref in esquema["tablas"][padre]["pk"]):
                    caminos[h] = [(h, c, p, ref)] + caminos[padre]
                    nueva.append(h)
        frontera = nueva
    return caminos


def llenar_mapa(ctx, caminos):
    """Tablas a 2+ saltos del paciente: tabla de mapeo (valor de la primera columna -> paciente), antes de enmascarar."""
    ancla, clave = ctx.perfil["ancla"]["tabla"], ctx.perfil["ancla"]["clave"]
    con = comun.conectar(ctx.db_anon, comun.PUERTO_ANON)
    cur = con.cursor()
    n = {}
    for t, cam in caminos.items():
        if len(cam) < 2:
            continue
        # cam = [(t, c1, P1, r1), (P1, c2, P2, r2), ..., (Pn-1, cn, ancla, clave)]: valor = P1.r1 (= t.c1),
        # paciente = Pn-1.cn
        joins = [f'join {p} x{i + 1} on x{i + 1}."{ref}" = x{i}."{c}"' for i, (h, c, p, ref) in enumerate(cam[1:-1], 1)]
        q = (f"insert into flujo.mapa select distinct '{t}', x1.\"{cam[0][3]}\"::text, "
             f"x{len(cam) - 1}.\"{cam[-1][1]}\"::text from {cam[0][2]} x1 " + " ".join(joins) +
             f" where x{len(cam) - 1}.\"{cam[-1][1]}\" is not null on conflict do nothing")
        cur.execute(q)
        n[t] = cur.rowcount
    con.close()
    return n


def clave_expr(t, caminos, ctx):
    if t not in caminos:
        return None
    cam = caminos[t]
    if not cam:
        return f'"{ctx.perfil["ancla"]["clave"]}"::text'
    if len(cam) == 1:
        return f'"{cam[0][1]}"::text'
    return f"flujo.paciente(''{t}'', \"{cam[0][1]}\"::text)"


# ------------------------------------------------------------------ reglas

def perfil_valores(cur, t, c, tipo):
    cur.execute(f'select count(distinct "{c}"), count("{c}") from {t}')
    distintos, no_nulos = cur.fetchone()
    cur.execute(f'select v from (select distinct "{c}"::text v from {t} where "{c}" is not null) d '
                f"order by md5(v || 'perfil') limit 50")
    vals = [r[0] for r in cur.fetchall()]
    fr = lambda f: sum(map(bool, map(f, vals))) / len(vals) if vals else 0.0  # noqa: E731
    return {"distintos": distintos, "no_nulos": no_nulos,
            "uuid": fr(lambda v: re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", v)),
            "con_arroba": fr(lambda v: "@" in v), "con_digito": fr(lambda v: re.search(r"\d", v)),
            "solo_digitos": fr(lambda v: re.fullmatch(r"[\d\s-]+", v)),
            "fecha_texto": fr(lambda v: re.match(r"\d{4}-\d{2}-\d{2}", v)), "valores": vals}


def regla(ctx, t, c, tipo, ent, pv, clave, gruesa):
    """(función como texto de etiqueta, clase) o (None, motivo)."""
    p = f"''{ctx.perfil['pais']}''"
    pais = ctx.perfil["pais"]
    D = comun.modulo("pruebas/espanol/_bases/datos_pais.py")
    num = tipo in NUMERICOS
    if ent in ("", "NINGUNA", "SALUD", "DEMOGRAFICO", "TEXTO_LIBRE"):
        return None, "queda (dato que se necesita para la utilidad)"
    if ent == "ECONOMICO":
        return (f'anon.noise("{c}", 0.1)', "ruido") if num else (None, "queda (económico no numérico)")
    if ent == "DATE_TIME":
        if tipo in FECHAS or (tipo in ("text", "character varying") and pv["fecha_texto"] >= 0.8):
            if clave:
                return f'flujo.desplazar("{c}", {clave})', "fecha por paciente"
            if tipo in FECHAS:
                return f"anon.dnoise(\"{c}\", ''180 days''::interval)", "fecha con ruido"
        return None, "queda (fecha numérica o sin formato de fecha)"
    if ent == "LOCATION" and pv["no_nulos"] >= GRUPO_LUGAR * pv["distintos"]:
        return None, f"queda (ubicación gruesa: {pv['distintos']} valores, {pv['no_nulos'] // max(pv['distintos'], 1)} filas por valor)"
    if ent != "LOCATION" and pv["distintos"] <= CAT_MAX:
        return None, f"queda (categoría: {pv['distintos']} valores distintos)"
    if num and ent in ("PHONE_NUMBER", "PHONE_EMAIL", "EMAIL_ADDRESS", "DOCUMENTO_IDENTIDAD", "SEGURIDAD_SOCIAL",
                       "US_SSN", "US_DRIVER_LICENSE", "US_PASSPORT", "PERSON"):
        return f'flujo.id_perm("{c}")', "id"   # un número marcado como dato personal: se trata como id
    if ent == "LOCATION":
        if tipo in ("real", "double precision"):
            return f'flujo.redondear("{c}")', "coordenada redondeada"
        if num:
            return f'flujo.centenas("{c}")', "código postal a centenas"
        if pv["solo_digitos"] >= 0.8:
            return f'masc_es.cp("{c}")', "código postal a 2 dígitos"
        if pv["con_digito"] >= 0.5:
            return (f'masc_es.direccion({p}, "{c}")' if pais in ("uy", "es") else "anon.fake_address()"), "dirección"
        if gruesa:
            return f'masc_es.igual("{gruesa}")', f"generalizada a {gruesa}"
        return (f'anon.pseudo_city("{c}")', "ciudad falsa") if pais == "en" else ("VALUE NULL", "sin ubicación gruesa")
    if ent == "PERSON":
        return f'masc_es.nombres({p}, "{c}")', "nombre"
    if ent in ("PHONE_NUMBER", "PHONE_EMAIL", "EMAIL_ADDRESS"):
        if pv["con_arroba"] >= 0.5:
            return f'masc_es.correo({p}, "{c}")', "correo"
        return f'masc_es.telefono("{c}")', "teléfono"
    if ent in ("ID_PERSONA", "PROFESIONAL") or (ent == "OTRO" and pv["con_digito"] >= 0.5):
        if num:
            return f'flujo.id_perm("{c}")', "id"
        if pv["uuid"] >= 0.8:
            return f'masc.uuid_hash("{c}")', "id"
        return f'masc_es.alnum("{c}")', "id"
    if ent == "DOCUMENTO_IDENTIDAD":
        vs = pv["valores"]
        if pais == "uy" and vs and sum(map(D.cedula_valida, vs)) / len(vs) >= 0.5:
            return f'masc_es.cedula("{c}")', "documento"
        if pais == "es" and vs and sum(map(D.dni_nie_valido, vs)) / len(vs) >= 0.5:
            return f'masc_es.dni_nie("{c}")', "documento"
        return f'masc_es.alnum("{c}")', "documento"
    if ent == "SEGURIDAD_SOCIAL":
        vs = pv["valores"]
        if pais == "es" and vs and sum(len(re.sub(r"\D", "", v)) == 12 for v in vs) / len(vs) >= 0.5:
            return f'masc_es.nss("{c}")', "documento"
        return f'masc_es.alnum("{c}")', "documento"
    if ent in ("US_SSN", "US_DRIVER_LICENSE", "US_PASSPORT"):
        return f'masc.mismo_formato("{c}", "{c}")', "documento"
    return None, f"queda (entidad {ent} sin regla)"


DETERMINISTAS = {"id", "documento", "nombre", "correo", "teléfono"}


def generar_reglas(ctx, esquema, rel, caminos):
    aprob = comun.leer_csv(ctx.ruta("catalogo_aprobado.csv"))
    tipos = {(t, c["nombre"]): c["tipo"] for t, i in esquema["tablas"].items() for c in i["columnas"]}
    con = comun.conectar(ctx.db_anon, comun.PUERTO_ANON)
    cur = con.cursor()
    perfiles = {(r["tabla"], r["columna"]): perfil_valores(cur, r["tabla"], r["columna"], r["tipo"]) for r in aprob}
    # ubicación gruesa por tabla: la LOCATION aprobada con más valores distintos sin pasar el límite de categoría
    gruesa = {}
    for r in aprob:
        pv = perfiles[(r["tabla"], r["columna"])]
        if r["entidad"] == "LOCATION" and 1 < pv["distintos"] and pv["no_nulos"] >= GRUPO_LUGAR * pv["distintos"] \
                and r["tipo"] in ("text", "character varying"):
            if pv["distintos"] > gruesa.get(r["tabla"], ("", 0))[1]:
                gruesa[r["tabla"]] = (r["columna"], pv["distintos"])
    reglas = {}
    for r in aprob:
        k = (r["tabla"], r["columna"])
        if r["texto_libre"] == "True":
            reglas[k] = {"funcion": None, "clase": "texto libre (paso aparte)", "entidad": r["entidad"]}
            continue
        f, clase = regla(ctx, *k, r["tipo"], r["entidad"], perfiles[k], clave_expr(k[0], caminos, ctx),
                         gruesa.get(k[0], (None,))[0])
        reglas[k] = {"funcion": f, "clase": clase, "entidad": r["entidad"]}
    # consistencia por relaciones: componentes conexos de columnas unidas por una relación
    padre_de = {}

    def raiz(x):
        while padre_de.get(x, x) != x:
            x = padre_de[x]
        return x
    for h, c, p, ref in rel:
        a, b = raiz((h, c)), raiz((p, ref))
        if a != b:
            padre_de[a] = b
    grupos = {}
    for x in set(tipos):
        grupos.setdefault(raiz(x), []).append(x)
    propagadas = 0
    for miembros in grupos.values():
        if len(miembros) < 2:
            continue
        con_regla = [m for m in miembros if reglas.get(m, {}).get("clase") in DETERMINISTAS]
        if not con_regla:
            continue
        # la del lado referenciado (la raíz del grupo, que es una clave) manda
        modelo = next((m for m in con_regla if m == raiz(m)), con_regla[0])
        plantilla = reglas[modelo]["funcion"].replace(f'"{modelo[1]}"', "{col}")
        for m in miembros:
            if (tipos[m] in NUMERICOS) != (tipos[modelo] in NUMERICOS):
                continue   # relación entre un número y un texto: no se puede usar la misma función
            nueva = plantilla.replace("{col}", f'"{m[1]}"')
            if reglas.get(m, {}).get("funcion") != nueva:
                previa = reglas.get(m, {}).get("funcion")
                reglas[m] = {"funcion": nueva, "clase": reglas[modelo]["clase"], "entidad": reglas.get(m, {}).get("entidad", ""),
                             "propagada_desde": f"{modelo[0]}.{modelo[1]}", "previa": previa}
                propagadas += 1
    con.close()
    return reglas, propagadas, perfiles, gruesa


# ------------------------------------------------------------------ texto libre

def texto_libre(ctx, columnas, caminos, gruesa_ancla):
    det = comun.modulo("pruebas/espanol/AT-texto-libre/detectar.py")
    D = comun.modulo("pruebas/espanol/_bases/datos_pais.py")
    pais = ctx.perfil["pais"]
    con = comun.conectar(ctx.db_anon, comun.PUERTO_ANON)
    cur = con.cursor()
    total, por_tipo = 0, {}
    for t, c in columnas:
        ce = clave_expr(t, caminos, ctx)
        ce = ce.replace("''", "'") if ce else "null"
        cur.execute(f'select ctid::text, "{c}", {ce} from {t} where "{c}" is not null')
        filas = cur.fetchall()
        region = {}
        if gruesa_ancla:
            a, k = ctx.perfil["ancla"]["tabla"], ctx.perfil["ancla"]["clave"]
            cur.execute(f'select "{k}"::text, "{gruesa_ancla}" from {a}')
            region = dict(cur.fetchall())
        pred = det.gliner("es", ctx.base, [{"id": str(i), "texto": x[1]} for i, x in enumerate(filas)])
        nuevos = []
        for (ctid, texto, pac), pr in zip(filas, pred):
            spans = sorted((s for s in pr["spans"] if s["score"] >= 0.3), key=lambda s: (s["inicio"], -s["fin"]))
            elegidos, fin = [], -1
            for s in spans:
                if s["inicio"] >= fin:
                    elegidos.append(s)
                    fin = s["fin"]
            for s in reversed(elegidos):
                tipo, v = s["tipo"], texto[s["inicio"]:s["fin"]]
                if tipo in ("DOCUMENTO", "ID", "TELEFONO", "LUGAR") and re.search(r"\d", v):
                    while s["fin"] < len(texto) and re.match(r"[\d.\-]", texto[s["fin"]]) and \
                            re.match(r"\d", texto[s["fin"] + 1:s["fin"] + 2] or "x"):
                        s["fin"] += 2 if texto[s["fin"]] in ".-" else 1
                    v = texto[s["inicio"]:s["fin"]]
                    if tipo == "LUGAR":
                        tipo = "ID"
                if tipo == "PERSONA":
                    cur.execute("select masc_es.nombres(%s, %s)", (pais, v))
                elif tipo in ("DOCUMENTO", "ID"):
                    if pais == "uy" and D.cedula_valida(v):
                        cur.execute("select masc_es.cedula(%s)", (v,))
                    elif pais == "es" and D.dni_nie_valido(v):
                        cur.execute("select masc_es.dni_nie(%s)", (v,))
                    else:
                        cur.execute("select masc_es.alnum(%s)", (v,))
                elif tipo == "TELEFONO":
                    cur.execute("select masc_es.telefono(%s)", (v,))
                elif tipo == "CORREO":
                    cur.execute("select masc_es.correo(%s, %s)", (pais, v))
                elif tipo == "DIRECCION":
                    cur.execute("select masc_es.direccion(%s, %s)", (pais, v))
                elif tipo == "LUGAR" and pac in region:
                    cur.execute("select %s", (region[pac],))
                elif tipo == "FECHA":
                    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", v.strip())
                    if not m:
                        continue
                    cur.execute("select masc.dias(%s)", (pac or "?",))
                    try:
                        f = datetime.date(int(m[3]), int(m[2]), int(m[1])) + datetime.timedelta(days=cur.fetchone()[0])
                    except ValueError:
                        continue
                    cur.execute("select %s", (f.strftime("%d/%m/%Y"),))
                else:
                    continue
                texto = texto[:s["inicio"]] + cur.fetchone()[0] + texto[s["fin"]:]
                total += 1
                por_tipo[tipo] = por_tipo.get(tipo, 0) + 1
            nuevos.append((texto, ctid))
        cur.executemany(f'update {t} set "{c}" = %s where ctid = %s::tid', nuevos)
    con.close()
    return {"columnas": [f"{t}.{c}" for t, c in columnas], "fragmentos_reemplazados": total, "por_tipo": por_tipo}


# ------------------------------------------------------------------ paso

def ejecutar(ctx, params):
    t0 = time.time()
    esquema = comun.leer_json(ctx.ruta("esquema.json"))
    copiar_e_iniciar(ctx)
    filas_verif = numerar_filas(ctx, esquema)
    t_copia = time.time() - t0
    rel = grafo(ctx, esquema)
    caminos = caminos_al_paciente(ctx, esquema, rel)
    mapa = llenar_mapa(ctx, caminos)
    reglas, propagadas, perfiles, gruesa = generar_reglas(ctx, esquema, rel, caminos)
    aprob = comun.leer_csv(ctx.ruta("catalogo_aprobado.csv"))
    ancla = ctx.perfil["ancla"]["tabla"]
    gruesa_ancla = gruesa.get(ancla, (None,))[0]
    t1 = time.time()
    tl = [(r["tabla"], r["columna"]) for r in aprob if r["texto_libre"] == "True"]
    res_tl = texto_libre(ctx, tl, caminos, gruesa_ancla) if tl else {"columnas": []}
    t_texto = time.time() - t1
    etiquetas = []
    for (t, c), r in reglas.items():
        if r["funcion"]:
            regla_txt = "MASKED WITH VALUE NULL" if r["funcion"] == "VALUE NULL" else f"MASKED WITH FUNCTION {r['funcion']}"
            etiquetas.append(f"SECURITY LABEL FOR anon ON COLUMN {t}.\"{c}\" IS '{regla_txt}';")
    comun.psql_anon(ctx.db_anon, "\n".join(etiquetas))
    t2 = time.time()
    try:
        comun.psql_anon(ctx.db_anon, "set role enmascarador; select anon.anonymize_database();")
        estado = "ok"
    except RuntimeError as e:
        estado = "error: " + str(e).strip().splitlines()[-1][:300]
    t_masc = time.time() - t2
    fk_validas = int(comun.psql_anon(ctx.db_anon, "select count(*) from pg_constraint where contype = 'f' and convalidated"))
    filas = [{"tabla": t, "columna": c, "entidad": r["entidad"], "clase": r["clase"],
              "regla": (r["funcion"] or "").replace("''", "'"), "propagada_desde": r.get("propagada_desde", ""),
              "distintos": perfiles.get((t, c), {}).get("distintos", "")}
             for (t, c), r in sorted(reglas.items())]
    comun.escribir_csv(ctx.ruta("reglas.csv"), filas, list(filas[0]) if filas else ["tabla"])
    clases = {}
    for f in filas:
        clases[f["clase"]] = clases.get(f["clase"], 0) + 1
    res = {"base_destino": ctx.db_anon, "enmascarado": estado, "columnas_aprobadas": len(aprob),
           "columnas_con_regla": sum(1 for f in filas if f["regla"]), "por_clase": clases,
           "reglas_propagadas_por_relaciones": propagadas,
           "tablas_con_camino_al_paciente": len(caminos), "tablas_por_tabla_de_mapeo": mapa,
           "texto_libre": res_tl, "fk_validas": fk_validas,
           "segundos": {"copia": round(t_copia, 1), "texto_libre": round(t_texto, 1), "enmascarar": round(t_masc, 1),
                        "total": round(time.time() - t0, 1)}}
    comun.escribir_json(ctx.ruta("anonimizar.json"), res)
    if estado != "ok":
        raise RuntimeError(f"la anonimización falló: {estado}")
    return res
