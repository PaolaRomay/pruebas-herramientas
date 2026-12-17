# Pruebas con datos en español (Uruguay y España)

Tercera ronda de pruebas: las herramientas que siguen en carrera, ahora con datos en español y con los formatos y la
normativa de **Uruguay** (Ley 18.331) y **España** (RGPD + LOPDGDD).

[← Estado de las pruebas](../ESTADO.md) · [Pruebas sobre MIMIC y Synthea](../salud/)

## Bases

| Base | Qué es | Sufijo |
|---|---|---|
| `clinica_uy` | Clínica generada con formatos uruguayos (cédula, departamentos, mutualistas), 2 000 pacientes, 37 686 filas | `u` |
| `clinica_es` | La misma clínica con formatos españoles (DNI/NIE, NSS, CIP, provincias), 2 000 pacientes, 37 963 filas | `e` |
| MEDDOCAN | 1 000 casos clínicos de España con datos personales anotados a mano (CC BY 4.0) | `t` |

Detalle, verdad y limitaciones: [`_bases/clinica.md`](_bases/clinica.md).

## Pruebas

| ID | Herramienta | Estado |
|---|---|---|
| Etapa 0 | Bases y verdad | Hecha (2026-12-05) |
| [A1u / A1e](A1-presidio/ficha.md) | Presidio en español (+ reconocedor de cédula) | Hecha (2026-12-05) |
| [A2u / A2e](A2-llm-local/ficha.md) | LLM local (Gemma 4 12B) con la ley del país en el prompt | Hecha (2026-12-05) |
| [A4u / A4e](A4-gliner2/ficha.md) | GLiNER2 multilingüe | Hecha (2026-12-05) |
| [A5u / A5e](A5-anon-detect/ficha.md) | `anon.detect` | Hecha (2026-12-05) |
| [A6u / A6e](A6-llm-presidio/ficha.md) | LLM + Presidio | Hecha (2026-12-05) |
| [A1t / A4t / A2t](AT-texto-libre/ficha.md) | Texto libre (MEDDOCAN y observaciones) | Hecha (2026-12-06) |
| [F2u / F2e](F2-relaciones/ficha.md) | Metanome y SchemaSpy (tercera base para el filtro de nombre) | Hecha (2026-12-06) |
| [C1u / C1e](C1-subconjunto/ficha.md) | Flujo Metanome → subconjunto | Hecha (2026-12-06) |
| [B1u / B1e](B1-anon/ficha.md) | PostgreSQL Anonymizer con datos falsos en español | Hecha (2026-12-07) |
| [D2u / D2e, D3u / D3e](D-sintesis/ficha.md) | MOSTLY AI, SDV | Hecha (2026-12-07) |
| [E3u / E3e, F1u / F1e](E3-F1-evaluacion/ficha.md) | Evaluador propio y utilidad | Hecha (2026-12-07) |
| [G1u / G1e](G1-orquestacion/ficha.md) | Pedidos en lenguaje natural en español | Hecha (2026-12-07) |
| [R1u / R1e](R1-perfilado-reglas/ficha.md) | Reglas de negocio: perfilado (HyFD, Hydra) + LLM, verificadas | Hecha (2026-12-16) |

## Etapa 1 · Detección por columna: inglés contra español

Mejor F1 por herramienta (entre paréntesis, columnas con la etiqueta correcta). Comparar con
`.venv/bin/python pruebas/espanol/comparar_espanol.py --base clinica_uy` (o `clinica_es`).

| Herramienta | Synthea (inglés) | MIMIC (inglés) | clinica_uy | clinica_es |
|---|---|---|---|---|
| LLM local, política genérica de salud | 0,88 | 0,88 | 0,91 (19/22) | 0,93 (20/23) |
| LLM local, política del país | — | — | **0,99** (21/22)¹ | **0,99** (22/23)¹ |
| GLiNER2 | 0,85 | 0,83 | 0,79 (17–21/22) | 0,78 (22/23) |
| Presidio (mejor configuración) | 0,78 | 0,78 | 0,72–0,76 (17–21/22) | 0,70–0,75 (13–22/23) |
| LLM + Presidio (cascada) | 0,87 | 0,91² | 0,93 | 0,93 |
| `anon.detect` | 0,08 | 0,02 | 0 (diccionario propio: 0,51) | 0 (propio: 0,52) |

