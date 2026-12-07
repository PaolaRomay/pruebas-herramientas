# A1t / A4t / A2t — Detección de datos personales en texto libre en español — Detectar

**Quién / cuándo:** Jero (ejecutado por Claude Code a pedido de Jero), 2026-12-06.
**Fuente de cada dato:** P = prueba propia, D = documentación.

[← Pruebas en español](../README.md) · [Bases](../_bases/clinica.md)

## En pocas palabras

- **Pregunta:** dentro de un campo de texto (observaciones, informes), ¿qué herramienta encuentra los datos
  personales fragmento por fragmento? Es lo que hace falta para anonimizar texto libre, no solo marcar la columna.
- **El LLM local (Gemma 4 12B) es el mejor en los tres corpus** (F1 por caracteres 0,96–0,98), pero es lento:
  ~44 s por informe de MEDDOCAN y ~4–5 s por observación corta.
- **GLiNER2 queda cerca y es ~30 veces más rápido** (F1 0,86–0,94; 1,4 s por informe, 0,05 s por observación). Falla
  en lo que necesita contexto: países (0,10), calles (0,61), familiares (0,45).
- **Presidio en español no sirve solo para texto clínico real** (F1 0,63 en MEDDOCAN): no ve edades (0,09) ni ningún
  número de identificación (historia clínica, colegiado, aseguramiento: 0,00–0,06), que son justamente los datos
  propios del dominio. En las observaciones generadas anda mejor (0,87–0,91) porque son más simples.
- **Presidio en inglés sobre texto en español es inutilizable:** marca casi todo (alarmas en 161 de 171 notas sin
  datos).
- **Ninguna herramienta detecta el sexo del paciente** («varón», «mujer»; 0,01–0,34), que MEDDOCAN cuenta como dato.

## Entorno

- Mac M5 Pro, 16 GB. `.venv` del repo (Presidio 2.2.364 con `es_core_news_lg`, gliner2 2.1.0), Ollama 0.40.19 con
  `gemma4:12b-it-qat`.
- Scripts: `preparar.py` (arma los corpus), `detectar.py` (corre una herramienta), `evaluar.py` (métricas).

```bash
.venv/bin/python pruebas/espanol/AT-texto-libre/preparar.py
.venv/bin/python pruebas/espanol/AT-texto-libre/detectar.py --herramienta presidio:es_pais --corpus meddocan
.venv/bin/python pruebas/espanol/AT-texto-libre/detectar.py --herramienta llm:gemma --corpus meddocan --max-docs 100
.venv/bin/python pruebas/espanol/AT-texto-libre/evaluar.py
```

### Corpus

| Corpus | Qué es | Documentos | Fragmentos con datos |
|---|---|---|---|
| `meddocan` | Conjunto de prueba de MEDDOCAN (casos clínicos de España anotados a mano, CC BY 4.0, 21 tipos) | 250 (el LLM, los primeros 100) | 5661 (2283 en los 100) |
| `uy` | `consulta.observaciones` de `clinica_uy` (muestra fija de 400) | 400 (229 con datos) | 521 |
| `es` | `consulta.observaciones` de `clinica_es` | 400 (239 con datos) | 556 |

### Configuraciones

| Herramienta | Config | Qué es |
|---|---|---|
| Presidio | `en_defecto` | `AnalyzerEngine()` sin configurar |
| Presidio | `es_defecto` | `es_core_news_lg` + reconocedores predefinidos para `es` |
| Presidio | `es_pais` | `es_defecto` + teléfonos de la región del país y, en Uruguay, el reconocedor de cédula de A1u |
| GLiNER2 | `es` | 12 etiquetas en español (persona, fecha, edad, dirección, lugar, centro, documento, id, teléfono, correo, profesión); texto partido en trozos de ≤ 600 caracteres |
| LLM | `gemma` | Prompt con la lista de datos del RGPD / Ley 18.331; devuelve los fragmentos copiados del texto y se ubican buscándolos. Observaciones de a 10 por consulta |

### Métricas

Sin importar el tipo (cada herramienta usa los suyos). **Caracteres:** parte de los caracteres de datos personales
tapados (recall) y parte de lo tapado que era dato (precisión); es la que importa para anonimizar. **Parcial:** un
fragmento cuenta si se solapa. **Exacta:** mismos límites. Mejor umbral por herramienta según el F1 de caracteres.

## Resultados (mejor umbral)

| Corpus | Herramienta | P / R caracteres | **F1 caracteres** | F1 exacto | Alarmas en notas sin datos | s/doc |
|---|---|---|---|---|---|---|
| MEDDOCAN (100) | LLM | 0,97 / 0,95 | **0,96** | 0,86 | — | 43,9 |
| MEDDOCAN (100) | GLiNER2 (0,7) | 0,93 / 0,79 | **0,86** | 0,80 | — | 1,4 |
| MEDDOCAN (100) | Presidio es_pais (0,4) | 0,59 / 0,67 | **0,63** | 0,39 | — | 0,17 |
| MEDDOCAN (100) | Presidio en_defecto | 0,28 / 0,66 | 0,39 | 0,31 | — | 0,10 |
| UY | LLM | 0,95 / 1,00 | **0,97** | 0,89 | 26/171 | 4,7 |
| UY | GLiNER2 (0,3) | 0,92 / 0,96 | **0,94** | 0,85 | 41/171 | 0,05 |
| UY | Presidio es_pais | 0,92 / 0,89 | **0,91** | 0,76 | 18/171 | 0,02 |
| UY | Presidio en_defecto | 0,41 / 0,83 | 0,55 | 0,37 | 161/171 | 0,01 |
| ES | LLM | 0,95 / 1,00 | **0,98** | 0,89 | 17/161 | 4,1 |
| ES | GLiNER2 (0,3) | 0,92 / 0,94 | **0,93** | 0,89 | 44/161 | 0,05 |
| ES | Presidio es_pais | 0,85 / 0,88 | **0,87** | 0,65 | 11/161 | 0,02 |
| ES | Presidio en_defecto | 0,43 / 0,84 | 0,57 | 0,35 | 149/161 | 0,01 |

