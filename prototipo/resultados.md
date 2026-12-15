# Prototipo: resultados por flujo y base (generado por comparar.py)

| Medición | f01 · clinica_uy | f01 · clinica_es | f01 · mimic | f01 · synthea | f02 · clinica_uy | f02 · clinica_es | f02 · mimic | f02 · synthea | f02b · clinica_uy | f02b · clinica_es | f02b · mimic | f02b · synthea | f05 · clinica_uy | f05 · clinica_es | f05 · mimic | f05 · synthea |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Detección: F1 (precisión / exhaustividad) | 0.932 (0.891 / 0.976) | 0.935 (0.896 / 0.977) | 0.857 (0.909 / 0.81) | 0.823 (0.799 / 0.849) | 0.932 (0.891 / 0.976) | 0.935 (0.896 / 0.977) | 0.857 (0.909 / 0.81) | 0.823 (0.799 / 0.849) | 0.932 (0.891 / 0.976) | 0.935 (0.896 / 0.977) | 0.857 (0.909 / 0.81) | 0.823 (0.799 / 0.849) | 0.932 (0.891 / 0.976) | 0.935 (0.896 / 0.977) | 0.857 (0.909 / 0.81) | 0.823 (0.799 / 0.849) |
| Columnas sensibles que no se aprobaron | 1 | 1 | 47 | 24 | 1 | 1 | 47 | 24 | 1 | 1 | 47 | 24 | 1 | 1 | 47 | 24 |
| Texto libre marcado | observaciones | observaciones | ninguno | ninguno | observaciones | observaciones | ninguno | ninguno | observaciones | observaciones | ninguno | ninguno | observaciones | observaciones | ninguno | ninguno |
| Relaciones no declaradas encontradas | 6 de 6 | 6 de 6 | 20 de 25 (+3 fuera de la verdad) | 40 de 40 (+2 fuera de la verdad) | 6 de 6 | 6 de 6 | 20 de 25 (+3 fuera de la verdad) | 40 de 40 (+2 fuera de la verdad) | 6 de 6 | 6 de 6 | 20 de 25 (+3 fuera de la verdad) | 40 de 40 (+2 fuera de la verdad) | 6 de 6 | 6 de 6 | 20 de 25 (+3 fuera de la verdad) | 40 de 40 (+2 fuera de la verdad) |
| Subconjunto: pacientes / filas | 162 / 3167 | 162 / 3499 | 47 / 639942 | 85 / 102558 | 162 / 3167 | 162 / 3499 | 47 / 639942 | 85 / 102558 | 162 / 3167 | 162 / 3499 | 47 / 639942 | 85 / 102558 | 162 / 3167 | 162 / 3499 | 47 / 639942 | 85 / 102558 |
| Pacientes de control adentro | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Reglas generadas (propagadas por relaciones) | 35 (2) | 35 (3) | 124 (3) | 117 (5) | — (—) | — (—) | — (—) | — (—) | — (—) | — (—) | — (—) | — (—) | 35 (2) | 35 (3) | 124 (3) | 117 (5) |
| Fragmentos de texto reemplazados | 808 | 872 | — | — | — | — | — | — | — | — | — | — | 808 | 872 | — | — |
| ARX: cuasi-identificadores generalizados / a «*» / pacientes suprimidos | — | — | — | — | — | — | — | — | — | — | — | — | 4 de 7 / 4 / 10 de 162 | 6 de 9 / 6 / 12 de 162 | 6 de 9 / 6 / 4 de 47 | 8 de 11 / 8 / 0 de 85 |
| Síntesis: filas reales → sintéticas / columnas posprocesadas | — | — | — | — | 2122 → 2073 / 5 | 2306 → 2326 / 5 | 50044 → 28088 / 0 | 39115 → 29982 / 0 | 2122 → 2073 / 5 | 2306 → 2326 / 5 | 50044 → 28088 / 0 | 39115 → 29982 / 0 | — | — | — | — |
| Corrección por reglas declaradas: filas corregidas / borradas | — | — | — | — | — | — | — | — | 621 / 4 | 698 / 24 | 317 / 0 | 22809 / 0 | — | — | — | — |
| Integridad (huérfanas + PK repetidas) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Reglas de negocio violadas (real) | 22 (22) | 18 (18) | 0 (0) | 36 (36) | 417 (22) | 559 (18) | 210 (0) | 23771 (36) | 0 (22) | 0 (18) | 0 (0) | 0 (36) | 0 (22) | 0 (18) | 0 (0) | 36 (36) |
| Utilidad: consultas que se conservan | 15 de 15 | 15 de 15 | 17 de 17 | 14 de 14 | 12 de 15 | 13 de 15 | 6 de 17 | 10 de 14 | 11 de 15 | 12 de 15 | 6 de 17 | 9 de 14 | 13 de 15 | 12 de 15 | 15 de 17 | 13 de 14 |
| Calidad (SDMetrics) | 0.739 | 0.722 | 0.99 | 0.938 | 0.612 | 0.636 | 0.714 | 0.752 | 0.614 | 0.637 | 0.713 | 0.76 | 0.652 | 0.542 | 0.744 | 0.843 |
| Riesgo: singling out / linkability / inference | 0.13 / 0.262 / 0.986 | 0.075 / 0.228 / 0.979 | 0.886 / 0.279 / 0.879 | 0.28 / 0.306 / 0.972 | 0.037 / 0.0 / 0.0 | 0.017 / 0.007 / 0.014 | 0.133 / 0.059 / 0.0 | 0.0 / 0.0 / 0.0 | 0.037 / 0.0 / 0.0 | 0.017 / 0.0 / 0.054 | 0.157 / 0.0 / 0.0 | 0.0 / 0.035 / 0.0 | 0.0 / 0.0 / 0.393 | 0.0 / 0.0 / 0.044 | 0.26 / 0.0 / 0.063 | 0.026 / 0.0 / 0.091 |
| Identificadores con > 5 % de filas sin cambiar | 0 de 21 | 0 de 21 | 13 de 89 | 9 de 64 | — | — | — | — | — | — | — | — | 0 de 21 | 0 de 21 | 13 de 89 | 9 de 64 |
| Veredicto | **rechazada** | **rechazada** | **rechazada** | **rechazada** | **rechazada** | **rechazada** | **rechazada** | **rechazada** | **rechazada** | **entregada** | **rechazada** | **rechazada** | **entregada** | **entregada** | **entregada** | **entregada** |
| Tiempo total (min) | 4.7 | 5.9 | 33.2 | 20.1 | 5.5 | 6.5 | 52.3 | 22.5 | 5.6 | 6.5 | 52.3 | 22.5 | 4.7 | 5.1 | 33.1 | 20.3 |
