# B1 — PostgreSQL Anonymizer sobre Pagila — Anonimizar

**Quién / cuándo:** Paola (ejecutado por Claude Code a pedido de Paola), 2026-12-15 (nativas) y 2026-12-15
(consistentes).
**Fuente de cada dato:** P = prueba propia, salvo donde dice D.

[← Volver a la puerta de entrada](../../docs/README.md) · [B1 sobre MIMIC/Synthea](../salud/B1-anon/ficha.md) ·
[B2 (Presidio + cifrado)](../B2-presidio-cifrado/ficha.md) · [B3 (ARX)](../B3-arx/ficha.md)

Enmascaramiento estático con PostgreSQL Anonymizer sobre `e3_entrenamiento` (Pagila sin los 200 clientes de
control de E3; 799 clientes). Dos variantes, igual que en B1 sobre MIMIC/Synthea:

- **nativas:** solo las funciones que trae la extensión — lo que haría alguien siguiendo la documentación, sin
  escribir nada propio.
- **consistentes:** agrega una función propia (`masc.sql`) para la única columna que las nativas dejan sin
  cubrir.

Pregunta central: ¿alcanzan las funciones nativas para cubrir las columnas de la lista congelada, y si no,
cuánto cambia el riesgo al taparlas con una función propia?

## En pocas palabras

- **Las claves no se tocan, así que la integridad no corre riesgo en ninguna variante:** a diferencia de MIMIC
  (donde el identificador de paciente es la clave primaria), en Pagila los datos personales están separados de
  las claves (`customer_id`, `address_id`...). Resultado: **37 de 37 FK y 15 PK antes y después, 0 violaciones**
  en las 132 restricciones de Pagila (`scripts/integridad.py`), en nativas y en consistentes.
- **Con nativas, una columna sensible se queda sin enmascarar, sin que el enmascarado avise:** `address.district`
  está marcada «si» en la lista congelada, pero la extensión **no trae una función para regiones o
  departamentos** (sí para ciudad, código postal y teléfono). Al no haber regla, la columna queda intacta — igual
  al original — y `anonymize_database()` no lo señala como un vacío de cobertura.
- **Con consistentes (función propia `masc.fake_district`), el hueco se cierra y el riesgo lo confirma:**
  inferir `district` baja de **0,142 a 0,000** (deja de superar al azar) y singling out univariado baja de
  **0,215 a 0,160**. La función arma el reemplazo a partir de los 372 valores reales y distintos que ya tenía
  la columna (son nombres de división administrativa de verdad), elegidos de forma determinística por fila:
  912 direcciones, solo 2 quedaron con el mismo valor que tenían (coincidencia esperable eligiendo entre 372
  opciones), 229 valores distintos generados.
- **La calidad no se resiente por tapar `district`:** 0,910 en las dos variantes (igual, no cambia). La columna
  con peor forma sigue siendo `staff.password` (reemplazada a propósito por un valor fijo) y `payment.amount`
  (ruido del 20 %).
- **Una curiosidad, no un efecto de esta función:** inferir `country` (columna que ninguna de las dos variantes
  toca) dio 0,138 en nativas y 0,230 en consistentes. Es la misma clase de variación entre corridas de Anonymeter
  que ya se había visto al [validar E3](../../validacion/E3.md): la tasa contra el azar cambia un poco de una
  corrida a otra aunque el dato no haya cambiado nada.
- **Lo que ya cubrían las nativas, lo cubren bien en las dos variantes:** 0 % de nombres o correos iguales al
  original, formato de correo válido en el 100 % de los casos, 0 montos negativos tras `anon.noise`. Un nombre
  completo se repitió (798 de 799 distintos): `fake_first_name`/`fake_last_name` salen de un diccionario chico,
  igual que en MIMIC.
- **Tres requisitos que hubo que descubrir con errores** (ningún mensaje los anticipa en la documentación):
  - `anon.anonymize_database()` **no corre con un rol superusuario** si `anon.nosuperuser` está activo (el
    mismo requisito que ya había encontrado Jero en MIMIC): hace falta un rol dedicado con los permisos
    otorgados.
  - Una función propia (la usada para `customer.uuid`) **tiene que vivir en un esquema marcado `TRUSTED`**
    (`SECURITY LABEL FOR anon ON SCHEMA ... IS 'TRUSTED'`); ni siquiera alcanza con `pg_catalog`.
  - Pasar la base ya enmascarada de un Postgres 18 (la imagen de la extensión) a uno 16 (el resto del repo) no
    es directo: hay que filtrar los metacomandos `\restrict`/`\unrestrict`, `transaction_timeout` y las
    `SECURITY LABEL FOR anon` del dump. Es un problema de mezclar versiones, no de la herramienta.
