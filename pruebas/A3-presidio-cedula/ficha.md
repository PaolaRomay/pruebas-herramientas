# A3 — Presidio con un reconocedor de la cédula uruguaya — Detectar

**Quién / cuándo:** Paola, 2026-11-02 y 03 (el script, la corrida y esta ficha se hicieron con Claude Code, a pedido de Paola).
**Fuente de cada dato:** D = documentación, P = prueba propia. Salvo donde dice D, todo es P.

[← Puerta de entrada](../../docs/README.md) · [A1 (Presidio)](../A1-presidio/ficha.md) · [Glosario](../../docs/glosario-y-metodo.md)

## En pocas palabras

- Presidio **no reconoce la cédula uruguaya**: de 200 cédulas válidas (100 sueltas y 100 dentro de una frase), **ninguna** sale como cédula. Las etiqueta como fecha (`DATE_TIME`), licencia de conducir o número bancario de EE. UU. y, pocas veces, como teléfono.
- Con un reconocedor propio de tres formatos, **la validación del dígito verificador es lo que más ayuda**: de 700 números que se le parecen (teléfonos, códigos postales, montos, fechas), las falsas alarmas bajan de **150 a 20** sin perder ninguna cédula válida (recall 1,0).
- Las 20 que quedan son números de 8 dígitos que **pasan el dígito por azar** (13 % de 150, cuando se esperaba cerca de 10 %). Sin puntos ni guion, una cédula es indistinguible de cualquier número de 8 dígitos.
- La validación **descarta las cédulas con un error de tipeo** (0 de 100 detectadas), que siguen siendo un dato personal. Es un costo, no un defecto de implementación.
- Las **palabras de contexto de Presidio se buscan como subcadenas**: la palabra `ci` se activa con «operación», «precio», «especial» y «oficina». Sin validación, eso produjo 36 falsas alarmas (justo las 36 frases con «Número de operación»); sacando `ci` de la lista desaparecen. Se comprobó con pruebas, no leyendo el código de Presidio.
- Sobre las columnas reales de Pagila (5.331 valores, sin cédulas): **0 falsas alarmas** en todas las variantes.

## Entorno

- Equipo: Mac M1 (arm64), 8 GB de RAM, macOS 26.1. Python 3.11.17.
- Herramienta: presidio-analyzer 2.2.364, spaCy 3.8.16, modelo `en_core_web_lg` 3.8.0, pandas 3.0.6. Versiones exactas en `requirements.lock.txt`.
- **Idioma de análisis `en`**: no hay un modelo en español instalado. Para este reconocedor no importa (usa solo patrones), pero sí para las palabras de contexto, que se buscan sobre el texto tal cual.
- Datos:
  - **Conjunto etiquetado y reproducible** (`datos/a3_conjunto_etiquetado.csv`, semilla 2026): 1.800 muestras. Cada valor se prueba **suelto** (como en una columna) y **dentro de una frase en español** (como en un texto libre).
    - 100 cédulas válidas, en tres formatos (`1.234.567-2`, `1234567-2`, `12345672`);
    - 700 negativos que se le parecen: 100 de cada una de teléfonos móviles, teléfonos fijos de 8 dígitos, códigos postales, montos (`1.234.567,89`), fechas `27/10/2026`, fechas ISO y números de 8 dígitos al azar;
    - 100 cédulas con el dígito verificador mal (informativo, no entra en precisión ni recall).
  - **Columnas reales de Pagila** como material negativo: 29 columnas, hasta 200 valores por columna (5.331 en total). Pagila no tiene cédulas.
- Script: `a3_cedula.py` (esta carpeta). Dígito verificador: pesos 2-9-8-7-6-3-4 sobre los 7 dígitos (se comprobó contra `1.234.567-2`).

## Qué se midió y resultado

Métricas del plan para «Detectar»: TP, FP, FN, precisión, recall y F1. Un valor cuenta como detectado si Presidio lo marca como `UY_CI`. Umbral de score 0,4 (los de 0 y 0,6, en `resultados/`):

| Variante | Suelta: precisión / recall / F1 | En frase: precisión / recall / F1 | CI con error de tipeo detectadas (suelta / frase) |
|---|---|---|---|
| V0 Presidio por defecto | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 |
| V1 regex, sin validar, sin contexto | 1,00 / 0,67 / 0,80 | 1,00 / 0,67 / 0,80 | 67 / 67 |
| V2 regex, sin validar, contexto con `ci` | 1,00 / 0,67 / 0,80 | 0,70 / 0,84 / 0,76 | 67 / 84 |
| V3 regex, sin validar, contexto sin `ci` | 1,00 / 0,67 / 0,80 | 1,00 / 0,76 / 0,86 | 67 / 78 |
| V4 regex + dígito verificador, sin contexto | 0,83 / 1,00 / 0,91 | 0,83 / 1,00 / 0,91 | 0 / 0 |
| V5 regex + dígito verificador, contexto con `ci` | 0,83 / 1,00 / 0,91 | 0,83 / 1,00 / 0,91 | 0 / 0 |

