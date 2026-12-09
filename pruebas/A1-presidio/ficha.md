# A1 — Presidio — Detectar

**Fuente de cada dato:** D = documentación, P = prueba propia. Salvo donde dice D, todo es P.

## Entorno

- Equipo: Mac M1 (arm64), 8 GB de RAM, macOS 26.1. Python 3.11.17 (uv).
- Herramienta: presidio-analyzer 2.2.364, presidio-structured 0.0.8, spaCy 3.8.16, modelo `en_core_web_lg` 3.8.0, pandas 3.0.6. Versiones exactas en `requirements.lock.txt`.
- Datos: Pagila (tag `pagila-v4.0.0`) en PostgreSQL 16.4 dentro de Docker. Lista de referencia: `data/columnas_sensibles_borrador.csv`, **congelada el 2026-12-08** (propuesta de Jero del 2026-10-11, confirmada por Paola): 19 columnas sensibles y 12 no sensibles. Antes de esa fecha eran 13 sensibles, 8 no sensibles y 10 dudosas: los números de esta ficha hasta el 2026-12-08 eran provisorios en esas 10 columnas (`customer.create_date`, `address.district`, `address.postal_code`, `city.city`, `actor.first_name`, `actor.last_name`, `payment.amount`, `payment.payment_date`, `rental.rental_date`, `rental.return_date`).
- Evaluadas: 17 sensibles y 12 no sensibles. Quedan fuera de las métricas `address.address2` (vacía en toda la base) y `staff.picture` (binaria), aunque las dos son «si» en la lista.
- Muestra: 200 valores no vacíos por columna (variantes manuales) y 100 filas por tabla (structured). Muestreo determinista, semilla `a1`. Idioma de análisis: inglés.
- Script: `a1_presidio.py` (esta carpeta). Tiempo de la corrida completa (2026-12-08, con la lista congelada): manual 8 s, manual_contexto 9 s, structured 79 s.

## Qué se midió y resultado

Se midió si cada columna queda marcada como sensible. TP = sensible marcada, FP = no sensible marcada, FN = sensible sin marcar. «Etiqueta» = de las columnas con entidad esperada, cuántas recibieron la entidad correcta. Cualquier entidad detectada cuenta como «marcada», aunque sea la equivocada.

Variantes: `manual` (Presidio sobre cada valor; marca si ≥50 % de los valores tienen detección), `manual_contexto` (igual, con el nombre de la columna delante del valor), `structured:<estrategia>` (presidio-structured; la estrategia define cómo elige la entidad de la columna).

| Variante                      | Umbral | TP  | FP  | FN  | TN  | Precisión | Recall | F1   | Etiqueta |
| ----------------------------- | ------ | --- | --- | --- | --- | --------- | ------ | ---- | -------- |
| manual                        | 0.0    | 12  | 7   | 5   | 5   | 0.63      | 0.71   | 0.67 | 8/10     |
| manual                        | 0.4    | 11  | 7   | 6   | 5   | 0.61      | 0.65   | 0.63 | 8/10     |
| manual                        | 0.6    | 10  | 7   | 7   | 5   | 0.59      | 0.59   | 0.59 | 8/10     |
| manual_contexto               | 0.0    | 12  | 7   | 5   | 5   | 0.63      | 0.71   | 0.67 | 8/10     |
| manual_contexto               | 0.4    | 11  | 7   | 6   | 5   | 0.61      | 0.65   | 0.63 | 8/10     |
| manual_contexto               | 0.6    | 10  | 7   | 7   | 5   | 0.59      | 0.59   | 0.59 | 8/10     |
| structured:highest_confidence | 0.0    | 15  | 8   | 2   | 4   | 0.65      | 0.88   | 0.75 | 9/10     |
| structured:highest_confidence | 0.4    | 15  | 8   | 2   | 4   | 0.65      | 0.88   | 0.75 | 9/10     |
| structured:highest_confidence | 0.6    | 15  | 8   | 2   | 4   | 0.65      | 0.88   | 0.75 | 9/10     |
| structured:mixed              | 0.0    | 15  | 8   | 2   | 4   | 0.65      | 0.88   | 0.75 | 9/10     |
| structured:mixed              | 0.4    | 15  | 8   | 2   | 4   | 0.65      | 0.88   | 0.75 | 9/10     |
| structured:mixed              | 0.6    | 15  | 8   | 2   | 4   | 0.65      | 0.88   | 0.75 | 9/10     |
| structured:most_common        | 0.0    | 15  | 8   | 2   | 4   | 0.65      | 0.88   | 0.75 | 8/10     |
| structured:most_common        | 0.4    | 15  | 8   | 2   | 4   | 0.65      | 0.88   | 0.75 | 8/10     |
| structured:most_common        | 0.6    | 15  | 8   | 2   | 4   | 0.65      | 0.88   | 0.75 | 9/10     |

Detalle por columna: `resultados/a1_columnas.csv`. Resumen y lista de fallos por configuración: `resultados/a1_resumen.md`.

**Sensibilidad al criterio de marcado (variante manual, umbral de score 0):**

| Exigir al menos        | TP  | FP  | FN  | Recall | Precisión | F1   |
| ---------------------- | --- | --- | --- | ------ | --------- | ---- |
| 20 % de los valores    | 15  | 8   | 2   | 0,88   | 0,65      | 0,75 |
| 50 % (el usado arriba) | 12  | 7   | 5   | 0,71   | 0,63      | 0,67 |
| 80 % de los valores    | 4   | 5   | 13  | 0,24   | 0,44      | 0,31 |