- **Calidad (SDMetrics): 0,910**, diagnóstico 0,984. Lo que más la baja: `staff.password`, reemplazada por un
  valor fijo (TVComplement 0,000, esperable: se tapó a propósito) y `payment.amount` con ruido del 20 %
  (KSComplement 0,849).

## Entorno

- Equipo: Mac M1 (arm64), 8 GB de RAM, macOS 26.1. Python 3.11.17.
- Herramienta: **PostgreSQL Anonymizer 3.2.3** sobre PostgreSQL 18 (imagen
  `registry.gitlab.com/dalibo/postgresql_anonymizer:stable`), perfil `anon` del `docker-compose.yml` (puerto
  55433, `platform: linux/amd64`: corre emulada en el M1). El resto de las pruebas corre en PostgreSQL 16.4
  (`pagila-db`, puerto 55432).
- Datos: copia de `e3_entrenamiento` (799 clientes, 912 direcciones), igual que B2. El original en `pagila-db`
  no se toca; el resultado (`b1_nativas` / `b1_consistentes`) se copia de vuelta a `pagila-db` para evaluarlo
  con el mismo evaluador (E3) que las demás pruebas de esta función.
- Columnas enmascaradas: las 17 «si» evaluables de `data/columnas_sensibles_borrador.csv` (ver tabla abajo).
  En nativas, 16 con función de la extensión y `address.district` sin regla. En consistentes, las 17, con
  `masc.fake_district()` (`masc.sql`, esta carpeta) cubriendo la que falta.
- Script: `b1_anon.py --variante nativas|consistentes` (esta carpeta). Tiempo nativas: 2,1 s copiar la base,
  1,3 s enmascarar, 1,5 s copiarla de vuelta. Tiempo consistentes: 13,0 s / 2,8 s / 2,8 s (más lento al copiar
  porque el contenedor venía de arrancar; el enmascarado en sí no es más lento por la función propia).

## Qué se midió y resultado

**Regla aplicada por columna** (igual en las dos variantes salvo donde se indica):

| Columna | Regla |
|---|---|
| `customer.first_name` / `last_name` | `anon.fake_first_name()` / `anon.fake_last_name()` |
| `customer.email` | `anon.fake_email()` |
| `customer.uuid` | función propia (`public.uuid_nuevo()`, un `gen_random_uuid()`) |
| `address.address` | `anon.fake_address()` |
| `address.address2` | `VALUE NULL` (vacía en casi toda la base) |
| `address.district` | nativas: **sin función, no se tocó**. consistentes: `masc.fake_district(district)` |
| `address.postal_code` | `anon.fake_postcode()` |
| `address.phone` | `anon.random_phone()` |
| `city.city` | `anon.fake_city()` |
| `staff.first_name` / `last_name` / `email` | igual que customer |
| `staff.username` | `anon.hash(username)` |
| `staff.password` | `VALUE '***'` |
| `staff.picture` | `VALUE NULL` |
| `actor.first_name` / `last_name` | `anon.fake_first_name()` / `anon.fake_last_name()` |
| `payment.amount` | `anon.noise(amount, 0.2)` |

**Integridad** (`scripts/integridad.py`, 132 restricciones de Pagila, sobre `b1_nativas` y `b1_consistentes`):

| Tipo | Restricciones | Violadas (nativas) | Violadas (consistentes) |
|---|---|---|---|
| FK | 36 | 0 | 0 |
| PK | 15 | 0 | 0 |
| UNIQUE | 5 | 0 | 0 |
| NOT NULL | 75 | 0 | 0 |
| CHECK | 1 | 0 | 0 |

**`address.district`, antes y después de la función propia** (solo en consistentes; 912 direcciones):

| | Valor |
|---|---|
| Iguales al original | 2 (0,2 %) |
| Valores distintos generados | 229 |
| Vacíos | 0 |

**Formato y reemplazo** (`customer`, `staff`, `payment`, contra una copia de los valores originales):

| | Total | Igual al original | Otro dato |
|---|---|---|---|
| Clientes (nombre completo) | 799 | 0 | 798 de 799 nombres completos distintos (1 repetido) |
| Clientes (correo) | 799 | 0 | 799/799 con formato válido (`algo@algo.algo`) |
| Empleados (usuario) | 1500 | 0 | — |
| Empleados (contraseña) | 1500 | 0 | reemplazada por `***` en el 100 % |
| Pagos (monto) | 41 064 | 531 (1,3 %) | 0 montos negativos |

El 1,3 % de montos «iguales» después de `anon.noise(…, 0.2)` no es un error: Pagila usa un conjunto chico de
montos frecuentes (0,99 / 1,99 / 2,99…), y el ruido redondeado a veces cae de nuevo en uno de esos valores.

**Calidad y privacidad** (`pruebas/E3-chequeos-propios/evaluar_bd.py`, igual vara que las demás pruebas de esta
función):

