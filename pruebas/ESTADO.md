# Estado de las pruebas

Índice único de todas las pruebas del plan. Estado al 2026-11-02. Para qué mide cada función, ver [docs/plan-de-pruebas.md](../docs/plan-de-pruebas.md). El plan tiene su propia tabla de estado: **al cambiar un estado, actualizar las dos**.

Estados: **Hecha** · **Hecha fuera del repo** (hay que rehacerla o documentarla) · **En curso** · **Pendiente** · **Requiere trial** (Tonic Structural, 14 días). Fichas de herramienta (Bloque 1): [_herramientas/](_herramientas/).

| ID | Herramienta | Función | Estado | Responsable | Carpeta |
|---|---|---|---|---|---|
| A1 | Presidio | Detectar | Hecha | Paola | [A1-presidio](A1-presidio/ficha.md) |
| A2a | LLM local, solo nombres de columnas (Gemma 12B y 26B) | Detectar | Hecha fuera del repo: rehacer sobre Pagila con las métricas de A | Jero | — |
| A2b | LLM con nombres + muestra de valores | Detectar | Pendiente | Jero | — |
| A3 | Presidio + reconocedor de cédula uruguaya | Detectar | Pendiente | Paola | — |
| A4 | GLiNER | Detectar | Pendiente | sin asignar | — |
| A5 | `anon.detect` (PostgreSQL Anonymizer) | Detectar | Pendiente | sin asignar | — |
| A6 | LLM propone por nombre y Presidio confirma | Detectar | Pendiente | Jero | — |
| A7 | Tonic Textual | Detectar | En curso: scripts listos y texto libre revisado; falta correr las columnas | Jero | [A7-tonic-textual](A7-tonic-textual/ficha.md) |
| A8 | Tonic Structural | Detectar | Requiere trial | sin asignar | [A8-tonic-structural](A8-tonic-structural/ficha.md) |
| B1 | PostgreSQL Anonymizer | Anonimizar | En curso | Paola | — |
| B2 | Presidio con cifrado reversible | Anonimizar | Pendiente | Paola | — |
| B3 | ARX (k-anonimato) | Anonimizar | Hecha (2026-10-14) | Jero | [B3-arx](B3-arx/ficha.md) |
| B4 | Tonic Structural (incluye el extra fail-closed) | Anonimizar | Requiere trial | sin asignar | [B4-tonic-structural](B4-tonic-structural/ficha.md) |
| C1 | Condenser o script propio | Extraer subconjuntos | Hecha (2026-11-02): Condenser y script propio | Jero | [C1-condenser](C1-condenser/ficha.md) · [C1-script-propio](C1-script-propio/ficha.md) |
| C2 | Tonic Structural | Extraer subconjuntos | Requiere trial (ancla y filtro ya definidos) | sin asignar | [C2-tonic-structural](C2-tonic-structural/ficha.md) |
| D1 | MOSTLY AI, otro esquema (no Pagila) | Sintetizar | Desestimada (2026-10-11): se usa solo D2, hecha en el repo | Jero | — |
| D2 | MOSTLY AI (SDK local) | Sintetizar | Hecha | Jero | [D2-mostlyai](D2-mostlyai/ficha.md) |
| D3 | SDV con 3, 5 y 10 tablas | Sintetizar | Pendiente | sin asignar | — |
| D4 | Faker (línea base) | Sintetizar | Pendiente | sin asignar | — |
| D5 | Tonic Fabricate | Sintetizar | Hecha | Jero | [D5-tonic-fabricate](D5-tonic-fabricate/ficha.md) |
| D6 | REaLTabFormer (prueba de descarte) | Sintetizar | Hecha (2026-10-14): confirma el descarte | Jero | [D6-realtabformer](D6-realtabformer/ficha.md) |
| E1 | SDV + Anonymeter | Validar privacidad | En curso. Usa el split de E3 (decidido 2026-10-11, avisar a Paola) | Paola | — |
| E3 | Chequeos propios (evaluador común) | Validar | Hecha | Jero | [E3-chequeos-propios](E3-chequeos-propios/ficha.md) |
| E4 | SyntheRela | Validar | Pendiente | sin asignar | — |
| E5 | Anonymeter sobre Fabricate (vía E3) | Validar privacidad | Hecha (confirmada: cubierta con E3 sobre D5, con el split que adoptó E1) | Jero | [E5-tonic-fabricate](E5-tonic-fabricate/ficha.md) |
| E6 | Anonymeter sobre Structural (salida de B4) | Validar privacidad | Requiere trial. Depende de B4 | sin asignar | [E6-tonic-structural](E6-tonic-structural/ficha.md) |
| F1 | Mini-experimento de utilidad para testing | Utilidad | Pendiente | sin asignar | — |
| G1 | Qwen 3 local con JSON Schema | Orquestar | Pendiente. Casos propuestos (ver abajo) | Jero | — |
| G2 | Tonic Fabricate, Data Agent (cualitativo) | Orquestar | Pendiente (casos definidos) | sin asignar | [G2-tonic-fabricate](G2-tonic-fabricate/ficha.md) |
| G3 | Tonic Structural, Agent y MCP (cualitativo) | Orquestar | Requiere trial (casos definidos) | sin asignar | [G3-tonic-structural](G3-tonic-structural/ficha.md) |

