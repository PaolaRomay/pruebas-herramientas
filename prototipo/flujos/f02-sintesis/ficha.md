# f02 · f01 con síntesis en lugar de anonimización — datos nuevos, reglas rotas

**Quién / cuándo:** Jero (ejecutado por Claude Code a pedido de Jero), 2026-12-07.
**Fuente de cada dato:** P = prueba propia.

[← Prototipo](../../README.md) · [f01](../f01-recomendado/ficha.md) · [f05](../f05-arx/ficha.md) ·
[Resultados de todas las corridas](../../resultados.md)

## En pocas palabras

- **Las 4 salidas quedan «rechazadas», esta vez por las reglas de negocio** (y en MIMIC y Synthea también por la
  utilidad). La privacidad es la mejor de los tres flujos: inference 0–0,04, singling out 0,02–0,13, linkability
  0–0,06; ningún registro sintético es copia de uno real. La integridad entre tablas es perfecta.
- **MOSTLY AI no aprende las reglas entre tablas ni entre fechas:** recetas que terminan antes de empezar (132–174)
  o que son anteriores a su consulta (186–219), internaciones con alta antes del ingreso (47 de 110) y estadías en UCI
  fuera de la internación (43), 21 398 observaciones fuera de su encuentro en Synthea. En el origen hay 0–36.
- **La utilidad depende del tamaño:** en la clínica (162 pacientes, 4 tablas chicas) se conservan 12–13 de 15
  consultas; en MIMIC, 6 de 17 (las de diagnósticos, estadías, mortalidad y edad); en Synthea, 10 de 14.
- **Dentro del flujo da lo mismo que sola:** riesgo, calidad, reglas y utilidad quedan cerca de D2m / D2s / D2u / D2e
  (tabla abajo). Encadenarla no le agrega ni le saca nada; el posproceso arregla nombres y documentos, pero no la
  coherencia.
- **Tiempo:** 1,5–2 minutos de síntesis en la clínica; 5 en Synthea y 32 en MIMIC (5 minutos máximo por tabla, en
  CPU).

## Qué cambia respecto de f01

| # | Paso | f02 |
|---|---|---|
| 1–5 | esquema → subconjunto | **reutilizados de f01** |
| 6 | **sintetizar** | **MOSTLY AI (SDK local) aprende el subconjunto y genera tantos pacientes como tiene; después, las funciones del país sobre los datos de identidad** |
| 7 | validar | igual que f01 (sin la medición de fugas fila a fila: las filas sintéticas no corresponden a las reales) |

### Cómo sintetiza (paso 6)

1. **Alcance:** las tablas y columnas que necesita el destino. Se usan las de D2 (5 tablas en MIMIC, 4 en Synthea y
   en la clínica), que son las que mide la validación, para comparar con la herramienta sola. En un sistema real, el
   alcance lo elige el usuario.
2. **Entrenamiento:** MOSTLY AI con el mismo uso del SDK que D2 (claves y relaciones de contexto, 5 minutos máximo por
   tabla), corriendo en su propio entorno (`../.venv`).
3. **Carga:** la base sintética se carga con el esquema del subconjunto, reducido al alcance. Las claves que genera
   MOSTLY AI son textos (`mostly…`): las enteras se renumeran de 1 a n, igual en la tabla y en sus hijas.
4. **Posproceso:** las reglas que el generador de f01 decidió desde el catálogo, solo las de identidad (nombre,
   documento, teléfono, correo, dirección, código postal, ubicación generalizada). Las fechas, los ids y lo que
   «queda» no se tocan: ya son sintéticos. Hay 5 columnas posprocesadas en cada clínica (nombre, apellido, documento,
   localidad, código postal) y ninguna en MIMIC y Synthea (el alcance de D2 no tiene datos de identidad).

## Resultados

| Medición | clinica_uy | clinica_es | MIMIC | Synthea |
|---|---|---|---|---|
| Filas reales → sintéticas | 2 122 → 2 073 | 2 306 → 2 326 | 50 044 → 28 088 | 39 115 → 29 982 |
| Integridad (FK sin padre + PK repetidas) | 0 | 0 | 0 | 0 |
| Reglas de negocio violadas (en el subconjunto real) | **417** (22) | **559** (18) | **210** (0) | **23 771** (36) |
| Consultas que se conservan | 12 de 15 | 13 de 15 | **6 de 17** | **10 de 14** |
| Calidad (SDMetrics) | 0,61 | 0,64 | 0,71 | 0,75 |
| Riesgo: singling out / linkability / inference | 0,04 / 0 / 0 | 0,02 / 0,01 / 0,01 | 0,13 / 0,06 / 0 | 0 / 0 / 0 |
| Copias exactas de registros reales | 0 % | 0 % | 0 % | 0 % |
| **Veredicto** | **rechazada** (reglas) | **rechazada** (reglas) | **rechazada** (reglas, utilidad) | **rechazada** (reglas, utilidad) |
| Tiempo de la síntesis | 1,5 min | 1,9 min | 31,7 min | 4,6 min |

Reglas que se rompen:

