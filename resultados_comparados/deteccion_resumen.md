# Detección de columnas sensibles: comparación entre pruebas

Generado: 2026-12-08 20:46

## Entradas

- Lista de referencia: `data/columnas_sensibles_borrador.csv` (sha256 `af85c178a34b6d357365adb981f29924381b30cc1abe35cdc9ae243e5ec33f07`): 19 sensibles, 12 no sensibles, 0 dudosas (las dudosas no entran en las métricas)
- Excluidas de las métricas (no evaluables): address.address2, staff.picture
- `pruebas/A1-presidio/resultados/a1_columnas.csv` (adaptador A1, sha256 `2c39deaef5a2…`)

## Comparación

Orden: F1 y, a igualdad, recall (en anonimización un FN es un dato que se filtra). «Eval.» = columnas que entraron en las métricas: si una herramienta no analizó alguna, su denominador es menor. Las variantes con varias corridas muestran el promedio.

| Prueba | Variante | Corridas | Eval. | TP | FP | FN | TN | Precisión | Recall | F1 | Etiqueta |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A1 | structured:highest_confidence umbral 0.0 | 1 | 29 | 15 | 8 | 2 | 4 | 0.65 | 0.88 | 0.75 | 9/10 |
| A1 | structured:highest_confidence umbral 0.4 | 1 | 29 | 15 | 8 | 2 | 4 | 0.65 | 0.88 | 0.75 | 9/10 |
| A1 | structured:highest_confidence umbral 0.6 | 1 | 29 | 15 | 8 | 2 | 4 | 0.65 | 0.88 | 0.75 | 9/10 |
| A1 | structured:mixed umbral 0.0 | 1 | 29 | 15 | 8 | 2 | 4 | 0.65 | 0.88 | 0.75 | 9/10 |
| A1 | structured:mixed umbral 0.4 | 1 | 29 | 15 | 8 | 2 | 4 | 0.65 | 0.88 | 0.75 | 9/10 |
| A1 | structured:mixed umbral 0.6 | 1 | 29 | 15 | 8 | 2 | 4 | 0.65 | 0.88 | 0.75 | 9/10 |
| A1 | structured:most_common umbral 0.0 | 1 | 29 | 15 | 8 | 2 | 4 | 0.65 | 0.88 | 0.75 | 8/10 |
| A1 | structured:most_common umbral 0.4 | 1 | 29 | 15 | 8 | 2 | 4 | 0.65 | 0.88 | 0.75 | 8/10 |
| A1 | structured:most_common umbral 0.6 | 1 | 29 | 15 | 8 | 2 | 4 | 0.65 | 0.88 | 0.75 | 9/10 |
| A1 | manual umbral 0.0 | 1 | 29 | 12 | 7 | 5 | 5 | 0.63 | 0.71 | 0.67 | 8/10 |
| A1 | manual_contexto umbral 0.0 | 1 | 29 | 12 | 7 | 5 | 5 | 0.63 | 0.71 | 0.67 | 8/10 |
| A1 | manual umbral 0.4 | 1 | 29 | 11 | 7 | 6 | 5 | 0.61 | 0.65 | 0.63 | 8/10 |
| A1 | manual_contexto umbral 0.4 | 1 | 29 | 11 | 7 | 6 | 5 | 0.61 | 0.65 | 0.63 | 8/10 |
| A1 | manual umbral 0.6 | 1 | 29 | 10 | 7 | 7 | 5 | 0.59 | 0.59 | 0.59 | 8/10 |
| A1 | manual_contexto umbral 0.6 | 1 | 29 | 10 | 7 | 7 | 5 | 0.59 | 0.59 | 0.59 | 8/10 |

## Columnas sensibles que se escaparon

Por prueba: configuraciones (variante × corrida) que no la marcaron / que la analizaron.

- Ninguna herramienta la detectó: payment.amount, staff.password
- payment.amount: A1 15/15
- staff.password: A1 15/15
- address.postal_code: A1 6/15
- customer.uuid: A1 6/15
- address.phone: A1 4/15
- actor.last_name: A1 3/15
- address.address: A1 3/15
- staff.username: A1 2/15

## Falsos positivos compartidos

No sensibles marcadas por más de una prueba (herramienta distinta).

- ninguno

FP de una sola prueba: country.country (A1), customer.create_date (A1), film.description (A1), film.title (A1), language.name (A1), payment.payment_date (A1), rental.rental_date (A1), rental.return_date (A1)

Detalle en `deteccion_metricas.csv` (una fila por prueba + variante + corrida, con FN y FP) y `deteccion_por_columna.csv` (matriz columna × configuración).
