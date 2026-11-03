# A3: reconocedor de cédula uruguaya en Presidio

Corrida: 2026-11-02 23:59

## Entorno

- Equipo: arm64, macOS 26.1, Python 3.11.17
- presidio-analyzer 2.2.364, spaCy 3.8.16, modelo en_core_web_lg 3.8.0, pandas 3.0.6
- Conjunto etiquetado: 1800 muestras, semilla 2026; idioma de análisis `en` (no hay modelo en español instalado)
- Falsas alarmas sobre Pagila: 200 valores por columna, 29 columnas, 5331 valores

## Resultados (precisión y recall sobre positivos válidos y negativos; la cédula mal digitada va aparte)

| Variante | Conjunto | Umbral | TP | FP | FN | Precisión | Recall | F1 | CI mal digitadas detectadas |
|---|---|---|---|---|---|---|---|---|---|
| V0 Presidio por defecto | columna | 0.0 | 0 | 0 | 100 | 0.0 | 0.0 | 0.0 | 0/100 |
| V0 Presidio por defecto | texto | 0.0 | 0 | 0 | 100 | 0.0 | 0.0 | 0.0 | 0/100 |
| V0 Presidio por defecto | columna | 0.4 | 0 | 0 | 100 | 0.0 | 0.0 | 0.0 | 0/100 |
| V0 Presidio por defecto | texto | 0.4 | 0 | 0 | 100 | 0.0 | 0.0 | 0.0 | 0/100 |
| V0 Presidio por defecto | columna | 0.6 | 0 | 0 | 100 | 0.0 | 0.0 | 0.0 | 0/100 |
| V0 Presidio por defecto | texto | 0.6 | 0 | 0 | 100 | 0.0 | 0.0 | 0.0 | 0/100 |
| V1 regex sin dígito, sin contexto | columna | 0.0 | 100 | 150 | 0 | 0.4 | 1.0 | 0.571 | 100/100 |
| V1 regex sin dígito, sin contexto | texto | 0.0 | 100 | 150 | 0 | 0.4 | 1.0 | 0.571 | 100/100 |
| V1 regex sin dígito, sin contexto | columna | 0.4 | 67 | 0 | 33 | 1.0 | 0.67 | 0.802 | 67/100 |
| V1 regex sin dígito, sin contexto | texto | 0.4 | 67 | 0 | 33 | 1.0 | 0.67 | 0.802 | 67/100 |
| V1 regex sin dígito, sin contexto | columna | 0.6 | 34 | 0 | 66 | 1.0 | 0.34 | 0.507 | 34/100 |
| V1 regex sin dígito, sin contexto | texto | 0.6 | 34 | 0 | 66 | 1.0 | 0.34 | 0.507 | 34/100 |
| V2 regex sin dígito, contexto con «ci» | columna | 0.0 | 100 | 150 | 0 | 0.4 | 1.0 | 0.571 | 100/100 |
| V2 regex sin dígito, contexto con «ci» | texto | 0.0 | 100 | 150 | 0 | 0.4 | 1.0 | 0.571 | 100/100 |
| V2 regex sin dígito, contexto con «ci» | columna | 0.4 | 67 | 0 | 33 | 1.0 | 0.67 | 0.802 | 67/100 |
| V2 regex sin dígito, contexto con «ci» | texto | 0.4 | 84 | 36 | 16 | 0.7 | 0.84 | 0.764 | 84/100 |
| V2 regex sin dígito, contexto con «ci» | columna | 0.6 | 34 | 0 | 66 | 1.0 | 0.34 | 0.507 | 34/100 |
| V2 regex sin dígito, contexto con «ci» | texto | 0.6 | 50 | 0 | 50 | 1.0 | 0.5 | 0.667 | 50/100 |
| V3 regex sin dígito, contexto sin «ci» | columna | 0.0 | 100 | 150 | 0 | 0.4 | 1.0 | 0.571 | 100/100 |
| V3 regex sin dígito, contexto sin «ci» | texto | 0.0 | 100 | 150 | 0 | 0.4 | 1.0 | 0.571 | 100/100 |
| V3 regex sin dígito, contexto sin «ci» | columna | 0.4 | 67 | 0 | 33 | 1.0 | 0.67 | 0.802 | 67/100 |
| V3 regex sin dígito, contexto sin «ci» | texto | 0.4 | 76 | 0 | 24 | 1.0 | 0.76 | 0.864 | 78/100 |
| V3 regex sin dígito, contexto sin «ci» | columna | 0.6 | 34 | 0 | 66 | 1.0 | 0.34 | 0.507 | 34/100 |
| V3 regex sin dígito, contexto sin «ci» | texto | 0.6 | 42 | 0 | 58 | 1.0 | 0.42 | 0.592 | 46/100 |
| V4 regex con dígito, sin contexto | columna | 0.0 | 100 | 20 | 0 | 0.833 | 1.0 | 0.909 | 0/100 |
| V4 regex con dígito, sin contexto | texto | 0.0 | 100 | 20 | 0 | 0.833 | 1.0 | 0.909 | 0/100 |
| V4 regex con dígito, sin contexto | columna | 0.4 | 100 | 20 | 0 | 0.833 | 1.0 | 0.909 | 0/100 |
| V4 regex con dígito, sin contexto | texto | 0.4 | 100 | 20 | 0 | 0.833 | 1.0 | 0.909 | 0/100 |
| V4 regex con dígito, sin contexto | columna | 0.6 | 100 | 20 | 0 | 0.833 | 1.0 | 0.909 | 0/100 |
| V4 regex con dígito, sin contexto | texto | 0.6 | 100 | 20 | 0 | 0.833 | 1.0 | 0.909 | 0/100 |
| V5 regex con dígito, contexto con «ci» | columna | 0.0 | 100 | 20 | 0 | 0.833 | 1.0 | 0.909 | 0/100 |
| V5 regex con dígito, contexto con «ci» | texto | 0.0 | 100 | 20 | 0 | 0.833 | 1.0 | 0.909 | 0/100 |
| V5 regex con dígito, contexto con «ci» | columna | 0.4 | 100 | 20 | 0 | 0.833 | 1.0 | 0.909 | 0/100 |
| V5 regex con dígito, contexto con «ci» | texto | 0.4 | 100 | 20 | 0 | 0.833 | 1.0 | 0.909 | 0/100 |
| V5 regex con dígito, contexto con «ci» | columna | 0.6 | 100 | 20 | 0 | 0.833 | 1.0 | 0.909 | 0/100 |
| V5 regex con dígito, contexto con «ci» | texto | 0.6 | 100 | 20 | 0 | 0.833 | 1.0 | 0.909 | 0/100 |

