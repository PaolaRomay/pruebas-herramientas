# E3 / F1 — UY (generado por e3f1_es.py)

| Candidata | Reglas violadas | Calidad | Singling out | Linkability | Inference | DCR copias % | Únicos ARX | Consultas que se conservan |
|---|---|---|---|---|---|---|---|---|
| real (referencia) | 22 | — | — | — | — | — | 1.0 | — |
| B1 anonimizada, funciones propias en español | 46 | 0.74 | 0.137 | 0.252 | 0.987 | 74.7 | 1.0 | 15 de 15 |
| B1 anonimizada, funciones nativas | 496 | 0.704 | 0.132 | 0.232 | 0.852 | 65.4 | 1.0 | 15 de 15 |
| D2 sintética, MOSTLY AI | 518 | 0.616 | 0.003 | 0.0 | 0.0 | 0.0 | 0.988 | 12 de 15 |
| D3 sintética, SDV | 626 | 0.627 | 0.07 | 0.0 | 0.014 | 0.0 | 0.988 | 13 de 15 |
| D3 sintética, SDV con restricciones | 485 | 0.628 | 0.084 | 0.007 | 0.007 | 0.0 | 1.0 | 12 de 15 |

## Utilidad por consulta

| Consulta | B1 anonimizada, funciones propias en español | B1 anonimizada, funciones nativas | D2 sintética, MOSTLY AI | D3 sintética, SDV | D3 sintética, SDV con restricciones |
|---|---|---|---|---|---|
| Diagnósticos más frecuentes (top 10 CIE-10) | ✓ 10/10 | ✓ 10/10 | ✗ 3/10 | ✓ 6/10 | ✓ 7/10 |
| Diagnósticos más frecuentes en el departamento con más pacientes (top 10) | ✓ 10/10 | ✓ 10/10 | ✓ 5/10 | ✓ 6/10 | ✗ 3/10 |
| Pacientes por diagnóstico (top 10) | ✓ 10/10 | ✓ 10/10 | ✓ 5/10 | ✗ 4/10 | ✗ 3/10 |
| Medicamentos más recetados (top 10) | ✓ 10/10 | ✓ 10/10 | ✓ 9/10 | ✓ 9/10 | ✓ 9/10 |
| Consultas por centro (top 10) | ✓ 10/10 | ✓ 10/10 | ✓ 6/10 | ✓ 7/10 | ✓ 7/10 |
| Consultas por paciente (media) | ✓ 0% | ✓ 0% | ✓ 5% | ✓ 0% | ✓ 0% |
| Recetas por paciente (media) | ✓ 0% | ✓ 0% | ✓ 2% | ✓ 0% | ✓ 0% |
| Diagnósticos por consulta (media) | ✓ 0% | ✓ 0% | ✓ 3% | ✓ 0% | ✓ 0% |
| Duración media de la receta (días) | ✓ 0% | ✓ 10% | ✗ 52% | ✗ 75% | ✗ 54% |
| Edad mediana | ✓ 0% | ✓ 0% | ✓ 2% | ✓ 2% | ✓ 16% |
| Pacientes por departamento | ✓ VT 0.00 | ✓ VT 0.00 | ✗ VT 0.37 | ✓ VT 0.09 | ✓ VT 0.11 |
| Pacientes por sexo | ✓ VT 0.00 | ✓ VT 0.00 | ✓ VT 0.01 | ✓ VT 0.08 | ✓ VT 0.02 |
| Pacientes por prestador | ✓ VT 0.00 | ✓ VT 0.00 | ✓ VT 0.15 | ✓ VT 0.10 | ✓ VT 0.14 |
| Motivos de consulta | ✓ VT 0.00 | ✓ VT 0.00 | ✓ VT 0.10 | ✓ VT 0.12 | ✓ VT 0.17 |
| Consultas por mes del año | ✓ VT 0.08 | ✓ VT 0.09 | ✓ VT 0.05 | ✓ VT 0.09 | ✓ VT 0.10 |
