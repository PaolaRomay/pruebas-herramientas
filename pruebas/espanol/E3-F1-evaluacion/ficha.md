# E3u / E3e y F1u / F1e — Validar y medir la utilidad de las salidas en español — Validar

**Quién / cuándo:** Jero (ejecutado por Claude Code a pedido de Jero), 2026-12-07.
**Fuente de cada dato:** P = prueba propia.

[← Pruebas en español](../README.md) · [E3m / E3s](../../salud/E3-evaluador/ficha.md) ·
[F1m / F1s](../../salud/F1-utilidad/ficha.md) · [Síntesis D2 / D3](../D-sintesis/ficha.md) ·
[Anonimización B1u / B1e](../B1-anon/ficha.md)

## En pocas palabras

- **El evaluador de MIMIC y Synthea funciona sin cambios con datos en español:** solo cambian el registro
  «paciente» (cuasi-identificadores y secreto) y las consultas de negocio. ARX, Anonymeter y SDMetrics no tropiezan
  con tildes ni eñes.
- **Se repite el dilema de MIMIC y Synthea, igual en los dos países:**

  | | Anonimizadas (B1) | Sintéticas (MOSTLY AI, SDV) |
  |---|---|---|
  | Utilidad (consultas que se conservan) | **15 de 15** | 12–13 de 15 |
  | Calidad (SDMetrics) | 0,70–0,74 | 0,62–0,63 |
  | Riesgo de inferencia (Anonymeter) | **0,83–0,99** | 0,00–0,04 |
  | Filas idénticas a una real en los cuasi-identificadores (DCR) | **65–75 %** | 0 % |

  Enmascarar nombres y documentos no protege el registro: sexo + edad + departamento + prestador + estado civil
  siguen siendo los reales, y con eso se adivina el diagnóstico.
- **Las funciones propias en español (B1) ganan en todo lo que mide E3 frente a las nativas:** 37–46 reglas violadas
  contra 496–537 (las nativas rompen las fechas de recetas y la geografía), con la misma utilidad. El riesgo de
  inferencia es un poco mayor en las propias (0,97–0,99 contra 0,83–0,85) porque conservan la geografía.
- **ARX: casi todos los pacientes son únicos** por los cuasi-identificadores en la real (97–100 %) y en todas las
  salidas: con 162 pacientes, la combinación edad + departamento ya alcanza.
- **Lo que no conservan las sintéticas:** la duración de las recetas (error 54–75 %, en las 6 salidas), y según la
  corrida, los diagnósticos más frecuentes dentro del departamento / provincia mayor, o el reparto por
  departamento / provincia en MOSTLY AI.

## Entorno

- Real: el subconjunto C1u / C1e (162 pacientes). Control para Anonymeter: los 410 pacientes de control de la base
  entera (nunca entraron en el subconjunto).
- Candidatas: B1u / B1e con funciones propias en español y con funciones nativas (salud-anon, puerto 55434); D2
  MOSTLY AI; D3 SDV con y sin restricción.
- Registro «paciente»: sexo, edad, departamento / provincia, prestador, nacionalidad, estado civil; secreto: capítulo
  CIE-10 (la letra) del primer diagnóstico. 150 ataques por métrica.
- 15 consultas de negocio de la clínica, con los umbrales de F1m (error relativo ≤ 20 %, top 10 con ≥ 5
  coincidencias, variación total ≤ 0,2).
- `e3f1_es.py` (esta carpeta) reusa `e3_salud.privacidad`, `e3_salud.riesgo_arx`, `f1_utilidad.comparar` y
  `d2_mostly_salud.integridad`; reglas, registro y consultas en `_bases/conjuntos_es.py`.

```bash
.venv/bin/python pruebas/espanol/E3-F1-evaluacion/e3f1_es.py --pais uy
.venv/bin/python pruebas/espanol/E3-F1-evaluacion/e3f1_es.py --pais es
```

## Resultados

### Uruguay

