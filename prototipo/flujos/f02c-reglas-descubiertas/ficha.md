# f02c · f02 con reglas de negocio descubiertas — sin escribir reglas a mano, clinica_uy se entrega

**Quién / cuándo:** Jero (ejecutado por Claude Code a pedido de Jero), 2026-12-16.
**Fuente de cada dato:** P = prueba propia.

[← Prototipo](../../README.md) · [f02](../f02-sintesis/ficha.md) · [f02b](../f02b-sintesis-corregida/ficha.md) ·
[R1 (perfilado de reglas)](../../../pruebas/espanol/R1-perfilado-reglas/ficha.md)

## En pocas palabras

- **Primera salida sintética entregada sin reglas escritas a mano** (clinica_uy: pasa integridad, reglas, utilidad y
  privacidad). clinica_es se rechaza por una sola regla que no se descubrió (diagnóstico según el sexo).
- **Más utilidad que f02 y que f02b** en las dos clínicas (13 y 14 de 15 consultas; f02b: 11 y 12), con privacidad
  igual de baja (singling out ≤ 0,043).
- **Las reglas aprobadas quedan en 0 violaciones** (848 → 0 en UY, 928 → 0 en ES), con un corrector que no sabe
  nada de la base: solo los 4 tipos de regla y las relaciones aprobadas.
- **Límite:** las reglas condicionales entre tablas («C61 solo en hombres») no las encuentran HyFD ni Hydra, y el LLM
  no las propone de forma estable. Resuelto en [f02d](../f02d-reglas-condicionales/ficha.md), que además muestra que la
  diferencia de utilidad entre corridas de MOSTLY AI (± 2 consultas) es mayor que la de cambiar las reglas.

## Qué cambia respecto de f02 / f02b

| Paso | f02b | f02c |
|---|---|---|
| Reglas | 7 declaradas a mano por base, cada una con su corrección | **paso `reglas`**: proponer (HyFD + Hydra + pares + LLM, sobre la base de origen completa) → verificar (umbral 0,95, ≥ 20 filas) → aprobar (simulado: las verificadas) → guardar en la base `sistema` |
| Síntesis | MOSTLY AI sin restricciones | MOSTLY AI con las reglas de una tabla como restricciones (`Inequality`; `FixedCombinations` solo si cada combinación tiene ≥ 20 filas) |
| Corrección | `corregir.py`, escrito por base | **`corregir_reglas.py`, genérico por tipo de regla**, paso fijo activable (`activo: false` lo apaga) |
| Posproceso de identidad | antes de corregir | después de corregir (las dependencias se arreglan con valores reales) |

Además, para todo el prototipo:
- `ejecutar.py --param paso.clave=valor` cambia parámetros al correr (por ejemplo `--param reglas.umbral=0.9`);
  quedan en el manifiesto.
- **Base `sistema`** (PostgreSQL, pagila-db): `configuracion` (parámetros de cada paso en cada corrida) y
  `reglas_negocio` (regla en jsonb, tipo, origen, filas evaluables, cumplimiento, umbral, verificada, aprobada,
  aprobada_por, en_alcance, activa).

### Corrector genérico

| Tipo de regla | Corrección |
|---|---|
| `_RARE_` (categoría que MOSTLY AI no reproduce) | sorteo entre los valores **reales** de la columna (f02b sorteaba entre los sintéticos, que pueden ser todos `_RARE_`) |
| dependencia dentro de una tabla | el dependiente pasa a ser el que corresponde al determinante en los datos reales; si otro determinante ya lo fijó, el determinante se sortea entre los reales de ese dependiente |
| orden en la misma tabla | se intercambian los valores |
| orden entre tablas | la columna de la tabla hija se lleva al valor del ancestro (al día si es fecha sin hora) y arrastra las fechas de la hija que dependen de ella (conserva duraciones) |
| condición / rango de años | se borra la fila de la tabla más profunda si es hoja; si no, queda contada como no corregida |

## Resultados

Reglas descubiertas (base de origen completa, umbral 0,95):