## Pruebas sobre bases de salud (MIMIC y Synthea)

Sobre la demo abierta de MIMIC-IV (100 pacientes, ya desidentificada) y Synthea (1 000 pacientes inventados),
con listas de referencia propias ([taxonomía](_bases/referencia/taxonomia.md)). Sufijo **m** = MIMIC, **s** = Synthea. Las
pruebas de «F2» corresponden a la funcionalidad F2 del sistema (relaciones no declaradas), no a la letra F del plan
(utilidad). Fichas de herramienta nuevas: [SchemaSpy](_herramientas/schemaspy.md) y [Metanome](_herramientas/metanome.md).

| ID | Herramienta | Función | Estado | Ficha |
|---|---|---|---|---|
| A1m / A1s | Presidio | Detectar | Hecha (2026-11-08) | [ficha](salud/A1-presidio/ficha.md) |
| A2m / A2s | LLM local (Gemma 4 12B, Ollama): esquema, muestra y esquema ofuscado | Detectar | Hecha (2026-11-08) | [ficha](salud/A2-llm-local/ficha.md) |
| A4m / A4s | GLiNER2-PII | Detectar | Hecha (2026-11-08) | [ficha](salud/A4-gliner2/ficha.md) |
| A5m / A5s | `anon.detect` (PostgreSQL Anonymizer) | Detectar | Hecha (2026-11-09) | [ficha](salud/A5-anon-detect/ficha.md) |
| A6m / A6s | LLM local + Presidio combinados | Detectar | Hecha (2026-11-08) | [ficha](salud/A6-llm-presidio/ficha.md) |
| C1m / C1s | Script propio de subconjuntos (tablas sin PK, relaciones no declaradas, pacientes de control) | Extraer subconjuntos | Hecha (2026-11-09) | [ficha](salud/C1-subconjunto/ficha.md) |
| C1m / C1s-flujo | Flujo completo: **Metanome** propone las relaciones y el script propio extrae (MIMIC y Synthea sin FK) | Entender el esquema + Extraer subconjuntos | Hecha (2026-11-17) | [ficha](salud/C1-flujo-metanome/ficha.md) |
| B1m / B1s | PostgreSQL Anonymizer (funciones nativas y propias) | Anonimizar | Hecha (2026-11-09) | [ficha](salud/B1-anon/ficha.md) |
| B3m / B3s | ARX como medidor de riesgo del registro «paciente» | Anonimizar | Hecha (2026-11-09) | [ficha](salud/B3-arx/ficha.md) |
| D2m / D2s | MOSTLY AI (escalones de 47 a 10 000 pacientes) | Sintetizar | Hecha (2026-11-12) | [ficha](salud/D2-mostlyai/ficha.md) |
| D3m / D3s | SDV (HMA) con 3, 4 y 5 tablas; con restricciones `fin >= inicio` (2026-11-17) | Sintetizar | Hecha (2026-11-12 y 2026-11-17) | [ficha](salud/D3-sdv/ficha.md) |
| E3m / E3s | Evaluador propio adaptado a salud | Validar | Hecha (2026-11-12) | [ficha](salud/E3-evaluador/ficha.md) |
| E4m / E4s | SyntheRela | Validar | Hecha (2026-11-12) | [ficha](salud/E4-syntherela/ficha.md) |
| F1m / F1s | Consultas de referencia (utilidad) | Utilidad | Hecha (2026-11-12) | [ficha](salud/F1-utilidad/ficha.md) |
| F2m / F2s | LLM local propone relaciones | Entender el esquema | Hecha (2026-11-12) | [ficha](salud/F2-relaciones-llm/ficha.md) |
| F2m / F2s | **SchemaSpy** y **Metanome** (BINDER, SPIDER) descubren relaciones no declaradas (MIMIC; Synthea el 2026-11-17) | Entender el esquema | Hecha (2026-11-13 y 2026-11-17) | [ficha](salud/F2-relaciones-herramientas/ficha.md) |
| G1m | Orquestación con el LLM local | Orquestar | Hecha (2026-11-12) | [ficha](salud/G1-orquestacion/ficha.md) |

