# B1 — PostgreSQL Anonymizer sobre Pagila (variante «nativas») — Anonimizar

**Quién / cuándo:** Paola (ejecutado por Claude Code a pedido de Paola), 2026-12-15.
**Fuente de cada dato:** P = prueba propia, salvo donde dice D.

[← Volver a la puerta de entrada](../../docs/README.md) · [B1 sobre MIMIC/Synthea](../salud/B1-anon/ficha.md) ·
[B2 (Presidio + cifrado)](../B2-presidio-cifrado/ficha.md) · [B3 (ARX)](../B3-arx/ficha.md)

Enmascaramiento estático con PostgreSQL Anonymizer sobre `e3_entrenamiento` (Pagila sin los 200 clientes de
control de E3; 799 clientes), usando **solo las funciones que trae la extensión** (variante «nativas»: lo que
haría alguien siguiendo la documentación, sin escribir funciones propias). Pregunta central: ¿alcanza con las
funciones nativas para cubrir las columnas de la lista congelada, y sin romper la base?

## En pocas palabras

- **Las claves no se tocan, así que la integridad no corre riesgo:** a diferencia de MIMIC (donde el
  identificador de paciente es la clave primaria), en Pagila los datos personales están separados de las claves
  (`customer_id`, `address_id`...). Resultado: **37 de 37 FK y 15 PK antes y después, 0 violaciones** en las 132
  restricciones de Pagila (`scripts/integridad.py`).
- **Una columna sensible se queda sin enmascarar, sin que el enmascarado avise:** `address.district` está
  marcada «si» en la lista congelada, pero la extensión **no trae una función para regiones o departamentos**
  (sí para ciudad, código postal y teléfono). Al no haber regla, la columna queda intacta — igual al original —
  y `anonymize_database()` no lo señala como un vacío de cobertura.
- **Esto se ve directamente en el riesgo de privacidad (E3):** singling out univariado da 0,215 (contra 0,99 en
  el peor caso de E3) e inferir `district` da 0,142 — el resto de los ataques no superan al azar. El riesgo bajó
  mucho respecto de no anonimizar nada, pero no a cero, y el motivo concreto es esta columna sin cubrir.
- **Lo que sí cubre, lo cubre bien:** 0 % de nombres o correos iguales al original, formato de correo válido en
  el 100 % de los casos, 0 montos negativos tras `anon.noise`. Un nombre completo se repitió (798 de 799
  distintos): `fake_first_name`/`fake_last_name` salen de un diccionario chico, igual que en MIMIC.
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
  no se toca; el resultado (`b1_nativas`) se copia de vuelta a `pagila-db` para evaluarlo con el mismo
  evaluador (E3) que las demás pruebas de esta función.
- Columnas enmascaradas: las 17 «si» evaluables de `data/columnas_sensibles_borrador.csv` con una función
  nativa razonable (ver tabla abajo). `address.district` queda sin regla (sin función nativa disponible).
- Script: `b1_anon.py` (esta carpeta). Tiempo: 2,1 s copiar la base, 1,3 s enmascarar, 1,5 s copiarla de vuelta.

## Qué se midió y resultado

**Regla aplicada por columna:**

| Columna | Regla |
|---|---|
| `customer.first_name` / `last_name` | `anon.fake_first_name()` / `anon.fake_last_name()` |
| `customer.email` | `anon.fake_email()` |
| `customer.uuid` | función propia (`public.uuid_nuevo()`, un `gen_random_uuid()`) |
| `address.address` | `anon.fake_address()` |
| `address.address2` | `VALUE NULL` (vacía en casi toda la base) |
| `address.district` | **sin función nativa: no se tocó** |
| `address.postal_code` | `anon.fake_postcode()` |
| `address.phone` | `anon.random_phone()` |
| `city.city` | `anon.fake_city()` |
| `staff.first_name` / `last_name` / `email` | igual que customer |
| `staff.username` | `anon.hash(username)` |
| `staff.password` | `VALUE '***'` |
| `staff.picture` | `VALUE NULL` |
| `actor.first_name` / `last_name` | `anon.fake_first_name()` / `anon.fake_last_name()` |
| `payment.amount` | `anon.noise(amount, 0.2)` |

**Integridad** (`scripts/integridad.py`, 132 restricciones de Pagila sobre `b1_nativas`):

| Tipo | Restricciones | Violadas |
|---|---|---|
| FK | 36 | 0 |
| PK | 15 | 0 |
| UNIQUE | 5 | 0 |
| NOT NULL | 75 | 0 |
| CHECK | 1 | 0 |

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

- Calidad: **0,910**, diagnóstico: 0,984.
- Peor forma: `staff.password` (TVComplement 0,000, a propósito), `payment.amount` (KSComplement 0,849).
- Anonymeter (registro persona: `customer`+`address`+`city`+`country`):

| Ataque | Riesgo | Nota |
|---|---|---|
| Singling out univariado | 0,215 | |
| Singling out multivariado | 0,010 | no concluyente |
| Linkability | 0,000 | no concluyente |
| Inferir `district` | 0,142 | la columna sin enmascarar |
| Inferir `city` | 0,000 | no concluyente |
| Inferir `country` | 0,138 | `country` ya está fuera del alcance de A (decisión previa) |
| Inferir `postal_code` | 0,000 | no concluyente |

- DCR: 0,0 % copias exactas, índice de memorización 0,85 (igual de alto que al medir `e3_entrenamiento` sin
  tocar en la validación de E3: la métrica compara contra el control, no contra si hubo o no enmascarado, y acá
  las claves siguen siendo las mismas que en el entrenamiento).
- **Aviso del evaluador:** «ningún `customer_id` de control aparece en la candidata» — esperable, porque
  `e3_entrenamiento` nunca tuvo esos clientes (así se armó el split), no porque B1 haya cambiado las claves.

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
- Requisitos que surgen para el sistema:
  - El paso de «clasificar columna → elegir función de enmascarado» necesita un chequeo explícito: si no hay
    función nativa disponible para una columna marcada sensible, el sistema tiene que frenar o generalizar
    (como mínimo `VALUE NULL`), no dejarla pasar en silencio.
  - Antes de dar por buena una corrida de PostgreSQL Anonymizer, conviene medir el riesgo residual con el
    evaluador común (E3): acá fue la única forma de notar que `district` había quedado sin tocar.

## Evidencia

- `resultados/b1_nativas.json`: reglas aplicadas, columnas sin función nativa, mediciones de formato/reemplazo.
- `resultados/b1_nativas/`: salida de `scripts/integridad.py` y de `evaluar_bd.py` (integridad, calidad,
  privacidad, DCR, conteos por tabla).

## Opcional

- Pendiente: una variante «consistentes» con una función propia para `address.district` (y, si da tiempo,
  para el resto de los cuasi-identificadores), siguiendo el mismo patrón que la variante consistente de
  [B1 sobre MIMIC/Synthea](../salud/B1-anon/ficha.md).
