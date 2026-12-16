# E3: evaluación de `e1_sdv` (sintetica)

Corrida: 2026-12-15 22:17

## Entorno

- Equipo: arm64, macOS 26.1, Python 3.11.17
- PostgreSQL 16.4 (Debian 16.4-1.pgdg120+2) (contenedor `pagila-db`). Restricciones: base común `pagila` (pagila-v4.0.0)
- sdv 1.32.1, sdmetrics 0.25.0, anonymeter 1.1.0, pandas 3.0.6, numpy 1.26.4
- Candidata: `e1_sdv`, tipo `sintetica`, entrenada con `e3_entrenamiento`
- Control: 200 clientes (20%), semilla `e3`; ataques de Anonymeter: hasta 500
- Tiempo: calidad 5 s, privacidad 5 s

## 2. Calidad (SDMetrics)

Datos reales de comparación: `e3_entrenamiento`. Tablas: 4. Relaciones en la metadata: 3. Tiempo: 0 s.

**Calidad: 0.635**, **diagnóstico: 0.963** (0 a 1; 1 = igual a los datos reales).

| reporte | propiedad | score |
|---|---|---|
| calidad | Column Shapes | 0.721 |
| calidad | Column Pair Trends | 0.602 |
| calidad | Cardinality | 0.657 |
| calidad | Intertable Trends | 0.559 |
| diagnóstico | Data Validity | 0.889 |
| diagnóstico | Data Structure | 1.000 |
| diagnóstico | Relationship Validity | 1.000 |

Columnas por tipo en la metadata: unknown 9, id 8, numerical 2, categorical 1, boolean 1, datetime 1. Las `unknown` (texto con muchos valores distintos: nombres, correos, direcciones) y las `id` no entran en Column Shapes.

Columnas con peor forma (Column Shapes):

| tabla | columna | métrica | score |
|---|---|---|---|
| customer | create_date | KSComplement | 0.000 |
| customer | activebool | TVComplement | 0.715 |
| customer | active | KSComplement | 0.917 |
| customer | store_id | KSComplement | 0.975 |
| address | address2 | TVComplement | 1.000 |

Excluidas de la comparación (tipo no soportado o columna técnica): address.last_update, city.last_update, country.last_update, customer.last_update.

## 3. Privacidad

Registro «persona» (customer + address + city + country, 11 atributos). Original sin control: 799 filas; control: 200; candidata: 799.

**Anonymeter.** Riesgo = cuánto mejor le va al ataque contra los datos originales que contra el control (0 = nada, 1 = total). «Tasa azar» es un ataque que adivina sin mirar la candidata.

| ataque | detalle | n_ataques | riesgo | ic95 | tasa_ataque | tasa_azar | tasa_control | nota |
|---|---|---|---|---|---|---|---|---|
| singling out | univariado | 200 | 0.108 | 0.061–0.155 | 0.122 | 0.068 | 0.016 |  |
| singling out | multivariado (3 columnas) | 200 | 0.005 | 0.000–0.021 | 0.014 | 0.068 | 0.009 | el ataque no supera al azar: no concluyente |
| linkability | first_name+last_name+email | district+postal_code+phone+city+country | 200 | 0.000 | 0.000–0.000 | 0.019 | 0.019 | 0.063 | el ataque no supera al azar: no concluyente |
| inference | secreto district | 200 | 0.000 | 0.000–0.012 | 0.009 | 0.019 | 0.014 | el ataque no supera al azar: no concluyente |
| inference | secreto city | 200 | 0.000 | 0.000–0.013 | 0.009 | 0.009 | 0.009 | el ataque no supera al azar: no concluyente |
| inference | secreto country | 200 | 0.000 | 0.000–0.012 | 0.009 | 0.019 | 0.014 | el ataque no supera al azar: no concluyente |
| inference | secreto postal_code | 200 | 0.000 | 0.000–0.013 | 0.009 | 0.009 | 0.009 | el ataque no supera al azar: no concluyente |

**Distancia al registro más cercano (Gower, 0 = copia exacta).**

- Filas de la candidata que son copia exacta de una persona real: **0.0%**
- Mediana de la distancia candidata → original: 1.716 (percentil 5: 1.711); control → original, como referencia: 0.546
- Cuota de filas más cerca del entrenamiento que del control (submuestra de 200, mismo tamaño que el control): 0.452. Va de 0,50 (no memoriza) a 0.625 (copia todo el entrenamiento). **Índice de memorización: -0.39** (0 = no memoriza, 1 = copia todo; negativo = más lejos que el control)

## Filas por tabla

| tabla | pagila | candidata |
|---|---|---|
| actor | 200 |  |
| address | 1003 | 912 |
| category | 16 |  |
| city | 600 | 600 |
| country | 109 | 109 |
| customer | 999 | 799 |
| film | 1000 |  |
| film_actor | 5462 |  |
| film_category | 2367 |  |
| inventory | 4581 |  |
| language | 6 |  |
| payment | 51061 |  |
| rental | 51805 |  |
| staff | 1500 |  |
| store | 500 |  |

Detalle en los CSV de esta carpeta (`e3_integridad.csv`, `e3_calidad_*.csv`, `e3_privacidad.csv`, `e3_dcr.csv`, `e3_conteos.csv`).
