# Prototipo: resultados por flujo y base (generado por comparar.py)

| Medición | f01 · clinica_uy | f01 · clinica_es | f01 · mimic | f01 · synthea |
|---|---|---|---|---|
| Detección: F1 (precisión / exhaustividad) | 0.932 (0.891 / 0.976) | 0.935 (0.896 / 0.977) | 0.857 (0.909 / 0.81) | 0.823 (0.799 / 0.849) |
| Columnas sensibles que no se aprobaron | 1 | 1 | 47 | 24 |
| Texto libre marcado | observaciones | observaciones | ninguno | ninguno |
| Relaciones no declaradas encontradas | 6 de 6 | 6 de 6 | 20 de 25 (+3 fuera de la verdad) | 40 de 40 (+2 fuera de la verdad) |
| Subconjunto: pacientes / filas | 162 / 3167 | 162 / 3499 | 47 / 639942 | 85 / 102558 |
| Pacientes de control adentro | 0 | 0 | 0 | 0 |
| Reglas generadas (propagadas por relaciones) | 35 (2) | 35 (3) | 124 (3) | 117 (5) |
| Fragmentos de texto reemplazados | 808 | 872 | — | — |
| Integridad (huérfanas + PK repetidas) | 0 | 0 | 0 | 0 |
| Reglas de negocio violadas (real) | 22 (22) | 18 (18) | 0 (0) | 36 (36) |
| Utilidad: consultas que se conservan | 15 de 15 | 15 de 15 | 17 de 17 | 14 de 14 |
| Calidad (SDMetrics) | 0.739 | 0.722 | 0.99 | 0.938 |
| Riesgo: singling out / linkability / inference | 0.13 / 0.262 / 0.986 | 0.075 / 0.228 / 0.979 | 0.886 / 0.279 / 0.879 | 0.28 / 0.306 / 0.972 |
| Identificadores con > 5 % de filas sin cambiar | 0 de 21 | 0 de 21 | 13 de 89 | 9 de 64 |
| Veredicto | **rechazada** | **rechazada** | **rechazada** | **rechazada** |
| Tiempo total (min) | 4.7 | 5.9 | 33.2 | 20.1 |
