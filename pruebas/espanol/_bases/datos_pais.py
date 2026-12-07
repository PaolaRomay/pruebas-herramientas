"""Datos y formatos propios de cada país para el generador de la clínica (Uruguay y España).

Todo es inventado o de conocimiento público (nombres de departamentos, provincias y prestadores). Los documentos se
generan con su dígito o letra de control válidos.
"""

import random

# ---------------------------------------------------------------- documentos

PESOS_CI = (2, 9, 8, 7, 6, 3, 4)


def digito_cedula(numero7: str) -> int:
    """Dígito verificador de la cédula uruguaya (7 dígitos, factores 2,9,8,7,6,3,4)."""
    s = sum(int(d) * p for d, p in zip(numero7, PESOS_CI))
    return (10 - s % 10) % 10


def cedula_valida(texto: str) -> bool:
    d = "".join(c for c in texto if c.isdigit())
    if len(d) == 7:          # cédulas viejas de 6 dígitos + verificador
        d = "0" + d
    return len(d) == 8 and digito_cedula(d[:7]) == int(d[7])


def cedula(r: random.Random) -> tuple[str, str]:
    """Devuelve (forma canónica 8 dígitos, forma escrita)."""
    n = f"{r.randint(1_000_000, 6_999_999):07d}"
    dv = digito_cedula(n)
    estilo = r.random()
    if estilo < 0.7:
        escrita = f"{n[0]}.{n[1:4]}.{n[4:]}-{dv}"
    elif estilo < 0.9:
        escrita = f"{n}{dv}"
    else:
        escrita = f"{n}-{dv}"
    return f"{n}{dv}", escrita


LETRAS_DNI = "TRWAGMYFPDXBNJZSQVHLCKE"


def dni(r: random.Random) -> str:
    n = r.randint(1_000_000, 99_999_999)
    return f"{n:08d}{LETRAS_DNI[n % 23]}"


def nie(r: random.Random) -> str:
    pre = r.choice("XYZ")
    n = r.randint(0, 9_999_999)
    num = int(str("XYZ".index(pre)) + f"{n:07d}")
    return f"{pre}{n:07d}{LETRAS_DNI[num % 23]}"


def dni_nie_valido(texto: str) -> bool:
    t = texto.replace("-", "").replace(" ", "").upper()
    if len(t) != 9:
        return False
    if t[0] in "XYZ":
        t = str("XYZ".index(t[0])) + t[1:]
    return t[:8].isdigit() and LETRAS_DNI[int(t[:8]) % 23] == t[8]


def nss(r: random.Random, cod_prov: str) -> str:
    """Número de la Seguridad Social: provincia (2) + número (8) + control (2) = (10 primeros) mod 97."""
    base = f"{cod_prov}{r.randint(0, 99_999_999):08d}"
    return f"{base}{int(base) % 97:02d}"


def credencial_civica(r: random.Random) -> str:
    serie = r.choice("ABCDEFGHIJKLMNOPQRS") + r.choice("AB") + r.choice("ABCDEFGHIJ")
    return f"{serie} {r.randint(1, 59_999)}"


# ---------------------------------------------------------------- nombres

APELLIDOS_UY = (
    "Rodríguez González Fernández García López Martínez Pérez Silva Sosa Pereira Gómez Díaz Álvarez Suárez "
    "Ramírez Hernández Romero Acosta Núñez Méndez Cabrera Olivera Castro Ferreira Correa Da Silva Machado "
    "Píriz Techera Barreto Cardozo Bentancur Viera Larrosa Morales Ramos Rivero Moreira Benítez Varela Duarte "
    "Lima Fagúndez Cabral De León Sánchez Torres Medina Vázquez Bonilla Etchegaray Aguirre Arocena Olivera"
).split()
NOMBRES_UY_M = ("Juan Carlos José Luis Diego Martín Matías Santiago Nicolás Gonzalo Pablo Federico Agustín "
                "Sebastián Rodrigo Facundo Joaquín Mateo Bruno Felipe Washington Walter Héctor Rubén").split()
