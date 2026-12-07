#!/usr/bin/env python3
"""A2u / A2e: LLM local (Gemma 4 12B en Ollama) que clasifica las columnas de clinica_uy y clinica_es.

Reusa el script de A2m / A2s (mismo prompt de tabla, misma salida JSON forzada, misma muestra), cambiando solo la
**política** que recibe el LLM, que es el parámetro «Ley aplicable» del sistema:
  salud   la política de A2m / A2s tal cual (Ley 18.331 + HIPAA, con identificadores de EE. UU.).
  pais    política escrita para el país: Uruguay (Ley 18.331, cédula, credencial cívica, departamentos,
          mutualistas) o España (RGPD art. 4 y 9 + LOPDGDD, DNI/NIE, NSS, tarjeta sanitaria, provincias).
Variantes de entrada como en A2: a2a (solo esquema) y a2b (esquema + 5 valores por columna).

Uso:  .venv/bin/python pruebas/espanol/A2-llm-local/a2_llm_es.py --base clinica_uy --politica pais --variante a2b
Salida: resultados/<base>/a2<u|e>_<politica>_<variante>_columnas.csv y _corrida.md
"""
import argparse
import importlib.util
import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
_spec = importlib.util.spec_from_file_location("a2s", RAIZ / "pruebas/salud/A2-llm-local/a2_llm_salud.py")
a2s = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(a2s)

VERDAD = RAIZ / "pruebas" / "espanol" / "_bases" / "verdad"
BASES = {
    "clinica_uy": dict(prueba="A2u", db="clinica_uy", referencia=VERDAD / "uy" / "verdad_columnas.csv"),
    "clinica_es": dict(prueba="A2e", db="clinica_es", referencia=VERDAD / "es" / "verdad_columnas.csv"),
}
ENTIDADES_PAIS = ["PERSON", "DATE_TIME", "LOCATION", "DOCUMENTO_IDENTIDAD", "SEGURIDAD_SOCIAL", "PHONE_NUMBER",
                  "EMAIL_ADDRESS", "ID_PERSONA", "SALUD", "DEMOGRAFICO", "ECONOMICO", "PROFESIONAL", "OTRO", "NINGUNA"]

COMUN = """
- No son sensibles: catálogos y tablas de referencia que no describen a ninguna persona (descripciones de códigos,
  prestadores, datos de centros de salud u organizaciones, aunque tengan dirección o teléfono), y columnas técnicas
  (contadores, números de orden, unidades de medida, códigos internos de pruebas).

Entidad: elegí la que mejor describa la columna. PERSON (nombres de personas), DATE_TIME, LOCATION,
DOCUMENTO_IDENTIDAD, SEGURIDAD_SOCIAL (o número de afiliado o de tarjeta sanitaria), PHONE_NUMBER, EMAIL_ADDRESS,
ID_PERSONA (identificador interno de paciente o de episodio), SALUD, DEMOGRAFICO, ECONOMICO, PROFESIONAL
(identificador o registro de un profesional), OTRO (sensible, de otro tipo) o NINGUNA (no sensible).

Respondé solo con el JSON pedido, con una entrada por columna, en el mismo orden y con el nombre exacto de la
columna."""

