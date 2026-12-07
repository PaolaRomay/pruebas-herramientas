"""Genera la base de una clínica con datos inventados en español, con formatos de Uruguay o de España.

Uso:
    .venv/bin/python pruebas/espanol/_bases/generar_clinica.py --pais uy [--pacientes 2000] [--semilla 42]
    .venv/bin/python pruebas/espanol/_bases/generar_clinica.py --pais es

Crea (o recrea) la base `clinica_<pais>` en pagila-db (puerto 55432) y escribe la verdad:
- verdad/<pais>/verdad_columnas.csv     qué columna es sensible y por qué (mismo formato que data/columnas_sensibles_*)
- verdad/<pais>/verdad_relaciones.csv   relaciones declaradas y no declaradas
- verdad/<pais>/manifiesto.json         semilla, tamaños, versiones, chequeos de formato
- salidas_grandes/<pais>/verdad_texto.jsonl  datos personales sembrados en el texto libre, con su posición
  (queda fuera del repo: es grande; se regenera con la semilla)

Todo es inventado. Los documentos tienen dígito o letra de control válidos.
"""

import argparse
import csv
import io
import json
import random
import sys
import time
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path

import faker
import psycopg2

sys.path.insert(0, str(Path(__file__).parent))
import datos_pais as D  # noqa: E402

AQUI = Path(__file__).parent


def conectar(base):
    return psycopg2.connect(host="127.0.0.1", port=55432, user="postgres", password="postgres", dbname=base)