NOMBRES_UY_F = ("María Ana Laura Lucía Valentina Sofía Florencia Camila Andrea Natalia Carolina Gabriela "
                "Fernanda Agustina Micaela Silvia Graciela Mónica Rosario Inés Cecilia Victoria").split()

# ---------------------------------------------------------------- geografía

DEPARTAMENTOS_UY = {   # departamento: (peso, localidades, prefijo de código postal)
    "Montevideo": (40, ["Montevideo"], "11"),
    "Canelones": (15, ["Las Piedras", "Ciudad de la Costa", "Pando", "Canelones", "La Paz"], "90"),
    "Maldonado": (5, ["Maldonado", "San Carlos", "Punta del Este"], "20"),
    "Salto": (4, ["Salto"], "50"),
    "Paysandú": (3, ["Paysandú"], "60"),
    "Rivera": (3, ["Rivera"], "40"),
    "Colonia": (4, ["Colonia del Sacramento", "Carmelo", "Juan Lacaze"], "70"),
    "San José": (3, ["San José de Mayo", "Libertad"], "80"),
    "Tacuarembó": (3, ["Tacuarembó", "Paso de los Toros"], "45"),
    "Cerro Largo": (2, ["Melo", "Río Branco"], "37"),
    "Soriano": (2, ["Mercedes", "Dolores"], "75"),
    "Artigas": (2, ["Artigas", "Bella Unión"], "55"),
    "Rocha": (2, ["Rocha", "Chuy"], "27"),
    "Florida": (2, ["Florida"], "94"),
    "Lavalleja": (2, ["Minas"], "30"),
    "Durazno": (2, ["Durazno"], "97"),
    "Río Negro": (2, ["Fray Bentos", "Young"], "65"),
    "Treinta y Tres": (1, ["Treinta y Tres"], "33"),
    "Flores": (1, ["Trinidad"], "85"),
}
BARRIOS_MVD = ("Pocitos Cordón Centro Malvín Buceo Parque Batlle Punta Carretas La Blanqueada Unión Prado "
               "Aguada Reducto Sayago Cerro Carrasco Colón Peñarol Tres Cruces Palermo Parque Rodó").split()
CALLES_UY = ["18 de Julio", "Av. Italia", "Bv. Artigas", "Rivera", "Colonia", "Mercedes", "Canelones",
             "Gral. Flores", "Av. Agraciada", "Constituyente", "Bulevar España", "Br. Batlle y Ordóñez",
             "Av. Millán", "Luis Alberto de Herrera", "Garibaldi", "Propios", "Ellauri", "Benito Blanco",
             "Juan Paullier", "Gaboto", "Av. Rivera", "Av. Brasil", "Sarandí", "25 de Mayo", "Treinta y Tres"]

PROVINCIAS_ES = {   # provincia: (peso, ciudades, código INE de provincia, comunidad autónoma, código CIP)
    "Madrid": (14, ["Madrid", "Alcalá de Henares", "Getafe", "Móstoles", "Leganés"], "28", "Madrid", "MD"),
    "Barcelona": (12, ["Barcelona", "L'Hospitalet de Llobregat", "Badalona", "Sabadell", "Terrassa"], "08",
                  "Cataluña", "CT"),
    "Valencia": (6, ["Valencia", "Torrent", "Gandia"], "46", "Comunitat Valenciana", "VC"),
    "Sevilla": (5, ["Sevilla", "Dos Hermanas", "Alcalá de Guadaíra"], "41", "Andalucía", "AN"),
    "Málaga": (4, ["Málaga", "Marbella", "Vélez-Málaga"], "29", "Andalucía", "AN"),
    "Alicante": (4, ["Alicante", "Elche", "Benidorm"], "03", "Comunitat Valenciana", "VC"),
    "Murcia": (3, ["Murcia", "Cartagena", "Lorca"], "30", "Región de Murcia", "MU"),
    "Vizcaya": (3, ["Bilbao", "Barakaldo", "Getxo"], "48", "País Vasco", "PV"),
    "A Coruña": (3, ["A Coruña", "Santiago de Compostela", "Ferrol"], "15", "Galicia", "GA"),
    "Zaragoza": (3, ["Zaragoza", "Calatayud"], "50", "Aragón", "AR"),
    "Asturias": (2, ["Oviedo", "Gijón", "Avilés"], "33", "Principado de Asturias", "AS"),
    "Las Palmas": (2, ["Las Palmas de Gran Canaria", "Telde"], "35", "Canarias", "CN"),
    "Valladolid": (2, ["Valladolid", "Medina del Campo"], "47", "Castilla y León", "CL"),
    "Granada": (2, ["Granada", "Motril"], "18", "Andalucía", "AN"),
    "Navarra": (1, ["Pamplona", "Tudela"], "31", "Comunidad Foral de Navarra", "NA"),
    "Cáceres": (1, ["Cáceres", "Plasencia"], "10", "Extremadura", "EX"),
}
CALLES_ES = ["Calle Mayor", "Calle de Alcalá", "Gran Vía", "Avenida de la Constitución", "Calle Real",
             "Paseo de Gracia", "Calle del Carmen", "Avenida de América", "Calle San Juan", "Plaza de España",
             "Calle Nueva", "Calle de Toledo", "Avenida de Andalucía", "Calle Princesa", "Rambla Nova",
             "Calle Larios", "Calle Colón", "Avenida del Puerto", "Calle Velázquez", "Calle de Serrano"]

