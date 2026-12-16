# E1 — SDV + Anonymeter sobre Pagila — Validar privacidad

**Quién / cuándo:** Paola (ejecutado por Claude Code a pedido de Paola), 2026-12-15.
**Fuente de cada dato:** P = prueba propia.

[← Volver a la puerta de entrada](../../docs/README.md) · [E3 (evaluador común)](../E3-chequeos-propios/ficha.md) ·
[Comparativa](../../docs/comparativa.md)

Sintetizar con SDV (no anonimizar un dato existente: generar filas nuevas a partir de lo aprendido) el
registro «persona» de Pagila — `country → city → address → customer`, la misma cadena de 4 tablas con
FK que ya usa [E3](../E3-chequeos-propios/ficha.md) para medir privacidad en las demás pruebas — y medir
el resultado con el mismo evaluador común (calidad + Anonymeter), igual que [E5 lo hizo sobre la salida
de Fabricate](../E5-tonic-fabricate/ficha.md) (D5).

Pregunta central: ¿qué calidad y qué riesgo de privacidad quedan al sintetizar en vez de anonimizar, con
la misma vara (E3) que se usó para B1/B2/B3?

## En pocas palabras

- **El riesgo de privacidad dio más bajo que anonimizando:** singling out univariado **0,108** (contra
  0,215 en B1 nativas y 0,160 en B1 consistentes), y los demás ataques (multivariado, linkability,
  inferencia de `district`/`city`/`country`/`postal_code`) no superan al azar. Tiene sentido: los
  registros son generados, no transformaciones de uno real, así que no hay un original al que «volver».
- **Pero la calidad cuesta mucho más que anonimizar:** Calidad (SDMetrics) **0,635** — muy por debajo del
  0,910 de B1/B2/B3. El motivo principal, no un detalle menor: **`customer.create_date` se sintetizó como
  una fecha constante** (1970-01-01, el "epoch") en las 799 filas — SDV no aprendió nada de esa columna.
  `activebool` y `active` (dos columnas redundantes en Pagila: deberían decir lo mismo) salieron
  inconsistentes entre sí en una fracción de filas.
- **Las claves sí quedaron consistentes entre las 4 tablas:** cada `customer.address_id` apunta a una
  `address` que existe, cada `address.city_id` a una `city` que existe, cada `city.country_id` a un
  `country` que existe — 0 violaciones al cargar. SDV arma sus propias claves nuevas (no reutiliza los ids
  originales), y las mantiene coherentes entre tablas relacionadas por su cuenta.
- **El `city`/`address` sintéticos no siempre son reales, a diferencia de `district`:** para columnas que
  su metadata detecta como de tipo «ciudad» o «dirección», SDV genera texto con un generador de datos
  falsos (nombres como «Wrightstad», que no existen en los datos de entrenamiento), mientras que para
  columnas que detecta como «categóricas» (como `district`) resamplea de los valores reales ya vistos.
  Dos mecanismos distintos conviven en la misma corrida sin avisar cuál se usó en cada columna.
- **Es lento, incluso para 4 tablas chicas:** entrenar y muestrear tardó **~80 minutos** (1792 s entrenar +
  2943 s muestrear) en esta máquina (Mac M1, 8 GB de RAM) para tablas de 109 a 912 filas. El primer
  intento, con Docker Desktop corriendo al mismo tiempo, agotó la RAM y el swap (12,6 de 13,3 GB) y hubo
  que cortarlo; recién tras cerrar Docker y liberar memoria terminó. Es consistente con lo que ya señalaba
  la revisión de estado del arte (`docs/proyecto-de-grado-entrega-1.pdf`) sobre SDV y varias tablas
  relacionadas.
- **El detector automático de metadata de SDV se equivocó una vez, en silencio:** al inferir los tipos de
  columna a partir de los nombres, marcó `address.city_id` (una clave foránea, un número) como si fuera
  texto de tipo «ciudad» — y por eso no detectó sola la relación `city → address`. Hubo que corregirlo a
  mano antes de entrenar. Mismo patrón que ya se vio en A1/A2 (Presidio) y en el propio B1: nada de esto se
  puede usar en automático sin una revisión humana del resultado.

## Entorno

- Equipo: Mac M1 (arm64), 8 GB de RAM, macOS 26.1. Python 3.11.17.
- Herramienta: **SDV 1.32.1** (`sdv.multi_table.HMASynthesizer`), sobre PostgreSQL 16.4 (`pagila-db`).
- Datos: copia de `e3_entrenamiento` (799 clientes, 912 direcciones, 600 ciudades, 109 países) — el mismo
  split de control que usa E3 para todas las pruebas de esta función. Alcance acotado a estas 4 tablas
  (`country`, `city`, `address`, `customer`, 20 columnas en total); `store_id` y `uuid` de `customer` no
  se sintetizan (son identificadores técnicos, no datos de la persona) y se completan después con un valor
  cualquiera válido.
- Script: tres pasos en vez de un único comando (por la restricción de memoria: conviene poder cerrar
  Docker entre el paso 1 y el 2) — [`1_exportar.py`](1_exportar.py), [`2_entrenar_y_muestrear.py`](2_entrenar_y_muestrear.py),
  [`3_cargar.py`](3_cargar.py) (este último con el DDL a mano documentado en su docstring).

## Qué se midió y resultado

**Metadata de SDV** (relaciones, tras corregir el error de detección automática):

| Padre | Hija | Clave |
|---|---|---|
| `country` | `city` | `country_id` |
| `city` | `address` | `city_id` |
| `address` | `customer` | `address_id` |