Presidio y GLiNER2 dan lo mismo sobre los 250 documentos de MEDDOCAN que sobre los 100 primeros (0,63 y 0,86).
Referencia (D): los mejores sistemas de la competencia MEDDOCAN 2019, entrenados con ese corpus, llegaron a F1 ≈ 0,97.

### Recall por tipo en MEDDOCAN (primeros 100)

| Tipo | Total | Presidio es_pais | GLiNER2 | LLM |
|---|---|---|---|---|
| TERRITORIO | 404 | 0,57 | 0,98 | 0,99 |
| FECHAS | 235 | 0,86 | 1,00 | 0,99 |
| NOMBRE_SUJETO_ASISTENCIA | 202 | 0,97 | 0,99 | 0,99 |
| NOMBRE_PERSONAL_SANITARIO | 200 | 0,98 | 0,99 | 1,00 |
| EDAD_SUJETO_ASISTENCIA | 198 | **0,09** | 0,99 | 0,99 |
| SEXO_SUJETO_ASISTENCIA | 182 | 0,25 | 0,34 | **0,01** |
| CALLE | 173 | 0,82 | 0,61 | 1,00 |
| PAIS | 146 | 0,99 | **0,10** | 1,00 |
| ID_SUJETO_ASISTENCIA (historia clínica) | 126 | **0,01** | 0,96 | 0,95 |
| CORREO_ELECTRONICO | 103 | 0,99 | 0,99 | 0,99 |
| ID_TITULACION_PERSONAL_SANITARIO (colegiado) | 91 | **0,00** | 1,00 | 1,00 |
| ID_ASEGURAMIENTO | 82 | **0,06** | 1,00 | 1,00 |
| HOSPITAL | 53 | 0,87 | 0,98 | 1,00 |
| FAMILIARES_SUJETO_ASISTENCIA | 29 | 0,03 | 0,45 | 0,24 |
| ID_CONTACTO_ASISTENCIAL | 17 | 0,12 | 0,35 | 0,41 |
| NUMERO_TELEFONO | 14 | 0,93 | 1,00 | 1,00 |

En las observaciones generadas (UY y ES), el LLM encuentra el 100 % de cada tipo. GLiNER2 falla en direcciones
(0,78 UY, 0,31 ES), y Presidio también (0,16 y 0,23) y además en teléfonos de España (0,78) y nombres de profesionales
(0,78–0,90).

## Hallazgos

- **Lo que separa a las herramientas son los datos propios del dominio clínico** (edad, nº de historia, colegiado,
  aseguramiento). Presidio no tiene reconocedores para ellos y el NER de spaCy no los ve; GLiNER2 y el LLM, sí, porque
  se les pide por nombre. Con Presidio habría que escribir un reconocedor por cada tipo de número.
- **Las falsas alarmas son benignas:** GLiNER2 toma duraciones («control en 30 días») como fecha; Presidio y el LLM
  toman los códigos de laboratorio (`LAB-2093`) como persona, teléfono o id. Tapar eso no daña el dato clínico.
- **Agregar la región del país a los teléfonos de Presidio en texto sí sirve** (MEDDOCAN: teléfonos 0,04 → 0,96),
  a diferencia de lo que pasaba en columnas enteras de ids (A1u / A1e), porque en el texto hay contexto.
- **El LLM inventa poco:** 3 fragmentos devueltos que no estaban en el texto, en 100 informes; ninguna respuesta
  inválida. El F1 exacto (0,86–0,89) es menor que el de caracteres porque recorta o extiende límites (p. ej.
  «Madrid.» con el punto, que se limpia antes de ubicarlo).
- **Para el sistema:** GLiNER2 como detector de texto por defecto (rápido, sin configurar por país) y el LLM donde se
  pueda pagar el tiempo o para los campos que GLiNER2 deja dudosos. El sexo del paciente necesita una regla aparte
  (lista de palabras), si se decide tratarlo como dato identificante.

## Limitaciones

- El LLM corrió sobre 100 de los 250 informes de MEDDOCAN por tiempo (73 min para esos 100).
- Las observaciones UY y ES son generadas por nosotros con plantillas (ver `_bases/clinica.md`): son más regulares
  que el texto real, por eso todas las herramientas rinden más que en MEDDOCAN.
- El prompt del LLM y las etiquetas de GLiNER2 los escribió el mismo autor que conocía los tipos de MEDDOCAN; no se
  ajustaron después de ver resultados.
- Una corrida por configuración (temperatura 0).

## Evidencia

- `resultados/metricas.csv` (todas las configuraciones y umbrales), `resultados/recall_por_tipo.csv`,
  `resultados/resumen.md`.
- Las predicciones y los corpus quedan en `salidas_grandes/` (fuera del repo: MEDDOCAN se redistribuye solo desde
  Zenodo).