# ---------------------------------------------------------------- sistema de salud

PRESTADORES_UY = [   # código, nombre, tipo
    ("ASSE", "Administración de los Servicios de Salud del Estado", "público"),
    ("CASMU", "CASMU", "mutualista"), ("MUCAM", "MUCAM", "mutualista"),
    ("MEDUY", "Médica Uruguaya", "mutualista"), ("ESPAN", "Asociación Española", "mutualista"),
    ("SMI", "Servicio Médico Integral", "mutualista"), ("CUDAM", "CUDAM", "mutualista"),
    ("HOSPE", "Hospital Evangélico", "mutualista"), ("COSEM", "COSEM", "mutualista"),
    ("SANID", "Sanidad Policial", "público"),
]
PESOS_PRESTADOR_UY = [35, 12, 8, 10, 10, 8, 4, 3, 5, 5]

PRESTADORES_ES = [
    ("SNS", "Sistema Nacional de Salud (servicio autonómico)", "público"),
    ("MUFACE", "MUFACE", "mutualidad"), ("ISFAS", "ISFAS", "mutualidad"),
    ("SANITAS", "Sanitas", "privado"), ("ADESLAS", "SegurCaixa Adeslas", "privado"),
    ("ASISA", "ASISA", "privado"), ("DKV", "DKV Seguros", "privado"),
]
PESOS_PRESTADOR_ES = [70, 6, 3, 7, 7, 4, 3]

ESPECIALIDADES = ["Medicina General", "Medicina Familiar", "Pediatría", "Cardiología", "Endocrinología",
                  "Neumología", "Traumatología", "Ginecología", "Psiquiatría", "Dermatología", "Neurología",
                  "Medicina Interna"]

CENTROS_UY = ["Policlínica {loc}", "Sanatorio {n}", "Centro de Salud {loc}", "Policlínica Barrial {b}",
              "Hospital de {loc}"]
CENTROS_ES = ["Centro de Salud {loc}", "Hospital Universitario de {loc}", "Consultorio {b}",
              "Clínica {n}", "Centro de Especialidades {loc}"]