| | clinica_uy | clinica_es |
|---|---|---|
| Propuestas | 15 | 16 |
| Verificadas = aprobadas | 10 (5 dependencias, 5 de orden) | 13 (8 dependencias, 5 de orden) |
| Aprobadas dentro del alcance de la síntesis | 10 | 9 (4 usan columnas fuera del alcance: comunidad autónoma, tipo de documento) |
| Restricciones pasadas a MOSTLY AI | 1 (`Inequality` receta fin ≥ inicio) | 1 (ídem) |
| Violaciones de las aprobadas, antes → después del corrector | 848 → 0 | 928 → 0 |
| Tiempo del paso `reglas` | 59 s | 2 192 s (el LLM tardó 36 min: Ollama con otra carga; no sirve como tiempo de referencia) |

Validación (mismos umbrales que f02 / f02b):

| | f02 | f02b | **f02c** |
|---|---|---|---|
| clinica_uy · veredicto | rechazada | rechazada (utilidad) | **entregada** |
| clinica_uy · utilidad · calidad | 12/15 · 0,612 | 11/15 · 0,614 | **13/15 · 0,650** |
| clinica_uy · reglas violadas (real 22) | 417 | 0 | 9 (todas diagnóstico según el sexo) |
| clinica_es · veredicto | rechazada | entregada | rechazada (reglas) |
| clinica_es · utilidad · calidad | 13/15 · 0,636 | 12/15 · 0,637 | **14/15 · 0,641** |
| clinica_es · reglas violadas (real 18) | 559 | 0 | 23 (todas diagnóstico según el sexo) |
| Riesgos (singling out / linkability / inference) | ≤ 0,037 / ≤ 0,007 / ≤ 0,014 | ≤ 0,037 / 0 / ≤ 0,054 | ≤ 0,043 / 0,007 / ≤ 0,007 |

Consultas que no se conservan en f02c: «duración media de la receta» (las dos) y «diagnósticos más frecuentes en el
departamento con más pacientes» (UY).

## Hallazgos

1. **Descubrir las reglas alcanza para casi todo.** De las 7 reglas que mide la validación, 6 quedan en 0 sin que
   nadie las escriba; la que falta es la única condicional entre tablas.
2. **Mejor utilidad que la corrección a mano.** Probable causa: el corrector genérico usa los datos reales del
   subconjunto (dependencias y `_RARE_`) y corre antes del posproceso de identidad.
3. **`FixedCombinations` con combinaciones casi únicas rompe la síntesis.** En la primera corrida de clinica_uy
   (código postal + departamento + localidad, 162 combinaciones en 162 filas) MOSTLY AI reemplazó las 162 por
   `_RARE_` y la salida se rechazó (8 de 15). Por eso solo se pasan combinaciones con ≥ 20 filas cada una en promedio;
   en las clínicas ninguna llega y quedan para el corrector.
4. **La verificación filtra bien al LLM:** sus propuestas mal formadas («F32.9 según el sexo», 2,7 %) no se aprueban.
   El costo es que la regla bien formada tampoco aparece si el LLM no la propone.

## Limitaciones

- Aprobación simulada (todas las verificadas); en el sistema la aprueba el usuario.
- Solo las dos clínicas (MIMIC y Synthea quedan para después de f02d).
- Una corrida por base: MOSTLY AI tiene variación entre corridas. Repeticiones con 3 semillas (también en f02d)
  (`resultados/<base>/repeticiones/`): 12–13 de 15 en UY (3 de 3 entregadas) y 11–12 en ES (2 de 3).
- El corrector no arregla condiciones sobre tablas que no son hojas.

## Evidencia

- `resultados/<base>/reglas_negocio.json` (todas las reglas, con cumplimiento y aprobación), `reglas.json`,
  `reglas_llm.json`, `sintetizar.json` (restricciones pasadas), `corregir_reglas.json` (violaciones antes y después,
  correcciones por regla), `validar.json`, `manifiesto.json`.
- Código: `prototipo/pasos/reglas.py`, `reglas_negocio.py`, `corregir_reglas.py`, `sintetizar.restricciones`.