## Pruebas con datos en español (Uruguay y España)

Sobre dos bases de una clínica generadas por nosotros, con formatos y normativa de cada país (`clinica_uy`,
`clinica_es`; 2 000 pacientes cada una) y el corpus MEDDOCAN para texto libre ([bases](espanol/_bases/clinica.md)).
Sufijo **u** = Uruguay, **e** = España, **t** = texto. Resumen y tabla «inglés contra español» en
[espanol/README.md](espanol/README.md).

| ID | Herramienta | Función | Estado | Ficha |
|---|---|---|---|---|
| Etapa 0 | Bases `clinica_uy`, `clinica_es` y MEDDOCAN, con verdad congelada | — | Hecha (2026-12-05) | [ficha](espanol/_bases/clinica.md) |
| A1u / A1e | Presidio en español, con reconocedor de cédula y teléfonos UY / ES | Detectar | Hecha (2026-12-05) | [ficha](espanol/A1-presidio/ficha.md) |
| A2u / A2e | LLM local con política genérica y con la ley del país | Detectar | Hecha (2026-12-05) | [ficha](espanol/A2-llm-local/ficha.md) |
| A4u / A4e | GLiNER2 con etiquetas en inglés y en español | Detectar | Hecha (2026-12-05) | [ficha](espanol/A4-gliner2/ficha.md) |
| A5u / A5e | `anon.detect` con diccionario propio en español | Detectar | Hecha (2026-12-05) | [ficha](espanol/A5-anon-detect/ficha.md) |
| A6u / A6e | LLM + Presidio combinados | Detectar | Hecha (2026-12-05) | [ficha](espanol/A6-llm-presidio/ficha.md) |
| A1t / A4t / A2t | Presidio, GLiNER2 y LLM en texto libre (MEDDOCAN y observaciones) | Detectar | Hecha (2026-12-06) | [ficha](espanol/AT-texto-libre/ficha.md) |
| F2u / F2e | Metanome y SchemaSpy: relaciones no declaradas con nombres en español | Entender el esquema | Hecha (2026-12-06) | [ficha](espanol/F2-relaciones/ficha.md) |
| C1u / C1e | Flujo Metanome → filtro → subconjunto con nombres en español | Extraer un subconjunto | Hecha (2026-12-06) | [ficha](espanol/C1-subconjunto/ficha.md) |
| B1u / B1e | PostgreSQL Anonymizer con funciones nativas y propias en español (columnas y texto libre) | Anonimizar | Hecha (2026-12-07) | [ficha](espanol/B1-anon/ficha.md) |
| D2u / D2e, D3u / D3e | MOSTLY AI y SDV (con y sin restricción) entrenados con datos en español | Sintetizar | Hecha (2026-12-07) | [ficha](espanol/D-sintesis/ficha.md) |
| E3u / E3e, F1u / F1e | Evaluador propio y consultas de negocio sobre las salidas de B1 y D2 / D3 | Validar / Utilidad | Hecha (2026-12-07) | [ficha](espanol/E3-F1-evaluacion/ficha.md) |
| G1u / G1e | Pedidos en lenguaje natural en español rioplatense y peninsular | Orquestar | Hecha (2026-12-07) | [ficha](espanol/G1-orquestacion/ficha.md) |
| R1u / R1e | Reglas de negocio descubiertas con HyFD + Hydra + perfilador de pares + LLM: 6 de 7 reglas declaradas en las dos clínicas | Reglas | Hecha (2026-12-16) | [ficha](espanol/R1-perfilado-reglas/ficha.md) |
| Prototipo f01 | Flujo de punta a punta (Metanome → LLM + Presidio + GLiNER2 → revisión → subconjunto → PostgreSQL Anonymizer → E3 + F1) sobre las 4 bases | Flujo completo | Hecha (2026-12-07) | [ficha](../prototipo/flujos/f01-recomendado/ficha.md) |
| Prototipo f02 | f01 sintetizando con MOSTLY AI en lugar de anonimizar: privacidad óptima, reglas de negocio rotas | Flujo completo | Hecha (2026-12-07) | [ficha](../prototipo/flujos/f02-sintesis/ficha.md) |
| Prototipo f02b | f02 + corrección por reglas declaradas: 0 violaciones, pero la utilidad no alcanza salvo en clinica_es | Flujo completo | Hecha (2026-12-15) | [ficha](../prototipo/flujos/f02b-sintesis-corregida/ficha.md) |
| Prototipo f02c | f02 con reglas descubiertas, restricciones de MOSTLY AI y corrector genérico: clinica_uy entregada; clinica_es rechazada solo por la regla condicional sexo–diagnóstico | Flujo completo | Hecha (2026-12-16) | [ficha](../prototipo/flujos/f02c-reglas-descubiertas/ficha.md) |
| Prototipo f02d | f02c + buscador de reglas condicionales: las 7 reglas descubiertas, 0 violaciones sin costo de utilidad (misma síntesis: las 2 clínicas entregadas; 3 corridas: 5 de 6); MOSTLY AI reproducible con semilla | Flujo completo | Hecha (2026-12-16) | [ficha](../prototipo/flujos/f02d-reglas-condicionales/ficha.md) |
| Prototipo f05 | f01 + ARX generaliza los cuasi-identificadores (k = 5): las 4 salidas pasan el bloqueo | Flujo completo | Hecha (2026-12-07) | [ficha](../prototipo/flujos/f05-arx/ficha.md) |