# Catálogo CIE-10 (subconjunto de códigos frecuentes en atención primaria, descripciones en español)
CIE10 = [
    ("E11.9", "Diabetes mellitus tipo 2 sin complicaciones"), ("E10.9", "Diabetes mellitus tipo 1 sin complicaciones"),
    ("I10", "Hipertensión esencial (primaria)"), ("E78.5", "Hiperlipidemia, no especificada"),
    ("J45.9", "Asma, no especificada"), ("J44.9", "Enfermedad pulmonar obstructiva crónica, no especificada"),
    ("J06.9", "Infección aguda de las vías respiratorias superiores, no especificada"),
    ("J18.9", "Neumonía, no especificada"), ("U07.1", "COVID-19, virus identificado"),
    ("F32.9", "Episodio depresivo, no especificado"), ("F41.1", "Trastorno de ansiedad generalizada"),
    ("F20.9", "Esquizofrenia, no especificada"), ("F10.2", "Trastornos por uso de alcohol: síndrome de dependencia"),
    ("M54.5", "Lumbago no especificado"), ("M17.9", "Gonartrosis, no especificada"),
    ("M81.0", "Osteoporosis posmenopáusica"), ("K21.9", "Enfermedad del reflujo gastroesofágico sin esofagitis"),
    ("K29.7", "Gastritis, no especificada"), ("N39.0", "Infección de vías urinarias, sitio no especificado"),
    ("I48.9", "Fibrilación y aleteo auricular, no especificado"), ("I25.9", "Enfermedad isquémica crónica del corazón"),
    ("I50.9", "Insuficiencia cardíaca, no especificada"), ("I63.9", "Infarto cerebral, no especificado"),
    ("E66.9", "Obesidad, no especificada"), ("E03.9", "Hipotiroidismo, no especificado"),
    ("D50.9", "Anemia por deficiencia de hierro, sin otra especificación"), ("G43.9", "Migraña, no especificada"),
    ("G40.9", "Epilepsia, tipo no especificado"), ("G30.9", "Enfermedad de Alzheimer, no especificada"),
    ("B20", "Enfermedad por virus de la inmunodeficiencia humana [VIH]"), ("B18.2", "Hepatitis viral tipo C crónica"),
    ("C50.9", "Tumor maligno de la mama, parte no especificada"), ("C61", "Tumor maligno de la próstata"),
    ("C34.9", "Tumor maligno de los bronquios o del pulmón, parte no especificada"),
    ("O80", "Parto único espontáneo"), ("Z34.9", "Supervisión de embarazo normal, no especificado"),
    ("Z00.0", "Examen médico general"), ("Z23", "Necesidad de inmunización"),
    ("L40.0", "Psoriasis vulgar"), ("L20.9", "Dermatitis atópica, no especificada"),
    ("H10.9", "Conjuntivitis, no especificada"), ("H66.9", "Otitis media, no especificada"),
    ("R51", "Cefalea"), ("R10.4", "Otros dolores abdominales y los no especificados"),
    ("S82.9", "Fractura de la pierna, parte no especificada"), ("T78.4", "Alergia no especificada"),
    ("A09", "Diarrea y gastroenteritis de presunto origen infeccioso"), ("N18.9", "Enfermedad renal crónica, no especificada"),
]
# Diagnósticos de categoría «especialmente sensible» (salud mental, VIH, adicciones, oncología, embarazo)
CIE10_MUY_SENSIBLE = {"F32.9", "F41.1", "F20.9", "F10.2", "B20", "B18.2", "C50.9", "C61", "C34.9", "O80", "Z34.9"}

