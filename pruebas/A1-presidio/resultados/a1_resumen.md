# A1: Presidio, detección de columnas sensibles en Pagila

Corrida: 2026-12-08 20:41

## Entorno

- Equipo: arm64, macOS 26.1, Python 3.11.17
- presidio-analyzer 2.2.364, presidio-structured 0.0.8, spaCy 3.8.16, modelo en_core_web_lg 3.8.0, pandas 3.0.6
- Base: Pagila (pagila-v4.0.0) en PostgreSQL, puerto 55432
- Lista de referencia: `columnas_sensibles_borrador.csv` (19 sensibles, 12 no sensibles, 0 dudosas que no entran en las métricas)
- Parámetros: 200 valores por columna (manual), 100 filas por tabla (structured), marcar con ≥50% de valores detectados, idioma `en`, semilla `a1`
- Tiempo: manual 8 s, manual_contexto 9 s, structured 79 s

## Resultados

TP = sensibles bien marcadas, FP = no sensibles marcadas, FN = sensibles no marcadas. «Etiqueta» = columnas sensibles con entidad esperada cuya entidad dominante coincide.

| Variante | Umbral | TP | FP | FN | TN | Precisión | Recall | F1 | Etiqueta |
|---|---|---|---|---|---|---|---|---|---|
| manual | 0.0 | 12 | 7 | 5 | 5 | 0.63 | 0.71 | 0.67 | 8/10 |
| manual | 0.4 | 11 | 7 | 6 | 5 | 0.61 | 0.65 | 0.63 | 8/10 |
| manual | 0.6 | 10 | 7 | 7 | 5 | 0.59 | 0.59 | 0.59 | 8/10 |
| manual_contexto | 0.0 | 12 | 7 | 5 | 5 | 0.63 | 0.71 | 0.67 | 8/10 |
| manual_contexto | 0.4 | 11 | 7 | 6 | 5 | 0.61 | 0.65 | 0.63 | 8/10 |
| manual_contexto | 0.6 | 10 | 7 | 7 | 5 | 0.59 | 0.59 | 0.59 | 8/10 |
| structured:highest_confidence | 0.0 | 15 | 8 | 2 | 4 | 0.65 | 0.88 | 0.75 | 9/10 |
| structured:highest_confidence | 0.4 | 15 | 8 | 2 | 4 | 0.65 | 0.88 | 0.75 | 9/10 |
| structured:highest_confidence | 0.6 | 15 | 8 | 2 | 4 | 0.65 | 0.88 | 0.75 | 9/10 |
| structured:mixed | 0.0 | 15 | 8 | 2 | 4 | 0.65 | 0.88 | 0.75 | 9/10 |
| structured:mixed | 0.4 | 15 | 8 | 2 | 4 | 0.65 | 0.88 | 0.75 | 9/10 |
| structured:mixed | 0.6 | 15 | 8 | 2 | 4 | 0.65 | 0.88 | 0.75 | 9/10 |
| structured:most_common | 0.0 | 15 | 8 | 2 | 4 | 0.65 | 0.88 | 0.75 | 8/10 |
| structured:most_common | 0.4 | 15 | 8 | 2 | 4 | 0.65 | 0.88 | 0.75 | 8/10 |
| structured:most_common | 0.6 | 15 | 8 | 2 | 4 | 0.65 | 0.88 | 0.75 | 9/10 |

## Qué falló en cada configuración

- **manual, umbral 0.0**. FN: customer.uuid, address.postal_code, staff.password, actor.last_name, payment.amount. FP: customer.create_date, country.country, payment.payment_date, rental.rental_date, rental.return_date, film.description, language.name
- **manual, umbral 0.4**. FN: customer.uuid, address.postal_code, address.phone, staff.password, actor.last_name, payment.amount. FP: customer.create_date, country.country, payment.payment_date, rental.rental_date, rental.return_date, film.description, language.name
- **manual, umbral 0.6**. FN: customer.uuid, address.postal_code, address.phone, staff.username, staff.password, actor.last_name, payment.amount. FP: customer.create_date, country.country, payment.payment_date, rental.rental_date, rental.return_date, film.description, language.name
- **manual_contexto, umbral 0.0**. FN: customer.uuid, address.address, address.postal_code, staff.password, payment.amount. FP: customer.create_date, country.country, payment.payment_date, rental.rental_date, rental.return_date, film.description, language.name
- **manual_contexto, umbral 0.4**. FN: customer.uuid, address.address, address.postal_code, address.phone, staff.password, payment.amount. FP: customer.create_date, country.country, payment.payment_date, rental.rental_date, rental.return_date, film.description, language.name
- **manual_contexto, umbral 0.6**. FN: customer.uuid, address.address, address.postal_code, address.phone, staff.username, staff.password, payment.amount. FP: customer.create_date, country.country, payment.payment_date, rental.rental_date, rental.return_date, film.description, language.name
- **structured:highest_confidence, umbral 0.0**. FN: staff.password, payment.amount. FP: customer.create_date, country.country, payment.payment_date, rental.rental_date, rental.return_date, film.title, film.description, language.name
- **structured:highest_confidence, umbral 0.4**. FN: staff.password, payment.amount. FP: customer.create_date, country.country, payment.payment_date, rental.rental_date, rental.return_date, film.title, film.description, language.name
- **structured:highest_confidence, umbral 0.6**. FN: staff.password, payment.amount. FP: customer.create_date, country.country, payment.payment_date, rental.rental_date, rental.return_date, film.title, film.description, language.name
- **structured:mixed, umbral 0.0**. FN: staff.password, payment.amount. FP: customer.create_date, country.country, payment.payment_date, rental.rental_date, rental.return_date, film.title, film.description, language.name
- **structured:mixed, umbral 0.4**. FN: staff.password, payment.amount. FP: customer.create_date, country.country, payment.payment_date, rental.rental_date, rental.return_date, film.title, film.description, language.name
- **structured:mixed, umbral 0.6**. FN: staff.password, payment.amount. FP: customer.create_date, country.country, payment.payment_date, rental.rental_date, rental.return_date, film.title, film.description, language.name
- **structured:most_common, umbral 0.0**. FN: staff.password, payment.amount. FP: customer.create_date, country.country, payment.payment_date, rental.rental_date, rental.return_date, film.title, film.description, language.name
- **structured:most_common, umbral 0.4**. FN: staff.password, payment.amount. FP: customer.create_date, country.country, payment.payment_date, rental.rental_date, rental.return_date, film.title, film.description, language.name
- **structured:most_common, umbral 0.6**. FN: staff.password, payment.amount. FP: customer.create_date, country.country, payment.payment_date, rental.rental_date, rental.return_date, film.title, film.description, language.name

## Avisos

- address.address2: sin ningún valor no vacío en la base; no hay qué detectar, queda fuera de las métricas
- staff.picture: binaria (bytea), Presidio no la analiza; queda fuera de las métricas
- language.name: solo 6 valores distintos no vacíos; resultado poco fiable

Detalle por columna en `a1_columnas.csv`. Falta completar a mano la ficha (esfuerzo, hallazgos y evidencia).
