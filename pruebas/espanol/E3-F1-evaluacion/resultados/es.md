# E3 / F1 — ES (generado por e3f1_es.py)

| Candidata | Reglas violadas | Calidad | Singling out | Linkability | Inference | DCR copias % | Únicos ARX | Consultas que se conservan |
|---|---|---|---|---|---|---|---|---|
| real (referencia) | 18 | — | — | — | — | — | 0.975 | — |
| B1 anonimizada, funciones propias en español | 37 | 0.721 | 0.077 | 0.232 | 0.972 | 72.2 | 0.988 | 15 de 15 |
| B1 anonimizada, funciones nativas | 537 | 0.703 | 0.07 | 0.232 | 0.833 | 64.8 | 0.975 | 15 de 15 |
| D2 sintética, MOSTLY AI | 637 | 0.618 | 0.033 | 0.007 | 0.035 | 0.0 | 1.0 | 13 de 15 |
| D3 sintética, SDV | 830 | 0.633 | 0.003 | 0.007 | 0.041 | 0.0 | 1.0 | 13 de 15 |
| D3 sintética, SDV con restricciones | 668 | 0.632 | 0.01 | 0.007 | 0.014 | 0.0 | 0.988 | 13 de 15 |

## Utilidad por consulta

| Consulta | B1 anonimizada, funciones propias en español | B1 anonimizada, funciones nativas | D2 sintética, MOSTLY AI | D3 sintética, SDV | D3 sintética, SDV con restricciones |
|---|---|---|---|---|---|
| Diagnósticos más frecuentes (top 10 CIE-10) | ✓ 10/10 | ✓ 10/10 | ✓ 5/10 | ✓ 7/10 | ✓ 6/10 |
| Diagnósticos más frecuentes en la provincia con más pacientes (top 10) | ✓ 10/10 | ✓ 10/10 | ✓ 5/10 | ✗ 4/10 | ✗ 1/10 |
| Pacientes por diagnóstico (top 10) | ✓ 10/10 | ✓ 10/10 | ✓ 5/10 | ✓ 5/10 | ✓ 5/10 |
| Medicamentos más recetados (top 10) | ✓ 10/10 | ✓ 10/10 | ✓ 5/10 | ✓ 8/10 | ✓ 7/10 |
| Consultas por centro (top 10) | ✓ 10/10 | ✓ 10/10 | ✓ 8/10 | ✓ 8/10 | ✓ 8/10 |
| Consultas por paciente (media) | ✓ 0% | ✓ 0% | ✓ 3% | ✓ 0% | ✓ 0% |
| Recetas por paciente (media) | ✓ 0% | ✓ 0% | ✓ 1% | ✓ 0% | ✓ 0% |
| Diagnósticos por consulta (media) | ✓ 0% | ✓ 0% | ✓ 2% | ✓ 0% | ✓ 0% |
| Duración media de la receta (días) | ✓ 0% | ✓ 4% | ✗ 102% | ✗ 85% | ✗ 80% |
| Edad mediana | ✓ 0% | ✓ 0% | ✓ 1% | ✓ 3% | ✓ 10% |
| Pacientes por provincia | ✓ VT 0.00 | ✓ VT 0.00 | ✗ VT 0.25 | ✓ VT 0.12 | ✓ VT 0.12 |
| Pacientes por sexo | ✓ VT 0.00 | ✓ VT 0.00 | ✓ VT 0.05 | ✓ VT 0.09 | ✓ VT 0.03 |
| Pacientes por prestador | ✓ VT 0.00 | ✓ VT 0.00 | ✓ VT 0.03 | ✓ VT 0.07 | ✓ VT 0.09 |
| Motivos de consulta | ✓ VT 0.00 | ✓ VT 0.00 | ✓ VT 0.08 | ✓ VT 0.14 | ✓ VT 0.13 |
| Consultas por mes del año | ✓ VT 0.08 | ✓ VT 0.06 | ✓ VT 0.06 | ✓ VT 0.09 | ✓ VT 0.10 |