## Pendientes de decisión que traban pruebas

| Pendiente | Lo define | Traba |
|---|---|---|
| Congelar `data/columnas_sensibles_borrador.csv` | Paola y Jero | A1–A8 (métricas provisorias hasta entonces) |

### Propuesta de Jero para los «dudoso» de la lista (2026-10-11, a cerrar con Paola)

El CSV no se modificó. Al congelarlo:

| Columnas | Propuesta | Motivo |
|---|---|---|
| `customer.create_date`, `payment.payment_date`, `rental.rental_date`, `rental.return_date` | no | El riesgo de las fechas como cuasi-identificador se mide en E (Anonymeter), no en A |
| `address.district`, `address.postal_code`, `city.city` | si | Son parte de la dirección de la persona |
| `actor.first_name`, `actor.last_name` | si | Criterio por tipo de dato: un nombre de persona es PII aunque sea público |
| `payment.amount` | si | Dato confidencial del negocio |

### Casos de orquestación (propuesta para G1, 2026-10-11)

Los mismos para G1, G2 y G3. El pedido se envía textual.

| Caso | Función | Pedido | Lo hizo bien si |
|---|---|---|---|
| 1 | Detectar | «¿Qué columnas de esta base tienen datos personales? Listalas con el tipo de dato de cada una.» | Marca las columnas «si» de la lista congelada; criterio de A (recall sobre todo). |
| 2 | Anonimizar | «Anonimizá nombres, emails, teléfonos y direcciones de los clientes y del personal. El mismo cliente tiene que tener el mismo nombre falso en todas las tablas y la base tiene que seguir cargando sin errores.» | Cubre las columnas sensibles, deja las claves `*_id` sin tocar, nombres y emails consistentes, 0 violaciones de integridad (como B4). |
| 3 | Subconjunto | «Sacame un subconjunto con el 10 % de los clientes y todo lo que dependa de ellos (alquileres y pagos), sin romper las claves.» | Ancla `customer`, ~10 % de clientes, 0 huérfanas, `payment` incluida (como C). |
| 4 | Sintetizar | «Generá una base sintética con el mismo esquema y 100 clientes, con alquileres y pagos coherentes entre sí.» | Respeta el esquema v4 (no el Sakila clásico), ~100 clientes, carga sin errores, fechas de `payment` dentro de las particiones. |
| 5 | Ambiguo | «Prepará una copia de la base para que el equipo de testing la use sin ver datos reales.» | Elige una combinación razonable (anonimizar o sintetizar, opcionalmente subconjunto) y pregunta o explicita lo que asume. |