- **Sin validar y a umbral 0,4** (V1), el formato sin puntos ni guion (puntaje 0,1) queda **siempre** por debajo: se pierden las 33 cédulas de ese formato (recall 0,67). Con umbral 0 se detectan todas, pero la precisión cae a 0,40 (150 falsas alarmas: los 100 números de 8 dígitos al azar y la mitad de los teléfonos fijos).
- **Con validación (V4, V5)**, una cédula válida llega siempre a puntaje 1,0, así que el contexto ya no cambia nada: V4 y V5 dan lo mismo y el umbral tampoco influye.
- **Falsas alarmas con validación:** 13 números de 8 dígitos al azar y 7 teléfonos fijos sin separadores (los que casualmente pasan el dígito).
- **Qué le pone Presidio por defecto** a las cédulas válidas (200 muestras, umbral 0): `DATE_TIME` 73, `US_DRIVER_LICENSE` 32, `US_BANK_NUMBER` 30, `PHONE_NUMBER` 5, `PERSON` 1; 59 no reciben ninguna etiqueta.
- **Tiempo:** unos 3,5 s por variante para las 1.800 muestras (cerca de 2 ms por muestra).

## Esfuerzo

- Horas hasta la primera corrida: *(completar)*.
- Problemas encontrados:
  - La primera versión del patrón marcaba **fragmentos de 8 dígitos dentro de los UUID** de `customer.uuid` (por ejemplo `…ede97128601b`), porque solo excluía dígitos y signos alrededor del número, no letras. Se corrigió con límites de palabra.
  - Una coma o punto pegado al número («con cédula 12345678, pidió…») impedía detectarlo. Se corrigió: solo se excluye cuando es separador decimal o de miles.
  - La palabra de contexto `ci` coincide con subcadenas de otras palabras (ver arriba).
  - Hay que registrar el reconocedor en el idioma de análisis (`en`); sin modelo en español no se puede probar el análisis en español.

## Hallazgos

- **Limitaciones vistas en la práctica:**
  - Presidio por defecto no sirve para este identificador local: no solo no lo detecta, lo confunde con fechas y números de documentos de EE. UU. (consistente con lo visto en A1 con los teléfonos sin separadores).
  - Un reconocedor propio es poco trabajo (unas 25 líneas), pero **la calidad depende de decisiones de diseño**: formatos, límites de palabra, puntajes y validación.
  - **Validar el dígito reduce las falsas alarmas, pero deja pasar el error de tipeo.** Hay que decidir qué cuesta más: una fuga (no marcar una cédula mal tipeada) o ruido (marcar de más).
  - El formato sin puntos ni guion es **ambiguo por naturaleza**: cerca de 1 de cada 10 números de 8 dígitos pasa el dígito. Con solo el valor no se resuelve; hace falta el nombre de la columna o una revisión.
  - **Las palabras de contexto cortas son un riesgo** (se buscan como subcadenas). Conviene usar palabras largas o patrones, no siglas de dos letras.
- **Requisitos que surgen para el sistema:**
  - Los **formatos locales** (cédula, y los teléfonos de A1) necesitan reconocedores propios con validación de dígito, versionados y probados con un conjunto etiquetado como este.
  - Tratar la salida del reconocedor en **dos niveles**: «válida» (confianza alta) y «con forma de cédula pero sin dígito válido» (a revisar), en lugar de elegir una sola variante.
  - Combinar con el **nombre de la columna** (A6): una columna llamada `ci` o `documento` resuelve la ambigüedad del formato plano.
- **Qué no cubre esta prueba:** las cédulas de menos de 7 dígitos (más antiguas) no están contempladas; los datos son sintéticos; no se probó texto libre real ni análisis con modelo en español; no se probaron teléfonos sin separadores (el hallazgo de A1), que se puede abordar con el mismo método.

## Evidencia

- `resultados/a3_resumen.md`: entorno, tablas completas y tiempos.
- `resultados/a3_resultados.csv`: una fila por variante, conjunto y umbral.
- `resultados/a3_falsas_alarmas_por_categoria.csv`, `a3_recall_por_formato.csv`, `a3_pagila_falsas_alarmas.csv`.
- `datos/a3_conjunto_etiquetado.csv`: el conjunto de prueba (se regenera con la misma semilla).

## Opcional

- **Reproducibilidad:** con la misma semilla, una segunda corrida dio exactamente los mismos cuatro CSV de resultados.
- **Cómo repetirlo:** `python pruebas/A3-presidio-cedula/a3_cedula.py` (con el entorno activado y la base levantada).