| Candidata | Reglas violadas | Calidad | Singling out | Linkability | Inference | DCR copias % | Únicos ARX | Consultas |
|---|---|---|---|---|---|---|---|---|
| real (referencia) | 22 | — | — | — | — | — | 1,00 | — |
| B1 funciones propias en español | 46 | 0,74 | 0,14 | 0,25 | 0,99 | 74,7 | 1,00 | 15 de 15 |
| B1 funciones nativas | 496 | 0,70 | 0,13 | 0,23 | 0,85 | 65,4 | 1,00 | 15 de 15 |
| D2 MOSTLY AI | 518 | 0,62 | 0,00 | 0,00 | 0,00 | 0 | 0,99 | 12 de 15 |
| D3 SDV | 626 | 0,63 | 0,07 | 0,00 | 0,01 | 0 | 0,99 | 13 de 15 |
| D3 SDV con restricciones | 485 | 0,63 | 0,08 | 0,01 | 0,01 | 0 | 1,00 | 12 de 15 |

### España

| Candidata | Reglas violadas | Calidad | Singling out | Linkability | Inference | DCR copias % | Únicos ARX | Consultas |
|---|---|---|---|---|---|---|---|---|
| real (referencia) | 18 | — | — | — | — | — | 0,98 | — |
| B1 funciones propias en español | 37 | 0,72 | 0,08 | 0,23 | 0,97 | 72,2 | 0,99 | 15 de 15 |
| B1 funciones nativas | 537 | 0,70 | 0,07 | 0,23 | 0,83 | 64,8 | 0,98 | 15 de 15 |
| D2 MOSTLY AI | 637 | 0,62 | 0,03 | 0,01 | 0,04 | 0 | 1,00 | 13 de 15 |
| D3 SDV | 830 | 0,63 | 0,00 | 0,01 | 0,04 | 0 | 1,00 | 13 de 15 |
| D3 SDV con restricciones | 668 | 0,63 | 0,01 | 0,01 | 0,01 | 0 | 0,99 | 13 de 15 |

Reglas: las 7 de la etapa 6 (fechas, sexo ↔ diagnóstico, embarazo ↔ edad, localidad y código postal ↔
departamento / provincia). Las 22 y 18 de la real son consultas anteriores al nacimiento, un defecto del generador
que B1 hereda tal cual. En B1 con funciones propias, el resto (24 y 19) no son errores: la regla generaliza la
localidad al departamento / provincia («Lavalleja», «Vizcaya»), y el chequeo solo acepta localidades de la lista.

Consultas que no se conservan:

| | Uruguay | España |
|---|---|---|
| D2 MOSTLY AI | diagnósticos más frecuentes, duración de la receta, pacientes por departamento | duración de la receta, pacientes por provincia |
| D3 SDV | pacientes por diagnóstico, duración de la receta | diagnósticos en la provincia mayor, duración de la receta |
| D3 SDV con restricciones | diagnósticos en el departamento mayor, pacientes por diagnóstico, duración de la receta | diagnósticos en la provincia mayor, duración de la receta |

Detalle por consulta: `resultados/uy.md` y `resultados/es.md`.

## Hallazgos

- **Anonimizar columna por columna conserva todo y protege poco; sintetizar protege y pierde coherencia.** Es la
  misma conclusión que con MIMIC y Synthea, ahora con datos en español y en los dos países.
- **El riesgo está en los cuasi-identificadores, no en los identificadores directos:** las funciones en español
  hacen documentos y nombres perfectos, pero no generalizan edad ni geografía. Para bajar la inferencia en una
  salida anonimizada hay que generalizar (ARX, B3) además de enmascarar.
- **La restricción de SDV arregla su regla (receta fin ≥ inicio) y nada más:** la utilidad no mejora.

## Limitaciones

- 162 pacientes: los intervalos de Anonymeter son anchos (en las sintéticas, varias medidas no son concluyentes).
- Secreto elegido por nosotros (capítulo del primer diagnóstico); otro secreto cambia los números de inferencia.
- Las bases son generadas: las correlaciones que hay que conservar son las que puso el generador.

## Evidencia

- `resultados/uy.json`, `es.json` (todas las métricas) y `uy.md`, `es.md` (tablas).