| Base | Reglas violadas |
|---|---|
| clinica_uy | receta que termina antes de empezar 132; receta antes de su consulta 186; código postal que no es del departamento 94; diagnóstico de mujer en hombre 4; consulta antes del nacimiento 1 |
| clinica_es | 174; 219; código postal que no es de la provincia 122; 24; 20 |
| MIMIC | alta antes del ingreso 47; UCI fuera de la internación 43; UCI con salida antes de la entrada 26; estadía UCI que no coincide con las fechas 58; salida de emergencia antes del registro 13; menores de 18 15; muerte en el hospital sin la marca 8 |
| Synthea | observación fuera de su encuentro 21 398; encuentro que termina antes de empezar 1 618; condición que termina antes de empezar 599; encuentro antes del nacimiento 156 |

### Herramienta sola contra herramienta dentro del flujo (MOSTLY AI)

| | Sola (D2, evaluada con E3 / F1) | Dentro de f02 |
|---|---|---|
| clinica_uy | reglas 518, calidad 0,62, riesgo 0,003 / 0 / 0, 12 de 15 | 417, 0,61, 0,04 / 0 / 0, 12 de 15 |
| clinica_es | reglas 637, calidad 0,62, riesgo 0,03 / 0,01 / 0,04, 13 de 15 | 559, 0,64, 0,02 / 0,01 / 0,01, 13 de 15 |
| MIMIC | reglas 141, calidad 0,70, riesgo 0,08 / 0,06 / 0, 5 de 17 | 210, 0,71, 0,13 / 0,06 / 0, 6 de 17 |
| Synthea | reglas 21 896, calidad 0,77, riesgo 0 / 0,02 / 0, 11 de 14 | 23 771, 0,75, 0 / 0 / 0, 10 de 14 |

Las diferencias están dentro de lo que cambia de un entrenamiento a otro.

### Los tres flujos sobre las mismas bases

| | f01 (anonimizar) | f05 (anonimizar + ARX) | f02 (sintetizar) |
|---|---|---|---|
| Riesgo de inferencia | 0,88–0,99 ✗ | 0,04–0,39 ✓ | 0–0,04 ✓ |
| Consultas que se conservan | 100 % ✓ | 80–93 % ✓ | 35–87 % (✗ en MIMIC y Synthea) |
| Reglas de negocio | iguales al origen ✓ | iguales o menos ✓ | 19 a 660 veces más (MIMIC: 210 contra 0) ✗ |
| Identificadores que se escapan si el detector no los marca | sí (MIMIC, Synthea) | sí | no (todo es nuevo) |
| Edad y demografía | reales | perdidas (`*`) | sintéticas, con su distribución |
| Veredicto | 0 de 4 | **4 de 4** | 0 de 4 |

## Hallazgos

- **Cada flujo falla en un chequeo distinto, y el bloqueo lo dice.** f01 protege poco, f02 rompe las reglas, f05
  pasa a costa de la demografía. No hay un flujo que gane siempre: la elección depende de qué necesita el destino, y
  el sistema tiene que mostrar los cuatro chequeos y no solo el veredicto.
- **La síntesis es la única que no depende de la detección:** como todo es nuevo, un id que el LLM no marcó no se
  escapa. Es su ventaja frente a f01 / f05 en MIMIC y Synthea.
- **El posproceso con las funciones del país funciona para la identidad, no para la coherencia.** Los nombres y los
  documentos salen de las funciones del país (por construcción, nombres de las listas y documentos con dígito o
  letra de control válidos), pero el código postal
  sigue sin corresponder al departamento: la regla de f01 recorta el código sintético y debería derivarlo del
  departamento. Las reglas entre tablas y entre fechas no se pueden arreglar con funciones por columna.
- **Para pasar el bloqueo, la síntesis necesita restricciones o una corrección posterior:** SDV con restricciones
  dejaba 0 recetas invertidas (D3u / D3e), pero no expresa reglas entre tablas. Una corrección posterior por reglas
  (p. ej., ordenar inicio y fin, mover la receta a la fecha de su consulta) sería un paso propio del sistema.
- **El tamaño importa más que en la anonimización:** con 47 pacientes MIMIC conserva 6 de 17 consultas; las
  tablas grandes (laboratorio, observaciones) salen con 27–46 % menos filas.

## Corrección de la corrida de Synthea

La primera corrida de Synthea tenía un error del prototipo: con pandas 3 los textos se leen como `StringDtype` y las
fechas que Synthea guarda como texto entraron a MOSTLY AI como texto, no como fechas (19 minutos de entrenamiento,
20 833 reglas violadas). Se corrigió la detección y se volvió a correr (2026-12-15): con fechas de verdad el
entrenamiento tarda 4,6 minutos y las reglas violadas son casi las mismas (23 771). El problema de las reglas no
venía de ese error.

## Limitaciones

- Una sola herramienta (MOSTLY AI, la que mejor dio en D2) y un solo entrenamiento por base; SDV queda para otra
  variante.
- El alcance es el de D2, no todas las tablas del subconjunto.
- Sin medición de fugas fila a fila (no aplica); la privacidad la miden Anonymeter y la distancia al registro real
  más cercano (DCR).

## Evidencia

- `resultados/<base>/`: los archivos de f01 (pasos 1 a 5, copiados), `sintetizar.json` (alcance, filas, claves
  renumeradas, posproceso, métricas y tiempos de MOSTLY AI), `reglas.csv` (las aplicadas en el posproceso),
  `validar.json` y `manifiesto.json`.
- Los Parquet de entrada y de salida y el modelo quedan en `salidas_grandes/`, fuera del repo.
- Código: `prototipo/pasos/sintetizar.py` y `prototipo/pasos/mostly_sintetizar.py`.
