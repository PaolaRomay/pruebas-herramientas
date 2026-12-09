# A1: Presidio, detección de columnas sensibles en Pagila

Corrida: 2026-12-08 20:44

## Entorno

- Equipo: arm64, macOS 26.1, Python 3.11.17
- presidio-analyzer 2.2.364, presidio-structured 0.0.8, spaCy 3.8.16, modelo en_core_web_lg 3.8.0, pandas 3.0.6
- Base: Pagila (pagila-v4.0.0) en PostgreSQL, puerto 55432
- Lista de referencia: `columnas_sensibles_borrador.csv` (19 sensibles, 12 no sensibles, 0 dudosas que no entran en las métricas)
- Parámetros: 200 valores por columna (manual), 100 filas por tabla (structured), marcar con ≥80% de valores detectados, idioma `en`, semilla `a1`
- Tiempo: manual 7 s, manual_contexto 9 s, structured 25 s

## Resultados

TP = sensibles bien marcadas, FP = no sensibles marcadas, FN = sensibles no marcadas. «Etiqueta» = columnas sensibles con entidad esperada cuya entidad dominante coincide.

| Variante | Umbral | TP | FP | FN | TN | Precisión | Recall | F1 | Etiqueta |
|---|---|---|---|---|---|---|---|---|---|
| manual | 0.0 | 4 | 5 | 13 | 7 | 0.44 | 0.24 | 0.31 | 3/10 |
| manual_contexto | 0.0 | 6 | 5 | 11 | 7 | 0.55 | 0.35 | 0.43 | 4/10 |
| structured:highest_confidence | 0.0 | 15 | 8 | 2 | 4 | 0.65 | 0.88 | 0.75 | 9/10 |
| structured:mixed | 0.0 | 15 | 8 | 2 | 4 | 0.65 | 0.88 | 0.75 | 9/10 |
| structured:most_common | 0.0 | 15 | 8 | 2 | 4 | 0.65 | 0.88 | 0.75 | 8/10 |

## Qué falló en cada configuración

- **manual, umbral 0.0**. FN: customer.last_name, customer.uuid, address.address, address.district, address.postal_code, city.city, staff.first_name, staff.last_name, staff.username, staff.password, actor.first_name, actor.last_name, payment.amount. FP: customer.create_date, country.country, payment.payment_date, rental.rental_date, rental.return_date
- **manual_contexto, umbral 0.0**. FN: customer.last_name, customer.uuid, address.address, address.postal_code, city.city, staff.last_name, staff.username, staff.password, actor.first_name, actor.last_name, payment.amount. FP: customer.create_date, country.country, payment.payment_date, rental.rental_date, rental.return_date
- **structured:highest_confidence, umbral 0.0**. FN: staff.password, payment.amount. FP: customer.create_date, country.country, payment.payment_date, rental.rental_date, rental.return_date, film.title, film.description, language.name
- **structured:mixed, umbral 0.0**. FN: staff.password, payment.amount. FP: customer.create_date, country.country, payment.payment_date, rental.rental_date, rental.return_date, film.title, film.description, language.name
- **structured:most_common, umbral 0.0**. FN: staff.password, payment.amount. FP: customer.create_date, country.country, payment.payment_date, rental.rental_date, rental.return_date, film.title, film.description, language.name

## Avisos

- address.address2: sin ningún valor no vacío en la base; no hay qué detectar, queda fuera de las métricas
- staff.picture: binaria (bytea), Presidio no la analiza; queda fuera de las métricas
- language.name: solo 6 valores distintos no vacíos; resultado poco fiable

Detalle por columna en `a1_columnas.csv`. Falta completar a mano la ficha (esfuerzo, hallazgos y evidencia).