## Falsas alarmas sobre Pagila (columnas reales, sin cédulas)

| Variante | Umbral | Valores marcados como cédula |
|---|---|---|
| V1 regex sin dígito, sin contexto | 0.0 | 0 |
| V1 regex sin dígito, sin contexto | 0.4 | 0 |
| V1 regex sin dígito, sin contexto | 0.6 | 0 |
| V2 regex sin dígito, contexto con «ci» | 0.0 | 0 |
| V2 regex sin dígito, contexto con «ci» | 0.4 | 0 |
| V2 regex sin dígito, contexto con «ci» | 0.6 | 0 |
| V3 regex sin dígito, contexto sin «ci» | 0.0 | 0 |
| V3 regex sin dígito, contexto sin «ci» | 0.4 | 0 |
| V3 regex sin dígito, contexto sin «ci» | 0.6 | 0 |
| V4 regex con dígito, sin contexto | 0.0 | 0 |
| V4 regex con dígito, sin contexto | 0.4 | 0 |
| V4 regex con dígito, sin contexto | 0.6 | 0 |
| V5 regex con dígito, contexto con «ci» | 0.0 | 0 |
| V5 regex con dígito, contexto con «ci» | 0.4 | 0 |
| V5 regex con dígito, contexto con «ci» | 0.6 | 0 |

## Presidio por defecto sobre las cédulas válidas: qué etiqueta les pone (umbral 0.0)

DATE_TIME: 73, US_DRIVER_LICENSE: 32, US_BANK_NUMBER: 30, PHONE_NUMBER: 5, PERSON: 1

## Tiempo de análisis (todas las muestras)

V0 Presidio por defecto: 3.5 s, V1 regex sin dígito, sin contexto: 3.6 s, V2 regex sin dígito, contexto con «ci»: 3.4 s, V3 regex sin dígito, contexto sin «ci»: 3.2 s, V4 regex con dígito, sin contexto: 3.6 s, V5 regex con dígito, contexto con «ci»: 3.3 s

Detalle: `a3_resultados.csv`, `a3_falsas_alarmas_por_categoria.csv`, `a3_recall_por_formato.csv`, `a3_pagila_falsas_alarmas.csv`. Datos: `../datos/a3_conjunto_etiquetado.csv`.
