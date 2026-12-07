# Bases en español: `clinica_uy`, `clinica_es` y MEDDOCAN

**Quién / cuándo:** Jero (generado por Claude Code a pedido de Jero), 2026-12-05.
**Fuente de cada dato:** P = prueba propia, D = documentación.

[← Pruebas en español](../README.md)

## Para qué

Las pruebas anteriores usaron datos en inglés con formatos de EE. UU. (Pagila, MIMIC, Synthea). El sistema se va a
usar en **Uruguay y España**, con datos en español. Estas bases permiten repetir las pruebas con documentos,
teléfonos, direcciones, prestadores y normativa de cada país, sabiendo de antemano qué es sensible.

## `clinica_uy` y `clinica_es` (generadas)

- **Generador propio:** `generar_clinica.py` (+ `datos_pais.py` con formatos y listas por país). Todo inventado.
- **Mismo modelo en los dos países, columnas propias de cada uno** (P):

| Tabla | Filas UY | Filas ES | Columnas propias del país |
|---|---|---|---|
| `paciente` | 2 000 | 2 000 | UY: `cedula`, `credencial_civica`, `nro_afiliado`, `departamento`. ES: `dni_nie`, `tipo_documento`, `nss`, `cip`, `provincia`, `comunidad_autonoma` |
| `contacto_emergencia` (familiar: tercero) | ~1 400 | ~1 400 | documento del familiar (cédula o DNI) |
| `profesional` | 120 | 120 | UY: `nro_registro_msp`. ES: `nro_colegiado` |
| `centro`, `prestador`, `cie10` | 30 / 10 / 48 | 30 / 7 / 48 | prestadores de cada país (ASSE, mutualistas / SNS, MUFACE, seguros) |
| `consulta` (con texto libre) | 8 481 | 8 545 | redacción rioplatense («concurre», «CI») o peninsular («acude», «DNI») |
| `diagnostico`, `receta`, `resultado_lab` | ~27 000 | ~27 000 | |
| **Total** | **37 686** | **37 963** | |

- **Formatos con control válido** (P, chequeado al generar: 2 000 de 2 000 en cada base):
  - cédula `1.234.567-8` (dígito verificador con factores 2,9,8,7,6,3,4), también sin puntos o sin guion;
  - DNI `12345678Z` y NIE `X1234567L` (letra por módulo 23); NSS con control módulo 97.
- **Teléfonos, direcciones y códigos postales** con el formato de cada país (`098 201 332`, `Bv. Artigas 2800 apto.
  1106`; `+34 657 72 30 10`, `Calle de Toledo, 34, 9º I`, `28xxx`).
- **Nombres:** Uruguay con listas propias de nombres y apellidos frecuentes (Faker no tiene `es_UY`); España con
  Faker `es_ES` (dos apellidos).
- **Coherencia clínica:** embarazo solo en mujeres de 15 a 45 años, próstata solo en hombres, osteoporosis
  posmenopáusica y cáncer de mama solo en mujeres; medicación según el diagnóstico (P: 0 incoherencias).
- **Relaciones:** 10 en total; **6 sin declarar** con nombres en estilos mezclados (`paciente_id`, `id_consulta`,
  `cod_profesional`, `centro`, `consulta`, `codigo_cie10`). 0 huérfanas (P). Es la **tercera base** para confirmar
  el filtro de nombre de Metanome (C1-flujo).
- **Texto libre** (`consulta.observaciones`): ~55 % de las consultas con datos personales sembrados (nombre del
  paciente, de un familiar o del profesional, documento, teléfono, correo, dirección, localidad, fechas); el resto
  solo con contenido clínico. Señuelos: códigos de laboratorio `LAB-1988`, presión arterial, peso.
- **Señuelos en columnas:** dirección y teléfono de los centros (institucionales, no personales), códigos de prueba.
- **Reproducible:** semilla 42; dos corridas dan archivos idénticos (md5).

### Verdad (congelada antes de correr herramientas)

- `verdad/<pais>/verdad_columnas.csv`: 67 (UY) y 69 (ES) columnas, 42 y 44 sensibles, con categoría
  (`ident_directo`, `ident_profesional`, `ident_registro`, `ident_opaco`, `cuasi`, `sensible`, `catalogo`, `tecnico`),
  entidad esperada y artículo de la norma (Ley 18.331 / RGPD). Mismo formato que `data/columnas_sensibles_*.csv`.
- `verdad/<pais>/verdad_relaciones.csv`: las 10 relaciones, declaradas o no.
- `salidas_grandes/<pais>/verdad_texto.jsonl` (fuera del repo): posición y tipo de cada dato sembrado en el texto
  (UY: 10 520 datos en 4 591 de 8 481 consultas; ES: 10 835 en 4 732 de 8 545). Se regenera con la semilla.
- `verdad/<pais>/manifiesto.json`: conteos, semilla, versiones, chequeos.

```bash
.venv/bin/python pruebas/espanol/_bases/generar_clinica.py --pais uy   # base clinica_uy en pagila-db
.venv/bin/python pruebas/espanol/_bases/generar_clinica.py --pais es   # base clinica_es
```

## MEDDOCAN (texto clínico de España)

- Corpus de la tarea MEDDOCAN (IberLEF 2019, Barcelona Supercomputing Center): **1 000 casos clínicos en español**
  (500 de entrenamiento, 250 de desarrollo, 250 de prueba) con los datos personales anotados a mano en formato Brat
  (D).
- **Licencia CC BY 4.0** (D, verificado en Zenodo, registro 4279323, versión 1.0 del 2020-11-18). md5 del zip
  `6a09eb975580fdf56bc7041eadc9c921`, coincide (P).
- Los datos personales son inventados (se agregaron a casos clínicos publicados) (D).
- Descargado en `data/meddocan/` (fuera del repo).
- **Conjunto de prueba:** 250 documentos, 5 661 anotaciones de 21 tipos (P). Las más frecuentes: territorio 956,
  fechas 611, edad 518, nombre del paciente 502, nombre del personal sanitario 501, sexo 461, calle 413, país 363, id
  del paciente 283, correo 249, nº de colegiado 234, nº de aseguramiento 198.

## Limitaciones

- **Generadas por nosotros:** la verdad está a favor de lo que pensamos que es sensible, y los formatos son los que
  conocemos. Para España, MEDDOCAN compensa en el texto libre (verdad externa); para Uruguay no hay un equivalente.
- **Texto libre con plantillas:** seis estructuras de oración con variantes; es más regular que un texto clínico real.
  MEDDOCAN es la medida realista.
- **Distribuciones inventadas** (edades, diagnósticos, consultas por paciente): sirven para probar herramientas, no
  para sacar conclusiones clínicas.
- **CIP simplificado:** prefijo de la comunidad + 10 dígitos; los formatos reales varían por comunidad.
