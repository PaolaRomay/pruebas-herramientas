# D2u / D2e (MOSTLY AI) y D3u / D3e (SDV) — Síntesis con datos en español — Sintetizar

**Quién / cuándo:** Jero (ejecutado por Claude Code a pedido de Jero), 2026-12-07.
**Fuente de cada dato:** P = prueba propia.

[← Pruebas en español](../README.md) · [D2m / D2s](../../salud/D2-mostlyai/ficha.md) ·
[D3m / D3s](../../salud/D3-sdv/ficha.md) · [Evaluación E3 / F1](../E3-F1-evaluacion/ficha.md)

## En pocas palabras

- **UTF-8 de punta a punta: sin problemas.** Ningún texto mal codificado (`Ã`, `�`) en ninguna salida; las tildes y
  las eñes sobreviven.
- **Pero los identificadores en español salen inservibles:**
  - **documentos válidos: 4–10 %**, en las dos herramientas: solo los que tienen el dígito o la letra de control
    correcta por azar (1 de 10 en la cédula, 1 de 23 en el DNI). MOSTLY AI además inventa formatos rotos
    (`6.797.04-5`);
  - **MOSTLY AI inventa los nombres letra por letra** («Wocío», «Wnsraia», «oeonr»): tiene que aprender el nombre
    como texto libre porque hay uno distinto por paciente; en España, 0 % de nombres con tilde (13,6 % en los reales);
  - SDV, con los nombres declarados como dato personal, los toma de Faker (`es_AR` para Uruguay, porque Faker no
    tiene `es_UY`; `es_ES` para España): son nombres reales en español, pero de otra distribución (3 % con tilde en
    Uruguay contra 46 % en los reales).
- **La coherencia entre columnas se pierde:** 70–100 % de los pacientes quedan con una localidad que no es de su
  departamento / provincia y un código postal que no corresponde; SDV pone diagnósticos de mujer en hombres (70–98)
  y embarazos fuera de edad (81–145); MOSTLY AI, casi nunca (8–11 y 0).
- **La coherencia de fechas** se pierde en las dos (110–144 recetas que terminan antes de empezar) salvo con la
  restricción de SDV (0); las reglas entre tablas (receta antes de su consulta: 84–194) no se pueden expresar.
- **CIE-10 en el catálogo:** 99–100 % (las dos sacan los códigos de las categorías vistas).
- **Para el sistema:** los sintetizadores sirven para las columnas clínicas; los identificadores, nombres y la
  geografía hay que generarlos aparte con las funciones del país (las de B1u / B1e), después de sintetizar.

## Entorno

- Entrenamiento: el subconjunto C1u / C1e (`clinica_<pais>_c1_espanol`): 162 pacientes, 4 tablas (paciente,
  consulta, diagnóstico, receta), 2 100–2 300 filas. Igual que en MIMIC y Synthea, se entrena con el subconjunto.
- MOSTLY AI 6.1.4 (SDK local, `mostlyai-engine` 2.7.0), entrenamiento de D2m / D2s reusado sin cambios
  (`d2_mostly_salud.entrenar`), 5 minutos máximo por tabla. SDV HMASynthesizer, con y sin
  `Inequality(fecha_inicio <= fecha_fin)`.
- `sintesis_es.py` (esta carpeta) y las reglas y chequeos de `_bases/conjuntos_es.py`.

```bash
.venv/bin/python pruebas/espanol/D-sintesis/sintesis_es.py exportar --pais uy
../.venv/bin/python pruebas/espanol/D-sintesis/sintesis_es.py mostly --pais uy
.venv/bin/python pruebas/espanol/D-sintesis/sintesis_es.py sdv --pais uy [--restricciones]
.venv/bin/python pruebas/espanol/D-sintesis/sintesis_es.py evaluar --pais uy
```

## Resultados

Reglas: filas que las violan (sobre 162 pacientes, ~700 consultas, ~400 recetas, ~900 diagnósticos).

