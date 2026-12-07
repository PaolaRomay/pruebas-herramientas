# Etapa 2: detección en texto libre (resumen generado por evaluar.py)

Mejor umbral por herramienta y configuración, según el F1 de caracteres.

## uy

| Herramienta | Config | Umbral | F1 exacto | P / R parcial | P / R caracteres | F1 caracteres | Alarmas sin datos | s/doc |
|---|---|---|---|---|---|---|---|---|
| llm | gemma | 0 | 0.89 | 0.90 / 1.00 | 0.95 / 1.00 | **0.97** | 26/171 | 4.67 |
| gliner2 | es | 0.3 | 0.85 | 0.86 / 0.98 | 0.92 / 0.96 | **0.94** | 41/171 | 0.05 |
| presidio | es_pais | 0 | 0.76 | 0.86 / 0.93 | 0.92 / 0.89 | **0.91** | 18/171 | 0.02 |
| presidio | es_defecto | 0 | 0.71 | 0.86 / 0.85 | 0.92 / 0.83 | **0.87** | 10/171 | 0.01 |
| presidio | en_defecto | 0 | 0.37 | 0.48 / 0.86 | 0.41 / 0.83 | **0.55** | 161/171 | 0.01 |

## es

| Herramienta | Config | Umbral | F1 exacto | P / R parcial | P / R caracteres | F1 caracteres | Alarmas sin datos | s/doc |
|---|---|---|---|---|---|---|---|---|
| llm | gemma | 0 | 0.89 | 0.91 / 1.00 | 0.95 / 1.00 | **0.98** | 17/161 | 4.11 |
| gliner2 | es | 0.3 | 0.89 | 0.85 / 0.97 | 0.92 / 0.94 | **0.93** | 44/161 | 0.05 |
| presidio | es_pais | 0 | 0.65 | 0.81 / 0.92 | 0.85 / 0.88 | **0.87** | 11/161 | 0.02 |
| presidio | es_defecto | 0 | 0.59 | 0.80 / 0.83 | 0.84 / 0.82 | **0.83** | 12/161 | 0.01 |
| presidio | en_defecto | 0 | 0.35 | 0.54 / 0.87 | 0.43 / 0.84 | **0.57** | 149/161 | 0.01 |

## meddocan100

| Herramienta | Config | Umbral | F1 exacto | P / R parcial | P / R caracteres | F1 caracteres | Alarmas sin datos | s/doc |
|---|---|---|---|---|---|---|---|---|
| llm | gemma | 0 | 0.86 | 0.98 / 0.90 | 0.97 / 0.95 | **0.96** | — | 43.94 |
| gliner2 | es | 0.7 | 0.80 | 0.94 / 0.77 | 0.93 / 0.79 | **0.86** | — | 1.38 |
| presidio | es_defecto | 0.4 | 0.39 | 0.57 / 0.60 | 0.59 / 0.68 | **0.63** | — | 0.16 |
| presidio | es_pais | 0.4 | 0.39 | 0.57 / 0.60 | 0.59 / 0.67 | **0.63** | — | 0.17 |
| presidio | en_defecto | 0 | 0.31 | 0.40 / 0.69 | 0.28 / 0.66 | **0.39** | — | 0.1 |

## meddocan

| Herramienta | Config | Umbral | F1 exacto | P / R parcial | P / R caracteres | F1 caracteres | Alarmas sin datos | s/doc |
|---|---|---|---|---|---|---|---|---|
| gliner2 | es | 0.7 | 0.80 | 0.94 / 0.76 | 0.93 / 0.79 | **0.86** | — | 1.38 |
| presidio | es_defecto | 0.4 | 0.39 | 0.57 / 0.59 | 0.59 / 0.68 | **0.63** | — | 0.16 |
| presidio | es_pais | 0.4 | 0.39 | 0.57 / 0.59 | 0.59 / 0.67 | **0.63** | — | 0.17 |
| presidio | en_defecto | 0 | 0.31 | 0.39 / 0.68 | 0.27 / 0.64 | **0.38** | — | 0.1 |