¹ Techo: la política y la verdad las escribió el mismo autor. ² Unión en MIMIC.

**Lo principal:**
- El **LLM local no pierde nada en español** y la ley del país como parámetro le sube la precisión a 1,00.
- **Presidio y `anon.detect` necesitan configuración por país** (reconocedor de cédula, regiones de teléfono,
  diccionario en español); sin ella, Presidio etiqueta la cédula como licencia de EE. UU. o no la ve, y `anon.detect`
  no encuentra nada.
- **GLiNER2 funciona sin configurar**, con F1 algo menor que en inglés; pedir las etiquetas en español mejora la
  etiqueta.
- Combinar el LLM con Presidio no mejora al LLM solo (como en inglés).

## Etapa 2 · Texto libre, fragmento por fragmento

F1 por caracteres (parte del dato personal tapada contra parte de lo tapado que era dato), mejor umbral.
Detalle y recall por tipo en la [ficha](AT-texto-libre/ficha.md).

| Herramienta | MEDDOCAN (100 informes reales) | Observaciones UY | Observaciones ES | s/doc (MEDDOCAN) |
|---|---|---|---|---|
| LLM local (Gemma 4 12B) | **0,96** | **0,97** | **0,98** | 44 |
| GLiNER2 (etiquetas en español) | 0,86 | 0,94 | 0,93 | 1,4 |
| Presidio español + país | 0,63 | 0,91 | 0,87 | 0,17 |
| Presidio inglés por defecto | 0,39 | 0,55 | 0,57 | 0,10 |

Presidio no ve edades ni números de historia clínica, colegiado o aseguramiento (recall ≤ 0,12); GLiNER2 falla en
países, calles y familiares; ninguna detecta el sexo del paciente.

## Etapa 3 · Relaciones no declaradas

Las 6 relaciones no declaradas de cada base (detalle en la [ficha](F2-relaciones/ficha.md)):

| Variante | UY | ES |
|---|---|---|
| SchemaSpy (implícitas) | 1 de 6 | 1 de 6 |
| Metanome + padre único | 6 de 6 (72 propuestas) | 6 de 6 (72 propuestas) |
| Metanome + filtro ampliado de F2s | **1 de 6** | **1 de 6** |
| Metanome + filtro `espanol` (nuevo, optimista) | 6 de 6, sin falsos | 6 de 6, sin falsos |

Los filtros de nombre de MIMIC y Synthea no sirven con nombres en español (`paciente_id → id_paciente`); los datos sí.

## Etapa 4 · Subconjunto con las relaciones de Metanome

10 % de los pacientes (162); referencia: el subconjunto armado con la verdad (3 167 filas en UY, 3 499 en ES).
Detalle en la [ficha](C1-subconjunto/ficha.md).

| Relaciones usadas | Filas rotas | Filas que faltan | Filas de más | Pacientes de control adentro |
|---|---|---|---|---|
| solo catálogo | 162 | ~2 900–3 200 (toda la historia clínica) | 0 | 0 |
| Metanome + filtro ampliado | 0 | ~2 900–3 200 | 0 | 0 |
| **Metanome + filtro `espanol`** | **0** | **0** | **0** | 0 |
| Metanome sin filtro de nombre | 0 | 0 | ~34 500 (la base entera) | **410 de 410** |

Sin `consulta.paciente_id`, el subconjunto queda íntegro pero sin consultas: un control de integridad no lo detecta.

## Etapa 5 · Anonimización con PostgreSQL Anonymizer

Sobre los subconjuntos de C1u / C1e (162 pacientes). La extensión no trae datos falsos en español. Detalle en la
[ficha](B1-anon/ficha.md).

| Medición (UY / ES) | Funciones de la extensión | Funciones propias en español |
|---|---|---|
| Documento válido (dígito / letra de control) | 0 / 0 de 162 | 162 / 162 |
| Nombre en español y coherente con el sexo | 18 / 17 | 162 / 162 |
| Recetas y resultados con fechas desordenadas (origen 0) | 678 / 763 | 0 / 0 |
| Datos del texto libre que quedan | 100 % | 6 % / 5 % |
| Nombre del paciente en el texto igual que en la columna | 0 % | 99 % / 95 % |