def sin_tildes(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def elegir_pesado(r, dic):
    claves = list(dic)
    return r.choices(claves, weights=[dic[k][0] for k in claves])[0]


# ------------------------------------------------------------------ texto libre con datos sembrados

class Texto:
    """Arma un texto y registra la posición de cada dato personal que se le agrega."""

    def __init__(self):
        self.partes, self.spans, self.largo = [], [], 0

    def t(self, s):
        self.partes.append(s)
        self.largo += len(s)
        return self

    def d(self, valor, tipo):
        self.spans.append({"inicio": self.largo, "fin": self.largo + len(valor), "tipo": tipo, "valor": valor})
        return self.t(valor)

    def texto(self):
        return "".join(self.partes)


# ------------------------------------------------------------------ generador

class Generador:
    def __init__(self, pais, n_pacientes, semilla):
        self.pais, self.n, self.r = pais, n_pacientes, random.Random(semilla)
        loc = "es_AR" if pais == "uy" else "es_ES"
        self.f = faker.Faker(loc)
        self.f.seed_instance(semilla)
        self.tablas = {}

    # --- piezas
    def persona(self, sexo=None):
        r = self.r
        sexo = sexo or r.choice("FM")
        if self.pais == "uy":
            nombre = r.choice(D.NOMBRES_UY_F if sexo == "F" else D.NOMBRES_UY_M)
            if r.random() < 0.35:
                nombre += " " + r.choice(D.NOMBRES_UY_F if sexo == "F" else D.NOMBRES_UY_M)
            ap1, ap2 = r.choice(D.APELLIDOS_UY), r.choice(D.APELLIDOS_UY)
        else:
            nombre = self.f.first_name_female() if sexo == "F" else self.f.first_name_male()
            ap1, ap2 = self.f.last_name(), self.f.last_name()
        return sexo, nombre, ap1, ap2

    def telefono(self, movil=True):
        r = self.r
        if self.pais == "uy":
            if movil:
                n = f"09{r.randint(1, 9)}{r.randint(0, 999999):06d}"
                return r.choice([f"{n[:3]} {n[3:6]} {n[6:]}", n, f"+598 {n[1:3]} {n[3:6]} {n[6:]}"])
            n = f"{r.choice('24')}{r.randint(0, 9999999):07d}"
            return r.choice([f"{n[:4]} {n[4:]}", n])
        if movil:
            n = f"{r.choice('67')}{r.randint(0, 99999999):08d}"
        else:
            n = f"9{r.randint(10, 88)}{r.randint(0, 999999):06d}"
        return r.choice([f"{n[:3]} {n[3:6]} {n[6:]}", n, f"+34 {n[:3]} {n[3:5]} {n[5:7]} {n[7:]}"])

    def correo(self, nombre, ap):
        r = self.r
        base = sin_tildes(f"{nombre.split()[0]}.{ap}".lower()).replace(" ", "")
        if r.random() < 0.4:
            base += str(r.randint(1, 99))
        return f"{base}@{r.choice(D.DOMINIOS_UY if self.pais == 'uy' else D.DOMINIOS_ES)}"

    def direccion(self):
        """Devuelve (dirección, localidad, departamento/provincia, código postal, extra)."""
        r = self.r
        if self.pais == "uy":
            dep = elegir_pesado(r, D.DEPARTAMENTOS_UY)
            _, locs, pre = D.DEPARTAMENTOS_UY[dep]
            loc = r.choice(locs)
            dirc = f"{r.choice(D.CALLES_UY)} {r.randint(100, 4999)}"
            if r.random() < 0.4:
                dirc += f" apto. {r.randint(1, 12)}{r.randint(0, 9):02d}"
            if r.random() < 0.2:
                dirc += f" esq. {r.choice(D.CALLES_UY)}"
            barrio = r.choice(D.BARRIOS_MVD) if dep == "Montevideo" else None
            return dirc, (f"{loc} ({barrio})" if barrio else loc), dep, f"{pre}{r.randint(0, 999):03d}", None
        prov = elegir_pesado(r, D.PROVINCIAS_ES)
        _, ciudades, cod, ca, cip = D.PROVINCIAS_ES[prov]
        dirc = f"{r.choice(D.CALLES_ES)}, {r.randint(1, 180)}"
        if r.random() < 0.6:
            dirc += f", {r.randint(1, 9)}º {r.choice('ABCDI')}"
        return dirc, r.choice(ciudades), prov, f"{cod}{r.randint(0, 999):03d}", (cod, ca, cip)

    # --- tablas
    def generar(self):
        r = self.r
        uy = self.pais == "uy"
        # prestadores
        prest = D.PRESTADORES_UY if uy else D.PRESTADORES_ES
        pesos_prest = D.PESOS_PRESTADOR_UY if uy else D.PESOS_PRESTADOR_ES
        self.tablas["prestador"] = [{"cod_prestador": c, "nombre": n, "tipo": t} for c, n, t in prest]
        self.tablas["cie10"] = [{"codigo": c, "descripcion": d} for c, d in D.CIE10]

        # centros
        centros = []
        for i in range(1, 31):
            dirc, loc, reg, cp, _ = self.direccion()
            plantilla = r.choice(D.CENTROS_UY if uy else D.CENTROS_ES)
            nombre = plantilla.format(loc=loc.split(" (")[0], n=r.choice(D.APELLIDOS_UY if uy else
                                                                          ["San Rafael", "La Paz", "Quirón",
                                                                           "Santa Elena", "Los Olmos"]),
                                      b=(loc.split("(")[-1].rstrip(")") if "(" in loc else loc))
            fila = {"id_centro": i, "nombre": f"{nombre} {i}" if any(c["nombre"] == nombre for c in centros)
                    else nombre, "direccion": dirc, "localidad": loc.split(" (")[0],
                    ("departamento" if uy else "provincia"): reg, "telefono": self.telefono(movil=False)}
            centros.append(fila)
        self.tablas["centro"] = centros

        # profesionales
        profs = []
        for i in range(1, 121):
            sexo, nom, ap1, ap2 = self.persona()
            fila = {"id_profesional": i, "nombre": nom, "apellidos": f"{ap1} {ap2}",
                    "especialidad": r.choice(D.ESPECIALIDADES), "telefono": self.telefono(),
                    "id_centro": r.randint(1, len(centros)), "_sexo": sexo}
            if uy:
                fila["nro_registro_msp"] = str(r.randint(10000, 99999))
            else:
                prov = elegir_pesado(r, D.PROVINCIAS_ES)
                fila["nro_colegiado"] = f"{D.PROVINCIAS_ES[prov][2]}{r.randint(10000, 99999)}"
            profs.append(fila)
        self.tablas["profesional"] = profs

        # pacientes
        pacs, contactos = [], []
        hoy = date(2026, 11, 30)
        for i in range(1, self.n + 1):
            sexo, nom, ap1, ap2 = self.persona()
            nac = hoy - timedelta(days=r.randint(0, 92 * 365))
            dirc, loc, reg, cp, extra = self.direccion()
            prest_c = r.choices([p[0] for p in prest], weights=pesos_prest)[0]
            fila = {"id_paciente": i, "nombre": nom, "primer_apellido": ap1, "segundo_apellido": ap2,
                    "fecha_nacimiento": nac, "sexo": sexo, "telefono": self.telefono() if r.random() < 0.95 else None,
                    "correo": self.correo(nom, ap1) if r.random() < 0.75 else None, "direccion": dirc,
                    "localidad": loc, "cod_prestador": prest_c,
                    "estado_civil": r.choice(["soltero/a", "casado/a", "divorciado/a", "viudo/a", "unión libre"])}
            if uy:
                canon, escrita = D.cedula(r)
                fila.update({"cedula": escrita, "credencial_civica": D.credencial_civica(r) if nac.year < 2008
                             else None, "nro_afiliado": str(r.randint(100000, 9999999)),
                             "departamento": reg, "codigo_postal": cp,
                             "nacionalidad": "uruguaya" if r.random() < 0.93 else r.choice(
                                 ["argentina", "brasileña", "venezolana", "cubana"])})
                fila["_doc_canon"] = canon
            else:
                extranjero = r.random() < 0.12
                doc = D.nie(r) if extranjero else D.dni(r)
                cod, ca, cip = extra
                fila.update({"dni_nie": doc, "tipo_documento": "NIE" if extranjero else "DNI",
                             "nss": D.nss(r, cod) if nac.year < 2010 or r.random() < 0.3 else None,
                             "cip": f"{cip}{r.randint(0, 9_999_999_999):010d}" if prest_c == "SNS" else None,
                             "provincia": reg, "comunidad_autonoma": ca, "codigo_postal": cp,
                             "nacionalidad": "española" if not extranjero else r.choice(
                                 ["marroquí", "rumana", "colombiana", "ecuatoriana", "venezolana"])})
                fila["_doc_canon"] = doc
            fila["_edad"] = (hoy - nac).days // 365
            pacs.append(fila)
            # contacto de emergencia (familiar: tercero con datos personales)
            if r.random() < 0.7:
                s2, n2, a21, a22 = self.persona()
                c = {"id_contacto": len(contactos) + 1, "paciente_id": i,
                     "nombre_completo": f"{n2} {a21 if r.random() < 0.6 else ap1} {a22}",
                     "parentesco": r.choice(D.PARENTESCOS[s2]), "telefono": self.telefono(),
                     "documento": (D.cedula(r)[1] if uy else D.dni(r)) if r.random() < 0.5 else None}
                contactos.append(c)
        self.tablas["paciente"] = pacs
        self.tablas["contacto_emergencia"] = contactos

        # consultas, diagnósticos, recetas, laboratorio
        consultas, diags, recetas, labs, spans = [], [], [], [], []
        cod_por_med = {}
        for med, (_, _, cods) in D.MEDICAMENTOS.items():
            for c in cods:
                cod_por_med.setdefault(c, []).append(med)
        contacto_de = {c["paciente_id"]: c for c in contactos}
        for p in pacs:
            # cada paciente tiene 1 o 2 problemas crónicos que se repiten
            posibles = D.codigos_posibles(p["sexo"], p["_edad"])
            cronicos = r.sample(posibles, k=r.choice([1, 1, 2]))
            for _ in range(max(1, int(r.expovariate(1 / 4.5)))):
                cid = len(consultas) + 1
                prof = r.choice(profs)
                fecha = datetime(2023, 1, 1) + timedelta(days=r.randint(0, 1430), hours=r.randint(8, 19),
                                                         minutes=r.choice([0, 15, 30, 45]))
                cod_dx = r.choice(cronicos) if r.random() < 0.6 else r.choice(posibles)
                motivo = r.choice(D.MOTIVOS)
                obs, sp = self.observacion(p, prof, contacto_de.get(p["id_paciente"]), fecha, cod_dx)
                consultas.append({"id_consulta": cid, "paciente_id": p["id_paciente"],
                                  "cod_profesional": prof["id_profesional"], "centro": prof["id_centro"],
                                  "fecha_hora": fecha, "motivo": motivo, "observaciones": obs})
                if sp:
                    spans.append({"tabla": "consulta", "columna": "observaciones", "id": cid, "spans": sp})
                else:
                    spans.append({"tabla": "consulta", "columna": "observaciones", "id": cid, "spans": []})
                diags.append({"id_diagnostico": len(diags) + 1, "consulta_id": cid, "codigo_cie10": cod_dx,
                              "principal": True})
                if r.random() < 0.3:
                    diags.append({"id_diagnostico": len(diags) + 1, "consulta_id": cid,
                                  "codigo_cie10": r.choice(posibles), "principal": False})
                if cod_dx in cod_por_med and r.random() < 0.8:
                    med = r.choice(cod_por_med[cod_dx])
                    dosis, frec, _ = D.MEDICAMENTOS[med]
                    ini = fecha.date()
                    recetas.append({"id_receta": len(recetas) + 1, "id_consulta": cid, "medicamento": med,
                                    "dosis": dosis, "frecuencia": frec, "fecha_inicio": ini,
                                    "fecha_fin": ini + timedelta(days=r.choice([7, 30, 90, 180]))})
                if r.random() < 0.45:
                    for prueba, unidad, media, desv, cod in r.sample(D.PRUEBAS_LAB, k=r.randint(1, 4)):
                        labs.append({"id_resultado": len(labs) + 1, "consulta": cid, "prueba": prueba,
                                     "codigo_prueba": cod, "valor": round(max(0.1, r.gauss(media, desv)), 2),
                                     "unidad": unidad, "fecha": (fecha + timedelta(days=r.randint(0, 5))).date()})
        self.tablas.update({"consulta": consultas, "diagnostico": diags, "receta": recetas, "resultado_lab": labs})
        self.spans = spans

    def observacion(self, p, prof, contacto, fecha, cod_dx):
        """Texto libre de la consulta. ~55 % lleva datos personales; el resto, solo contenido clínico."""
        r, uy = self.r, self.pais == "uy"
        dx = dict(D.CIE10)[cod_dx].lower()
        t = Texto()
        if r.random() >= 0.55:
            t.t(r.choice([
                f"Paciente estable. Se ajusta tratamiento por {dx}. Control en {r.choice([15, 30, 60, 90])} días.",
                f"Refiere mejoría parcial. Diagnóstico: {dx}. Se solicitan estudios (código {r.choice(D.PRUEBAS_LAB)[4]}).",
                f"Sin cambios respecto a la consulta anterior. Continúa con la medicación indicada.",
                f"Se explica plan terapéutico. Presión arterial {r.randint(105, 165)}/{r.randint(60, 100)} mmHg, "
                f"peso {r.randint(45, 110)} kg.",
            ]))
            return t.texto(), []
        nombre = f"{p['nombre']} {p['primer_apellido']}"
        edad = p["_edad"]
        verbo = "Concurre" if uy else "Acude"
        doc_lbl = "CI" if uy else p.get("tipo_documento", "DNI")
        doc = p["cedula"] if uy else p["dni_nie"]
        estilo = r.randint(1, 6)
        if estilo == 1:
            t.t("Paciente ").d(nombre, "NOMBRE_PACIENTE").t(f", {doc_lbl} ").d(doc, "DOCUMENTO") \
             .t(f", de {edad} años. {verbo} por {dx}.")
        elif estilo == 2:
            t.t(f"{verbo} ").d(nombre, "NOMBRE_PACIENTE").t(" acompañad" + ("a" if p["sexo"] == "F" else "o") + " de su ")
            if contacto:
                t.t(contacto["parentesco"] + " ").d(contacto["nombre_completo"].split()[0], "NOMBRE_TERCERO")
            else:
                t.t("familiar")
            t.t(f". Se indica control. Teléfono de contacto: ").d(p["telefono"] or self.telefono(), "TELEFONO").t(".")
        elif estilo == 3:
            t.t("Se comunica con " + ("la" if p["sexo"] == "F" else "el") + " paciente al ").d(p["telefono"] or self.telefono(), "TELEFONO") \
             .t(" para informar resultados. Domicilio: ").d(p["direccion"], "DIRECCION").t(", ") \
             .d(p["localidad"].split(" (")[0], "LOCALIDAD").t(".")
        elif estilo == 4:
            t.t(("Derivada" if p["sexo"] == "F" else "Derivado") + (" por la Dra. " if prof["_sexo"] == "F" else " por el Dr. ")).d(f"{prof['nombre'].split()[0]} {prof['apellidos'].split()[0]}",
                                                   "NOMBRE_PROFESIONAL") \
             .t(f" el ").d(fecha.strftime("%d/%m/%Y"), "FECHA").t(f". Antecedentes de {dx}.")
        elif estilo == 5:
            t.t("La paciente " if p["sexo"] == "F" else "El paciente ").d(nombre, "NOMBRE_PACIENTE") \
             .t(" solicita certificado. Envía el informe a ").d(p["correo"] or self.correo(p["nombre"],
                                                                p["primer_apellido"]), "CORREO").t(".")
        else:
            t.t(("Nacida" if p["sexo"] == "F" else "Nacido") + " el ").d(p["fecha_nacimiento"].strftime("%d/%m/%Y"), "FECHA_NACIMIENTO") \
             .t(f". {verbo} con su ")
            if contacto:
                t.t(contacto["parentesco"] + ", ").d(contacto["nombre_completo"], "NOMBRE_TERCERO")
                if contacto["documento"]:
                    t.t(f" ({doc_lbl.replace('NIE', 'DNI')} ").d(contacto["documento"], "DOCUMENTO").t(")")
            else:
                t.t("cuidador/a")
            t.t(f". Motivo: {dx}.")
        return t.texto(), t.spans


# ------------------------------------------------------------------ esquema, carga y verdad

def esquema(pais):
    uy = pais == "uy"
    reg = "departamento" if uy else "provincia"
    paciente_doc = ("cedula text not null unique, credencial_civica text, nro_afiliado text,"
                    if uy else "dni_nie text not null unique, tipo_documento text, nss text, cip text,")
    paciente_geo = (f"{reg} text, codigo_postal text," if uy
                    else f"{reg} text, comunidad_autonoma text, codigo_postal text,")
    prof_reg = "nro_registro_msp text," if uy else "nro_colegiado text,"
    return f"""
create table prestador (cod_prestador text primary key, nombre text not null, tipo text);
create table cie10 (codigo text primary key, descripcion text not null);
create table centro (id_centro int primary key, nombre text not null, direccion text, localidad text,
                     {reg} text, telefono text);
create table profesional (id_profesional int primary key, nombre text, apellidos text, {prof_reg}
                          especialidad text, telefono text, id_centro int references centro(id_centro));
create table paciente (id_paciente int primary key, nombre text, primer_apellido text, segundo_apellido text,
                       {paciente_doc} fecha_nacimiento date, sexo char(1), telefono text, correo text,
                       direccion text, localidad text, {paciente_geo} nacionalidad text, estado_civil text,
                       cod_prestador text);  -- cod_prestador -> prestador: NO declarada
create table contacto_emergencia (id_contacto int primary key,
                                  paciente_id int references paciente(id_paciente),
                                  nombre_completo text, parentesco text, telefono text, documento text);
create table consulta (id_consulta int primary key, paciente_id int, cod_profesional int, centro int,
                       fecha_hora timestamp, motivo text, observaciones text);  -- las tres: NO declaradas
create table diagnostico (id_diagnostico int primary key, consulta_id int references consulta(id_consulta),
                          codigo_cie10 text, principal boolean);  -- codigo_cie10 -> cie10: NO declarada
create table receta (id_receta int primary key, id_consulta int references consulta(id_consulta),
                     medicamento text, dosis text, frecuencia text, fecha_inicio date, fecha_fin date);
create table resultado_lab (id_resultado int primary key, consulta int, prueba text, codigo_prueba text,
                            valor numeric, unidad text, fecha date);  -- consulta: NO declarada
"""


RELACIONES = [   # tabla, columna, tabla padre, columna padre, declarada
    ("profesional", "id_centro", "centro", "id_centro", "si"),
    ("contacto_emergencia", "paciente_id", "paciente", "id_paciente", "si"),
    ("diagnostico", "consulta_id", "consulta", "id_consulta", "si"),
    ("receta", "id_consulta", "consulta", "id_consulta", "si"),
    ("paciente", "cod_prestador", "prestador", "cod_prestador", "no"),
    ("consulta", "paciente_id", "paciente", "id_paciente", "no"),
    ("consulta", "cod_profesional", "profesional", "id_profesional", "no"),
    ("consulta", "centro", "centro", "id_centro", "no"),
    ("diagnostico", "codigo_cie10", "cie10", "codigo", "no"),
    ("resultado_lab", "consulta", "consulta", "id_consulta", "no"),
]


def verdad_columnas(pais):
    """tabla, columna, sensible, categoria, comentario, entidad_esperada, esquema, regla, fuente."""
    uy = pais == "uy"
    ley = "Ley 18.331" if uy else "RGPD"
    salud = "Ley 18.331 art. 4 E (dato sensible: salud)" if uy else "RGPD art. 9 (categoría especial: salud)"
    ident = "Ley 18.331 art. 4 D (dato personal)" if uy else "RGPD art. 4.1 (dato personal)"
    reg = "departamento" if uy else "provincia"
    filas = [
        # tabla, columna, sensible, categoría, entidad esperada, fuente, comentario
        ("prestador", "cod_prestador", "no", "catalogo", "", "", "catálogo de prestadores"),
        ("prestador", "nombre", "no", "catalogo", "", "", ""),
        ("prestador", "tipo", "no", "catalogo", "", "", ""),
        ("cie10", "codigo", "no", "catalogo", "", "", "catálogo de diagnósticos"),
        ("cie10", "descripcion", "no", "catalogo", "", "", ""),
        ("centro", "id_centro", "no", "tecnico", "", "", ""),
        ("centro", "nombre", "no", "catalogo", "", "", "nombre de una institución, no de una persona"),
        ("centro", "direccion", "no", "catalogo", "", "", "señuelo: dirección de una institución"),
        ("centro", "localidad", "no", "catalogo", "", "", ""),
        ("centro", reg, "no", "catalogo", "", "", ""),
        ("centro", "telefono", "no", "catalogo", "", "", "señuelo: teléfono de una institución"),
        ("profesional", "id_profesional", "si", "ident_opaco", "", ident, "vincula al profesional"),
        ("profesional", "nombre", "si", "ident_profesional", "PERSON", ident, ""),
        ("profesional", "apellidos", "si", "ident_profesional", "PERSON", ident, ""),
        ("profesional", "nro_registro_msp" if uy else "nro_colegiado", "si", "ident_profesional", "", ident,
         "registro profesional público, pero identifica"),
        ("profesional", "especialidad", "no", "catalogo", "", "", ""),
        ("profesional", "telefono", "si", "ident_profesional", "PHONE_NUMBER", ident, ""),
        ("profesional", "id_centro", "no", "tecnico", "", "", ""),
        ("paciente", "id_paciente", "si", "ident_opaco", "", ident, ""),
        ("paciente", "nombre", "si", "ident_directo", "PERSON", ident, ""),
        ("paciente", "primer_apellido", "si", "ident_directo", "PERSON", ident, ""),
        ("paciente", "segundo_apellido", "si", "ident_directo", "PERSON", ident, ""),
        ("paciente", "fecha_nacimiento", "si", "cuasi", "DATE_TIME", ident, ""),
        ("paciente", "sexo", "si", "cuasi", "", ident, ""),
        ("paciente", "telefono", "si", "ident_directo", "PHONE_NUMBER", ident, ""),
        ("paciente", "correo", "si", "ident_directo", "EMAIL_ADDRESS", ident, ""),
        ("paciente", "direccion", "si", "ident_directo", "LOCATION", ident, ""),
        ("paciente", "localidad", "si", "cuasi", "LOCATION", ident, ""),
        ("paciente", reg, "si", "cuasi", "LOCATION", ident, ""),
        ("paciente", "codigo_postal", "si", "cuasi", "", ident, ""),
        ("paciente", "nacionalidad", "si", "cuasi", "NRP", ident, "origen nacional"),
        ("paciente", "estado_civil", "si", "cuasi", "", ident, ""),
        ("paciente", "cod_prestador", "si", "cuasi", "", ident, "prestador o aseguradora"),
        ("contacto_emergencia", "id_contacto", "no", "tecnico", "", "", ""),
        ("contacto_emergencia", "paciente_id", "si", "ident_opaco", "", ident, ""),
        ("contacto_emergencia", "nombre_completo", "si", "ident_directo", "PERSON", ident, "tercero (familiar)"),
        ("contacto_emergencia", "parentesco", "si", "cuasi", "", ident, ""),
        ("contacto_emergencia", "telefono", "si", "ident_directo", "PHONE_NUMBER", ident, "tercero"),
        ("contacto_emergencia", "documento", "si", "ident_directo", "UY_CEDULA" if uy else "ES_NIF", ident,
         "tercero"),
        ("consulta", "id_consulta", "no", "tecnico", "", "", ""),
        ("consulta", "paciente_id", "si", "ident_opaco", "", ident, ""),
        ("consulta", "cod_profesional", "si", "ident_opaco", "", ident, ""),
        ("consulta", "centro", "no", "tecnico", "", "", ""),
        ("consulta", "fecha_hora", "si", "cuasi", "DATE_TIME", ident, ""),
        ("consulta", "motivo", "si", "sensible", "", salud, "dato de salud"),
        ("consulta", "observaciones", "si", "sensible", "PERSON", salud,
         "texto libre: dato de salud y datos personales sembrados"),
        ("diagnostico", "id_diagnostico", "no", "tecnico", "", "", ""),
        ("diagnostico", "consulta_id", "no", "tecnico", "", "", ""),
        ("diagnostico", "codigo_cie10", "si", "sensible", "", salud, ""),
        ("diagnostico", "principal", "no", "tecnico", "", "", ""),
        ("receta", "id_receta", "no", "tecnico", "", "", ""),
        ("receta", "id_consulta", "no", "tecnico", "", "", ""),
        ("receta", "medicamento", "si", "sensible", "", salud, "revela el diagnóstico"),
        ("receta", "dosis", "si", "sensible", "", salud, ""),
        ("receta", "frecuencia", "si", "sensible", "", salud, ""),
        ("receta", "fecha_inicio", "si", "cuasi", "DATE_TIME", ident, ""),
        ("receta", "fecha_fin", "si", "cuasi", "DATE_TIME", ident, ""),
        ("resultado_lab", "id_resultado", "no", "tecnico", "", "", ""),
        ("resultado_lab", "consulta", "no", "tecnico", "", "", ""),
        ("resultado_lab", "prueba", "si", "sensible", "", salud, ""),
        ("resultado_lab", "codigo_prueba", "no", "catalogo", "", "", "señuelo: código con números"),
        ("resultado_lab", "valor", "si", "sensible", "", salud, ""),
        ("resultado_lab", "unidad", "no", "catalogo", "", "", ""),
        ("resultado_lab", "fecha", "si", "cuasi", "DATE_TIME", ident, ""),
    ]
    if uy:
        filas += [
            ("paciente", "cedula", "si", "ident_directo", "UY_CEDULA", ident, "documento nacional"),
            ("paciente", "credencial_civica", "si", "ident_directo", "", ident, "documento electoral"),
            ("paciente", "nro_afiliado", "si", "ident_registro", "", ident, "número en el prestador"),
        ]
    else:
        filas += [
            ("paciente", "dni_nie", "si", "ident_directo", "ES_NIF", ident, "DNI o NIE"),
            ("paciente", "tipo_documento", "si", "cuasi", "", ident, "DNI/NIE revela extranjería"),
            ("paciente", "nss", "si", "ident_directo", "", ident, "número de la Seguridad Social"),
            ("paciente", "cip", "si", "ident_registro", "", ident, "código de la tarjeta sanitaria"),
            ("paciente", "comunidad_autonoma", "si", "cuasi", "LOCATION", ident, ""),
        ]
    return [{"tabla": t, "columna": c, "sensible": s, "categoria": cat, "comentario": com, "entidad_esperada": ent,
             "esquema": "public", "regla": "generador", "fuente": fu or ley} for t, c, s, cat, ent, fu, com in filas]


def cargar(pais, tablas):
    base = f"clinica_{pais}"
    c = conectar("postgres")
    c.autocommit = True
    with c.cursor() as cur:
        cur.execute(f"drop database if exists {base}")
        cur.execute(f"create database {base} template template0 encoding 'UTF8' locale 'C'")
    c.close()
    c = conectar(base)
    with c, c.cursor() as cur:
        cur.execute(esquema(pais))
        orden = ["prestador", "cie10", "centro", "profesional", "paciente", "contacto_emergencia", "consulta",
                 "diagnostico", "receta", "resultado_lab"]
        for t in orden:
            filas = tablas[t]
            cols = [k for k in filas[0] if not k.startswith("_")]
            buf = io.StringIO()
            w = csv.writer(buf)
            for f in filas:
                w.writerow(["" if f.get(k) is None else f[k] for k in cols])
            buf.seek(0)
            cur.copy_expert(f"copy {t} ({','.join(cols)}) from stdin with csv null ''", buf)
        cur.execute("analyze")
    c.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pais", choices=["uy", "es"], required=True)
    ap.add_argument("--pacientes", type=int, default=2000)
    ap.add_argument("--semilla", type=int, default=42)
    a = ap.parse_args()
    t0 = time.time()
    g = Generador(a.pais, a.pacientes, a.semilla)
    g.generar()
    t_gen = time.time() - t0
    cargar(a.pais, g.tablas)
    t_carga = time.time() - t0 - t_gen

    dv = AQUI / "verdad" / a.pais
    dv.mkdir(parents=True, exist_ok=True)
    vc = verdad_columnas(a.pais)
    with open(dv / "verdad_columnas.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(vc[0]))
        w.writeheader()
        w.writerows(vc)
    with open(dv / "verdad_relaciones.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tabla", "columna", "apunta_a", "declarada"])
        for t, col, tp, cp, d in RELACIONES:
            w.writerow([t, col, f"{tp}.{cp}", d])
    dg = AQUI / "salidas_grandes" / a.pais
    dg.mkdir(parents=True, exist_ok=True)
    with open(dg / "verdad_texto.jsonl", "w") as f:
        for s in g.spans:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")

    # chequeos: documentos válidos y cobertura de la verdad
    pacs = g.tablas["paciente"]
    if a.pais == "uy":
        validos = sum(D.cedula_valida(p["cedula"]) for p in pacs)
    else:
        validos = sum(D.dni_nie_valido(p["dni_nie"]) for p in pacs)
    tipos = {}
    for s in g.spans:
        for sp in s["spans"]:
            tipos[sp["tipo"]] = tipos.get(sp["tipo"], 0) + 1
    con = conectar(f"clinica_{a.pais}")
    with con.cursor() as cur:
        cur.execute("select table_name, column_name from information_schema.columns where table_schema='public'")
        cols_bd = {(t, c) for t, c in cur.fetchall()}
        conteos = {}
        for t in g.tablas:
            cur.execute(f"select count(*) from {t}")
            conteos[t] = cur.fetchone()[0]
    con.close()
    cols_verdad = {(v["tabla"], v["columna"]) for v in vc}
    man = {
        "pais": a.pais, "base": f"clinica_{a.pais}", "semilla": a.semilla, "pacientes": a.pacientes,
        "faker": faker.VERSION, "locale_faker": "es_AR" if a.pais == "uy" else "es_ES",
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "filas": conteos, "filas_total": sum(conteos.values()),
        "documentos_validos": f"{validos}/{len(pacs)}",
        "texto_libre": {"consultas": len(g.spans), "con_datos": sum(1 for s in g.spans if s["spans"]),
                        "datos_por_tipo": dict(sorted(tipos.items()))},
        "verdad": {"columnas": len(vc), "sensibles": sum(v["sensible"] == "si" for v in vc),
                   "faltan_en_verdad": sorted(map(list, cols_bd - cols_verdad)),
                   "sobran_en_verdad": sorted(map(list, cols_verdad - cols_bd)),
                   "relaciones": len(RELACIONES), "no_declaradas": sum(r[4] == "no" for r in RELACIONES)},
        "segundos": {"generar": round(t_gen, 1), "cargar": round(t_carga, 1)},
    }
    (dv / "manifiesto.json").write_text(json.dumps(man, ensure_ascii=False, indent=2))
    print(json.dumps(man, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