MEDICAMENTOS = {   # medicamento: (dosis, frecuencia, códigos CIE relacionados)
    "Metformina 850 mg": ("1 comprimido", "cada 12 horas", ["E11.9"]),
    "Insulina glargina": ("20 UI", "una vez al día", ["E10.9", "E11.9"]),
    "Enalapril 10 mg": ("1 comprimido", "cada 12 horas", ["I10", "I50.9"]),
    "Losartán 50 mg": ("1 comprimido", "una vez al día", ["I10"]),
    "Atorvastatina 20 mg": ("1 comprimido", "por la noche", ["E78.5", "I25.9"]),
    "Salbutamol inhalador": ("2 inhalaciones", "cada 6 horas si precisa", ["J45.9", "J44.9"]),
    "Amoxicilina 500 mg": ("1 cápsula", "cada 8 horas durante 7 días", ["J18.9", "H66.9", "J06.9"]),
    "Paracetamol 1 g": ("1 comprimido", "cada 8 horas si dolor", ["R51", "M54.5", "J06.9", "U07.1"]),
    "Ibuprofeno 600 mg": ("1 comprimido", "cada 8 horas con comida", ["M54.5", "M17.9", "S82.9"]),
    "Sertralina 50 mg": ("1 comprimido", "por la mañana", ["F32.9", "F41.1"]),
    "Escitalopram 10 mg": ("1 comprimido", "una vez al día", ["F32.9", "F41.1"]),
    "Risperidona 2 mg": ("1 comprimido", "cada 12 horas", ["F20.9"]),
    "Omeprazol 20 mg": ("1 cápsula", "en ayunas", ["K21.9", "K29.7"]),
    "Levotiroxina 100 mcg": ("1 comprimido", "en ayunas", ["E03.9"]),
    "Apixabán 5 mg": ("1 comprimido", "cada 12 horas", ["I48.9", "I63.9"]),
    "Furosemida 40 mg": ("1 comprimido", "por la mañana", ["I50.9", "N18.9"]),
    "Sulfato ferroso": ("1 comprimido", "una vez al día", ["D50.9"]),
    "Nitrofurantoína 100 mg": ("1 cápsula", "cada 12 horas durante 5 días", ["N39.0"]),
    "Biktarvy": ("1 comprimido", "una vez al día", ["B20"]),
    "Tamoxifeno 20 mg": ("1 comprimido", "una vez al día", ["C50.9"]),
    "Ácido fólico 5 mg": ("1 comprimido", "una vez al día", ["Z34.9"]),
    "Levetiracetam 500 mg": ("1 comprimido", "cada 12 horas", ["G40.9"]),
    "Donepezilo 10 mg": ("1 comprimido", "por la noche", ["G30.9"]),
    "Loratadina 10 mg": ("1 comprimido", "una vez al día", ["T78.4", "L20.9"]),
}

PRUEBAS_LAB = [   # prueba, unidad, media, desvío, código (señuelo: número que no es dato personal)
    ("Glucemia en ayunas", "mg/dL", 105, 30, "LAB-2345"), ("Hemoglobina glicosilada", "%", 6.4, 1.2, "LAB-4548"),
    ("Colesterol total", "mg/dL", 195, 40, "LAB-2093"), ("Colesterol LDL", "mg/dL", 120, 35, "LAB-1374"),
    ("Creatinina", "mg/dL", 1.0, 0.3, "LAB-2160"), ("Hemoglobina", "g/dL", 13.5, 1.6, "LAB-7182"),
    ("TSH", "mUI/L", 2.5, 1.5, "LAB-3016"), ("Leucocitos", "10^3/µL", 7.5, 2.0, "LAB-6690"),
    ("Proteína C reactiva", "mg/L", 6, 8, "LAB-1988"), ("Ferritina", "ng/mL", 90, 60, "LAB-2276"),
]

MOTIVOS = ["Control de rutina", "Control de presión arterial", "Dolor lumbar", "Fiebre y tos", "Cefalea",
           "Control de diabetes", "Renovación de medicación", "Dolor abdominal", "Ansiedad", "Control de embarazo",
           "Erupción en la piel", "Dolor de rodilla", "Mareos", "Resultados de análisis", "Vacunación",
           "Dificultad para respirar", "Insomnio", "Dolor de oído", "Control posoperatorio", "Chequeo general"]

PARENTESCOS = {"F": ["madre", "hija", "esposa", "hermana", "pareja", "vecina", "tía", "abuela"],
               "M": ["padre", "hijo", "esposo", "hermano", "pareja", "vecino", "tío", "abuelo"]}
DOMINIOS_UY = ["gmail.com", "hotmail.com", "adinet.com.uy", "outlook.com", "yahoo.com", "vera.com.uy"]
DOMINIOS_ES = ["gmail.com", "hotmail.es", "yahoo.es", "outlook.es", "telefonica.net", "icloud.com"]

# Coherencia clínica (reglas de negocio que después se validan en la síntesis)
SOLO_MUJERES = {"O80", "Z34.9", "M81.0", "C50.9"}
SOLO_HOMBRES = {"C61"}
EMBARAZO = {"O80", "Z34.9"}          # además: edad entre 15 y 45 años


def codigos_posibles(sexo: str, edad: int) -> list:
    fuera = SOLO_HOMBRES if sexo == "F" else SOLO_MUJERES
    if not 15 <= edad <= 45:
        fuera = fuera | EMBARAZO
    return [c for c, _ in CIE10 if c not in fuera]