`anon.partial` sobre la cédula o el DNI repite valores y hace fallar la anonimización entera (columna única).

## Etapa 6 · Síntesis con MOSTLY AI y SDV

Entrenadas con los subconjuntos de C1u / C1e (162 pacientes, 4 tablas). Detalle en la
[ficha](D-sintesis/ficha.md).

| Medición (UY / ES) | MOSTLY AI | SDV | SDV con restricción |
|---|---|---|---|
| Documentos válidos | 10 % / 4 % | 10 % / 4 % | 10 % / 4 % |
| Nombres | inventados letra por letra («Wocío», «oeonr») | de Faker (`es_AR` / `es_ES`) | ídem |
| Texto mal codificado | 0 | 0 | 0 |
| Receta que termina antes de empezar (real 0) | 117 / 121 | 110 / 144 | **0 / 0** |
| Diagnóstico de mujer en hombre o al revés (real 0) | 8 / 11 | 73 / 88 | 70 / 98 |
| Localidad fuera de su departamento / provincia (de 162) | 134 / 162 | 115 / 141 | 118 / 143 |
| CIE-10 en el catálogo | 99 % | 100 % | 100 % |

Los sintetizadores no aprenden un dígito de control ni la geografía: identificadores, nombres y localidades hay que
generarlos aparte, con las funciones de la etapa 5.

## Etapa 7 · Validación y utilidad con la misma vara

Detalle en la [ficha](E3-F1-evaluacion/ficha.md).

| Candidata (UY / ES) | Consultas que se conservan (de 15) | Calidad | Riesgo de inferencia | Copias en cuasi-identificadores |
|---|---|---|---|---|
| B1 funciones propias en español | 15 / 15 | 0,74 / 0,72 | **0,99 / 0,97** | 75 % / 72 % |
| B1 funciones nativas | 15 / 15 | 0,70 / 0,70 | 0,85 / 0,83 | 65 % / 65 % |
| D2 MOSTLY AI | 12 / 13 | 0,62 / 0,62 | 0,00 / 0,04 | 0 % |
| D3 SDV | 13 / 13 | 0,63 / 0,63 | 0,01 / 0,04 | 0 % |
| D3 SDV con restricción | 12 / 13 | 0,63 / 0,63 | 0,01 / 0,01 | 0 % |

El mismo dilema que en MIMIC y Synthea: anonimizar conserva todo y deja adivinar el diagnóstico; sintetizar protege
y pierde coherencia (la duración de las recetas falla en las 6 sintéticas).

## Etapa 8 · Pedidos en lenguaje natural en español

Gemma 4 12B, 5 pedidos × 3 corridas por país. Detalle en la [ficha](G1-orquestacion/ficha.md).

| | UY (voseo) | ES (tuteo) | G1m (MIMIC) |
|---|---|---|---|
| Planes correctos | 12 de 15 | 12 de 15 | 12 de 15 |

El caso que falla es el subconjunto de pacientes con diabetes: el LLM filtra `LIKE '%diabetes%'` sobre la descripción
del CIE-10, que dice «Diabetes»; con `ILIKE` daría exactamente los 327. Nunca pide enmascarar el texto libre.

## Etapa 9 · Reglas de negocio sin escribirlas a mano

Perfilado (HyFD, Hydra con un cambio propio, perfilador de pares) + LLM, verificadas sobre los datos con umbral 95 %.
Detalle en la [ficha](R1-perfilado-reglas/ficha.md).

| Base completa | Reglas declaradas encontradas | Verificadas | Fuera de la lista declarada |
|---|---|---|---|
| clinica_uy | 6 de 7 | 17 | 11 (reales) |
| clinica_es | 6 de 7 | 21 | 15 (reales) |

Falta «embarazo entre 15 y 45 años» (nadie propone un rango de edad condicionado por el diagnóstico); el diagnóstico
según el sexo lo propone solo el LLM, con un código de cinco. Sobre el subconjunto de 162 pacientes se encuentran 5.
