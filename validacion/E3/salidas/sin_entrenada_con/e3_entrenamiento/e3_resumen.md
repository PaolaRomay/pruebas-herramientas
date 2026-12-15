# E3: evaluación de `e3_entrenamiento` (sintetica)

Corrida: 2026-12-08 21:47

## Entorno

- Equipo: arm64, macOS 26.1, Python 3.11.17
- PostgreSQL 16.4 (Debian 16.4-1.pgdg120+2) (contenedor `pagila-db`). Restricciones: base común `pagila` (pagila-v4.0.0)
- sdv 1.32.1, sdmetrics 0.25.0, anonymeter 1.1.0, pandas 3.0.6, numpy 1.26.4
- Candidata: `e3_entrenamiento`, tipo `sintetica`
- Control: 200 clientes (20%), semilla `e3`; ataques de Anonymeter: hasta 500
- Tiempo: privacidad 8 s

## 3. Privacidad

Registro «persona» (customer + address + city + country, 11 atributos). Original sin control: 799 filas; control: 200; candidata: 799.

**Anonymeter.** Riesgo = cuánto mejor le va al ataque contra los datos originales que contra el control (0 = nada, 1 = total). «Tasa azar» es un ataque que adivina sin mirar la candidata.

| ataque | detalle | n_ataques | riesgo | ic95 | tasa_ataque | tasa_azar | tasa_control | nota |
|---|---|---|---|---|---|---|---|---|
| singling out | univariado | 200 | 0.990 | 0.981–1.000 | 0.991 | 0.372 | 0.011 |  |
| singling out | multivariado (3 columnas) | 200 | 0.990 | 0.981–1.000 | 0.991 | 0.265 | 0.009 |  |
| linkability | first_name+last_name+email | district+postal_code+phone+city+country | 200 | 0.990 | 0.980–1.000 | 0.991 | 0.014 | 0.049 |  |
| inference | secreto district | 200 | 0.985 | 0.970–1.000 | 0.991 | 0.260 | 0.377 |  |
| inference | secreto city | 200 | 0.985 | 0.970–1.000 | 0.991 | 0.255 | 0.377 |  |
| inference | secreto country | 200 | 0.984 | 0.968–1.000 | 0.991 | 0.299 | 0.407 |  |
| inference | secreto postal_code | 200 | 0.990 | 0.981–1.000 | 0.991 | 0.235 | 0.009 |  |

**Distancia al registro más cercano (Gower, 0 = copia exacta).**

- Filas de la candidata que son copia exacta de una persona real: **100.0%**
- Mediana de la distancia candidata → original: 0.000 (percentil 5: 0.000); control → original, como referencia: 0.546
- Cuota de filas más cerca del entrenamiento que del control (submuestra de 200, mismo tamaño que el control): 0.625. Va de 0,50 (no memoriza) a 0.625 (copia todo el entrenamiento). **Índice de memorización: 1.00** (0 = no memoriza, 1 = copia todo; negativo = más lejos que el control)

## Filas por tabla

| tabla | pagila | candidata |
|---|---|---|
| actor | 200 | 200 |
| address | 1003 | 912 |
| category | 16 | 16 |
| city | 600 | 600 |
| country | 109 | 109 |
| customer | 999 | 799 |
| film | 1000 | 1000 |
| film_actor | 5462 | 5462 |
| film_category | 2367 | 2367 |
| inventory | 4581 | 4581 |
| language | 6 | 6 |
| payment | 51061 | 41064 |
| rental | 51805 | 41663 |
| staff | 1500 | 1500 |
| store | 500 | 500 |

## Avisos

- privacidad: no se indicó --entrenada-con. Si la herramienta se entrenó con `pagila` completa, vio el control y el riesgo sale subestimado

Detalle en los CSV de esta carpeta (`e3_integridad.csv`, `e3_calidad_*.csv`, `e3_privacidad.csv`, `e3_dcr.csv`, `e3_conteos.csv`).