Corridas en `resultados/sensibilidad_min_fraccion_<0.2\|0.5\|0.8>/` (umbral 0 únicamente). Son 29 columnas evaluables:
una columna más o menos mueve el F1 varios puntos, por lo que las diferencias chicas entre variantes no son
concluyentes.

## Esfuerzo

- Horas hasta la primera corrida: _(completar)_
- Problemas encontrados:
  - El Python de Homebrew no sirve en macOS 26 (`pyexpat` no carga y `venv` falla en `ensurepip`); se usó `uv`.
  - SQLAlchemy 2.1 necesita indicar el driver en la URL (`postgresql+psycopg2://`).
  - La versión actual de Pagila (4.1.x) exige PostgreSQL 18 (`uuidv7()`, columnas virtuales); se fijó la 4.0.0 y se adaptó la carga.
  - En presidio-structured, el parámetro `analyzer_score_threshold` se ignora si se le pasa un analizador ya creado; hay que dejar que lo cree él. Con ese error, los tres umbrales daban resultados idénticos.

## Hallazgos

- **No detecta identificadores opacos:** `customer.uuid` y `staff.password` no se detectan en el modo manual; `staff.password` tampoco con structured. Presidio no tiene entidad para ids o hashes. Structured marca `uuid`, pero con etiquetas absurdas (`MEDICAL_LICENSE`, `DATE_TIME`), por lo que el acierto es casual.
- **No tiene entidad para montos:** `payment.amount` da **0 % de valores detectados** en las tres variantes (ninguna entidad, ni siquiera por casualidad). Un monto en texto plano no se parece a ninguna de las entidades de Presidio.
- **Falsos positivos estables, ahora con las fechas incluidas:** `country.country`, `language.name`, `film.description`, con structured también `film.title`, y **las tres fechas que quedaron «no sensibles» al congelar la lista** (`payment.payment_date`, `rental.rental_date`, `rental.return_date`): Presidio las marca `DATE_TIME` siempre. No cambian con el umbral ni con la estrategia. El riesgo real de las fechas como cuasi-identificador se mide en E (Anonymeter), no acá (mismo criterio que usó Jero para la propuesta de congelamiento).
- **El teléfono no se reconoce** cuando viene solo con dígitos, sin separadores (`address.phone`): sale como `DATE_TIME`. Hace falta un reconocedor propio.
- **`address.postal_code` es un caso límite:** Presidio lo marca `DATE_TIME`, pero en muy pocos valores (45,5 % en manual, 2 % con contexto): queda como FN con el criterio del 50 %, aunque con el 20 % lo captura. El código postal de Pagila (`"35200"`-ish) es indistinguible de una fecha corta para el NER.
- **Subir el umbral de score solo baja el recall.** Con 0,6 en manual se pierden `address.phone` y `staff.username`.
- **El contexto no es consistentemente bueno ni malo:** ayuda en `actor.last_name` (pasa de 47,5 % a 58,5 % de valores detectados, cruza el umbral del 50 % y se vuelve TP) pero no cambia nada para `address.district`, `city.city` o `payment.amount`. No es la mejora genérica que parecía con el conjunto de columnas viejo.
- **La estrategia de structured cambia la etiqueta, no la marca.** Con `most_common`, `customer.email` sale como `URL` (el dominio del correo se detecta como URL y suma más veces que el correo). Con `highest_confidence` y `mixed` sale `EMAIL_ADDRESS`. Etiqueta correcta: 6/8 con `most_common` y 7/8 con las otras dos. Se vio en `customer.email` y `staff.username`.
- **Presidio solo mira los valores.** Se comprobó que presidio-structured da lo mismo con las columnas renombradas a nombres sin sentido: no usa nombres ni tipos ni claves foráneas.
- **Prueba con texto en español** (fuera del script): el modelo en inglés marca como `PERSON` toda la frase «Mi nombre es Ana Perez», no solo el nombre.
- **Observaciones de anonimización** (demo aparte, no es parte de A1; sirve para B2): `hash` y `encrypt` dieron un resultado distinto para el mismo valor dentro del mismo texto y entre corridas, lo que rompe JOIN y claves foráneas si se usan tal cual. El único operador reversible es `encrypt`. No genera datos falsos por sí solo (reemplaza por `<PERSON>`, etc.). Que se pueda fijar el comportamiento (por ejemplo, una sal en `hash`) o usar Faker en un operador `custom` figura en la documentación (D) y no se probó.
- **Requisitos que surgen para el sistema:**
  - Complementar con una señal que lea el nombre y el esquema (modelo de lenguaje, prueba A2/A6): el nombre sabe lo que debería ser la columna y el valor, lo que contiene.
  - Reconocedores propios para formatos locales (cédula uruguaya, teléfonos sin separadores).
  - Excluir de antemano claves e identificadores numéricos del análisis automático.
  - Una entidad propia para montos de dinero: hoy `payment.amount` no lo detecta nada de Presidio.

## Evidencia

- `resultados/a1_resumen.md` y `resultados/a1_columnas.csv` (generados por el script, corrida del 2026-12-08 con la lista congelada).
- `resultados/sensibilidad_min_fraccion_0.2/`, `_0.5/`, `_0.8/`: la tabla de sensibilidad al criterio de marcado.
- _(agregar capturas de la corrida en `evidencia/`)_

## Opcional

- Reproducibilidad: el muestreo es determinista; la corrida de sensibilidad con `--min-fraccion 0.5` reprodujo exactamente la fila de umbral 0 de la tabla principal (TP 12, FP 7, FN 5, TN 5), y las corridas repetidas dieron las mismas cifras en las variantes manuales y en structured.