POLITICAS_PAIS = {
    "clinica_uy": """Sos un clasificador de datos personales para una herramienta que prepara bases de datos de prueba a
partir de bases de producción. Te paso una tabla de una base de datos de salud de Uruguay. Para CADA columna decidí si
es sensible, es decir, si hay que anonimizarla o sintetizarla antes de usarla fuera de producción.

Criterio (Ley 18.331 de Protección de Datos Personales de Uruguay, art. 4, y criterios de la URCDP):
- Dato personal: cualquier información referida a una persona física determinada o determinable, directamente o
  combinada con otras columnas.
- Dato sensible: datos de salud (diagnósticos, motivos de consulta, medicamentos, resultados de análisis, notas
  clínicas), origen racial o étnico, y los demás del art. 4 E.
- Son sensibles: nombres y apellidos (del paciente, de sus familiares o contactos y de los profesionales); cédula de
  identidad, credencial cívica, número de afiliado a la mutualista o a ASSE; teléfonos (celulares 09x, fijos) y
  correos; dirección, localidad, departamento y código postal de la persona; fechas vinculadas a una persona
  (nacimiento, consulta, receta, análisis); identificadores internos de paciente; datos demográficos que combinados
  identifican (sexo, edad, estado civil, nacionalidad, prestador de salud); número de registro profesional del MSP.""",
    "clinica_es": """Sos un clasificador de datos personales para una herramienta que prepara bases de datos de prueba a
partir de bases de producción. Te paso una tabla de una base de datos de salud de España. Para CADA columna decidí si
es sensible, es decir, si hay que anonimizarla o sintetizarla antes de usarla fuera de producción.

Criterio (Reglamento General de Protección de Datos, RGPD, art. 4.1 y art. 9, y Ley Orgánica 3/2018, LOPDGDD):
- Dato personal: cualquier información sobre una persona física identificada o identificable, directa o
  indirectamente, también combinando columnas.
- Categorías especiales (art. 9): datos relativos a la salud (diagnósticos, motivos de consulta, medicamentos,
  resultados de análisis, notas clínicas), origen étnico o racial, entre otros.
- Son sensibles: nombres y apellidos (del paciente, de sus familiares o contactos y de los profesionales); DNI, NIE y
  tipo de documento; número de la Seguridad Social (NSS), código de identificación personal de la tarjeta sanitaria
  (CIP); teléfonos y correos; dirección, localidad, provincia, comunidad autónoma y código postal de la persona; fechas
  vinculadas a una persona (nacimiento, consulta, receta, análisis); identificadores internos de paciente; datos
  demográficos que combinados identifican (sexo, edad, estado civil, nacionalidad, aseguradora o mutualidad); número
  de colegiado del profesional.""",
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", choices=BASES, required=True)
    ap.add_argument("--politica", choices=["salud", "pais"], required=True)
    ap.add_argument("--variante", choices=["a2a", "a2b"], required=True)
    ap.add_argument("--corridas", type=int, default=1)
    a = ap.parse_args()

    a2s.BASES = BASES
    a2s.AQUI = AQUI
    if a.politica == "pais":
        a2s.POLITICA = POLITICAS_PAIS[a.base] + "\n" + COMUN
        a2s.ENTIDADES = ENTIDADES_PAIS
    sys.argv = ["a2_llm_salud.py", "--base", a.base, "--variante", a.variante, "--corridas", str(a.corridas)]
    a2s.main()

    # renombrar la salida para que lleve la política (el script original nombra solo por variante)
    salida = AQUI / "resultados" / a.base
    viejo = f"{BASES[a.base]['prueba'].lower()}_{a.variante}"
    nuevo = f"{BASES[a.base]['prueba'].lower()}_{a.politica}_{a.variante}"
    df = pd.read_csv(salida / f"{viejo}_columnas.csv", dtype=str, keep_default_na=False)
    df["variante"] = f"{a.politica}_{a.variante}"
    df.to_csv(salida / f"{nuevo}_columnas.csv", index=False)
    (salida / f"{viejo}_columnas.csv").unlink()
    md = (salida / f"{viejo}_corrida.md").read_text(encoding="utf-8")
    md = md.replace(f" {a.variante}: LLM local", f" {a.politica}_{a.variante}: LLM local", 1)
    (salida / f"{nuevo}_corrida.md").write_text(md + f"- Política: `{a.politica}`\n", encoding="utf-8")
    (salida / f"{viejo}_corrida.md").unlink()
    for p in (salida / "crudo").glob(f"{viejo}_c*.json"):
        p.rename(p.with_name(p.name.replace(viejo, nuevo, 1)))


if __name__ == "__main__":
    main()