| Medición | UY real | UY MOSTLY | UY SDV | UY SDV restr. | ES real | ES MOSTLY | ES SDV | ES SDV restr. |
|---|---|---|---|---|---|---|---|---|
| Claves foráneas sin padre / PK repetidas | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Receta que termina antes de empezar | 0 | 117 | 110 | **0** | 0 | 121 | 144 | **0** |
| Receta antes de su consulta | 0 | 156 | 104 | 84 | 0 | 194 | 142 | 114 |
| Consulta antes del nacimiento | 22 | 1 | 31 | 17 | 18 | 13 | 21 | 29 |
| Diagnóstico de mujer en hombre o al revés | 0 | 8 | 73 | 70 | 0 | 11 | 88 | 98 |
| Embarazo fuera de 15–45 años | 0 | 0 | 81 | 84 | 0 | 0 | 145 | 135 |
| Localidad fuera de su departamento / provincia | 0 | 134 | 115 | 118 | 0 | 162 | 141 | 143 |
| Código postal que no corresponde | 0 | 102 | 112 | 112 | 0 | 136 | 149 | 149 |
| **Documentos válidos (%)** | 100 | **9,9** | **10,5** | 10,5 | 100 | **3,7** | **3,7** | 3,7 |
| Documentos copiados de un paciente real (%) | — | 0 | 0 | 0 | — | 0 | 0 | 0 |
| Nombres con tilde o eñe (%) | 45,7 | 30,9 | 3,1 | 3,1 | 13,6 | **0** | 17,3 | 17,3 |
| Nombre + apellido de un paciente real (%) | — | 0 | 0 | 0 | — | 0 | 0 | 0 |
| Texto mal codificado | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| CIE-10 en el catálogo (%) | 100 | 98,9 | 100 | 100 | 100 | 99,1 | 100 | 100 |
| Duración mediana de la receta (días) | 30 | 100 | 169 | 179 | 30 | 83 | 132 | 179 |
| % mujeres | 57,4 | 58,6 | 65,4 | 55,6 | 51,9 | 46,9 | 60,5 | 54,9 |
| Edad mediana | 42,9 | 41,9 | 42,1 | 35,9 | 36,8 | 37,1 | 38,0 | 40,5 |

**Tiempo y memoria:** MOSTLY AI 73–79 s de entrenamiento y 13 s de generación, 6,4 GB de pico; SDV 5–7 s y
10–11 s. Las 4 tablas cargan con todas sus claves (0 huérfanas) en las seis salidas.

Copias exactas de filas: 0 en paciente, consulta y receta. En diagnóstico, SDV repite 777–798 filas, pero son
filas de dos columnas (código + principal), que se repiten por naturaleza.

## Hallazgos

- **Un identificador con dígito de control es una restricción entre caracteres** que ningún sintetizador
  aprende: el resultado es una cadena con el formato aproximado y el control al azar. Es la misma lección que el SSN
  de Synthea, agravada porque acá el documento se valida.
- **MOSTLY AI trata las columnas de alta cardinalidad como texto** y genera nombres caracter por caracter. Para
  testing es peor que nombres falsos de una lista; para privacidad es bueno (0 % de nombres reales).
- **MOSTLY AI aprende mejor la coherencia clínica** (sexo ↔ diagnóstico, edad ↔ embarazo) porque modela las tablas
  hijas en el contexto del paciente; SDV (HMA) no la ve.
- **La geografía es la gran perdida:** departamento, localidad y código postal se generan casi independientes.
  En el sistema conviene sintetizar solo el departamento / provincia y derivar localidad y código postal con reglas.

## Limitaciones

- 162 pacientes de entrenamiento (como 47 y 85 en MIMIC y Synthea): poco para cualquier modelo; las proporciones
  tienen mucho ruido.
- Bases generadas por nosotros: la verdad de la coherencia (qué localidad es de qué departamento) es la del generador.
- Una corrida por variante.

## Evidencia

- `resultados/<pais>.json` (exportación, SDV y evaluación) y `resultados/mostly/<pais>.json` (entrenamiento y
  métricas de MOSTLY AI). Los Parquet reales y sintéticos quedan en `salidas_grandes/` (fuera del repo).