**Integridad** (chequeo manual contra las 3 FK anteriores, no el `scripts/integridad.py` de las 132
restricciones completas de Pagila — la base `e1_sdv` solo tiene estas 4 tablas, a propósito, para no
mezclar con tablas que esta prueba no toca):

| Relación | Filas candidata | Huérfanas |
|---|---|---|
| `customer.address_id → address` | 799 | 0 |
| `address.city_id → city` | 912 | 0 |
| `city.country_id → country` | 600 | 0 |

**Calidad y privacidad** (`pruebas/E3-chequeos-propios/evaluar_bd.py`, acotado a estas 4 tablas con
`--tablas customer,address,city,country`, igual vara que las demás pruebas de esta función):

- Calidad: **0,635**, diagnóstico: 0,963.
- Columnas con peor forma: `customer.create_date` (KSComplement 0,000 — constante), `customer.activebool`
  (TVComplement 0,715), `customer.active` (KSComplement 0,917), `address.address2` (TVComplement 1,000).
- Anonymeter (registro persona: `customer`+`address`+`city`+`country`), comparado con B1 (PostgreSQL
  Anonymizer sobre la misma base):

| Ataque | E1 (SDV) | B1 nativas | B1 consistentes |
|---|---|---|---|
| Singling out univariado | **0,108** | 0,215 | 0,160 |
| Singling out multivariado | 0,005 | 0,010 | 0,000 |
| Linkability | 0,000 | 0,000 | 0,000 |
| Inferir `district` | 0,000 | 0,142 | 0,000 |
| Inferir `city` | 0,000 | 0,000 | 0,000 |
| Inferir `country` | 0,000 | 0,138 | 0,230 |
| Inferir `postal_code` | 0,000 | 0,000 | 0,000 |

- DCR: 0,0 % copias exactas. Mediana de distancia candidata→original 1,716 (contra 0,546 del control).
  Índice de memorización **-0,39** (negativo: más lejos del entrenamiento que el propio control). Ojo:
  esto probablemente exagera lo bien que le va — la fecha constante y los nombres de ciudad inventados
  (no reales) alejan artificialmente la distancia, no solo la falta de memorización real. No se puede leer
  este número como «SDV protege más que B1» sin matizarlo con el defecto de calidad de arriba.

## Esfuerzo

- Problema principal: la máquina (8 GB de RAM) se quedó sin memoria entrenando con Docker Desktop abierto
  al mismo tiempo — hubo que cortar el proceso, cerrar Docker, y reintentar. Con eso, entrenar + muestrear
  igual tardó ~80 minutos para 4 tablas chicas.
- El detector automático de metadata de SDV marcó mal un tipo de columna (`address.city_id` como «ciudad»
  en vez de clave) y no encontró sola la relación `city → address`; hubo que corregirlo a mano.
- `pg_dump` con `-t` para extraer el esquema de 4 tablas no trajo las secuencias de los PK (`nextval(...)`
  quedó apuntando a una secuencia que no existía) ni la función `last_updated()` de los triggers de Pagila
  (vive fuera de esas 4 tablas): hubo que sacar los `DEFAULT nextval(...)` y crear una función mínima a
  mano para poder cargar el esquema.

## Hallazgos

- Limitaciones vistas en la práctica:
  - Sintetizar de verdad (no transformar lo existente) da menos riesgo de privacidad que anonimizar, al
    menos en esta comparación — pero a costa de una calidad bastante peor, y con al menos una columna
    (`create_date`) que quedó totalmente rota sin que SDV lo señalara.
  - El rendimiento es una limitación real en hardware chico, no solo en teoría: ~80 minutos para 4 tablas
    de menos de 1000 filas, con la máquina al límite de RAM.
  - SDV mezcla, sin avisar cuál usa en cada columna, dos mecanismos muy distintos (generación de texto
    falso vs. remuestreo de valores reales) según lo que su detector automático decide que es cada
    columna — otro punto donde el detector automático necesita revisión humana, no confianza ciega.
- Requisitos que surgen para el sistema:
  - No alcanza con mirar el riesgo de privacidad (Anonymeter) para decidir si una base sintética sirve: una
    columna puede tener riesgo "no concluyente" porque quedó inservible (constante), no porque esté bien
    protegida. Calidad y privacidad hay que leerlas juntas, nunca una sin la otra.
  - Antes de dar por buena una corrida de SDV, conviene revisar la metadata que detectó automáticamente
    columna por columna (tipos, claves, relaciones) — el mismo requisito que ya aparecía en A1/A2/B1.

## Evidencia

- `resultados/e1_sdv/e3_resumen.md`: resumen completo del evaluador (calidad, privacidad, DCR).
- `resultados/e1_sdv/e3_calidad_detalle.csv`, `e3_calidad_propiedades.csv`, `e3_privacidad.csv`,
  `e3_dcr.csv`, `e3_conteos.csv`: detalle completo por columna/tabla/ataque.
- `entrada/`: las 4 tablas originales y sintéticas en parquet (lo que se le dio a SDV y lo que devolvió).

## Opcional

- Pendiente, si se vuelve a correr: unificar los 3 scripts en un solo comando con `argparse`, como
  tienen las demás pruebas (B1, D2...). Hoy son 3 pasos separados, documentados en sus propios docstrings.
- D3 (SDV con 3, 5 y 10 tablas, sin asignar en el plan) pregunta algo más amplio que esto: acá solo se
  probó la cadena de 4 tablas de la persona, no el resto del esquema de Pagila. Si alguien retoma D3, este
  resultado sirve como primer dato (rendimiento y calidad con pocas tablas), no como respuesta completa.
- Quedó pendiente, si da tiempo: investigar si fijar explícitamente el sdtype de `create_date` (en vez de
  dejar que SDV lo infiera) evita que colapse a una constante.