- Calidad: **0,910 en las dos variantes**, diagnóstico 0,984. Tapar `district` no cuesta calidad.
- Peor forma (igual en las dos): `staff.password` (TVComplement 0,000, a propósito), `payment.amount`
  (KSComplement ≈ 0,85).
- Anonymeter (registro persona: `customer`+`address`+`city`+`country`):

| Ataque | Nativas | Consistentes | Nota |
|---|---|---|---|
| Singling out univariado | 0,215 | **0,160** | baja al tapar `district` |
| Singling out multivariado | 0,010 | 0,000 | no concluyente en las dos |
| Linkability | 0,000 | 0,000 | no concluyente en las dos |
| Inferir `district` | 0,142 | **0,000** | deja de superar al azar |
| Inferir `city` | 0,000 | 0,000 | no concluyente en las dos |
| Inferir `country` | 0,138 | 0,230 | `country` no se toca en ninguna variante: la diferencia es variación de Anonymeter entre corridas, no un efecto real (ver «En pocas palabras») |
| Inferir `postal_code` | 0,000 | 0,000 | no concluyente en las dos |

- DCR: 0,0 % copias exactas en las dos. Índice de memorización 0,85 (nativas) y 0,89 (consistentes) — la
  métrica compara contra el control, no contra si hubo o no enmascarado, y acá las claves siguen siendo las
  mismas que en el entrenamiento en ambos casos.
- **Aviso del evaluador (en las dos corridas):** «ningún `customer_id` de control aparece en la candidata» —
  esperable, porque `e3_entrenamiento` nunca tuvo esos clientes (así se armó el split), no porque B1 haya
  cambiado las claves.

## Esfuerzo

- Problemas encontrados: los tres requisitos de «En pocas palabras» (rol no superusuario, esquema `TRUSTED`,
  incompatibilidad del dump entre PostgreSQL 18 y 16). Ninguno estaba en la documentación consultada; los tres
  salieron como errores concretos al correr el script.

## Hallazgos

- Limitaciones vistas en la práctica:
  - Sin identificadores de persona en las claves (como en Pagila), enmascarar con esta extensión no pone en
    riesgo la integridad referencial — a diferencia de MIMIC.
  - Las funciones nativas no cubren todo: no hay equivalente a «región/departamento», y el enmascarado no avisa
    de las columnas que se quedan sin regla. Si el catálogo de columnas sensibles no se revisa fila por fila
    contra las funciones disponibles, una columna puede quedar expuesta sin que nada lo señale.
  - El diccionario de nombres falsos es chico: con 799 clientes ya aparece una colisión.
  - Una función propia bien chica (14 líneas de `masc.sql`, reutilizando los valores reales ya presentes en la
    columna como diccionario) alcanza para cerrar el hueco sin costo de calidad, y el evaluador común confirma
    la mejora en el riesgo medido. No hizo falta nada más sofisticado que en MIMIC.
- Requisitos que surgen para el sistema:
  - El paso de «clasificar columna → elegir función de enmascarado» necesita un chequeo explícito: si no hay
    función nativa disponible para una columna marcada sensible, el sistema tiene que frenar o generalizar
    (como mínimo `VALUE NULL`), no dejarla pasar en silencio.
  - Antes de dar por buena una corrida de PostgreSQL Anonymizer, conviene medir el riesgo residual con el
    evaluador común (E3): acá fue la única forma de notar que `district` había quedado sin tocar, y también la
    única forma de confirmar que la función propia realmente lo resolvió.

## Evidencia

- `resultados/b1_nativas.json` / `resultados/b1_consistentes.json`: reglas aplicadas, columnas sin función
  nativa, mediciones de formato/reemplazo/`district`.
- `resultados/b1_nativas/` y `resultados/b1_consistentes/`: salida de `scripts/integridad.py` y de
  `evaluar_bd.py` (integridad, calidad, privacidad, DCR, conteos por tabla) para cada variante.
- `masc.sql` (esta carpeta): la función propia para `address.district`.

## Opcional

- Reproducibilidad: integridad, calidad y DCR dieron prácticamente lo mismo entre nativas y consistentes donde
  no tendrían por qué cambiar (todo lo que no es `district`). Anonymeter varió un poco en `country` (ver «En
  pocas palabras»), consistente con lo ya documentado en la [validación de E3](../../validacion/E3.md).
- Pendiente, si da tiempo: funciones propias para el resto de los cuasi-identificadores (`postal_code`,
  `phone`) con el mismo criterio (reutilizar valores reales en vez de inventar formato), y una variante que
  además desplace las fechas de forma consistente por cliente, como hace la variante consistente de
  [B1 sobre MIMIC/Synthea](../salud/B1-anon/ficha.md).
