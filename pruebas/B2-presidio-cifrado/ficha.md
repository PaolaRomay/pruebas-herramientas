# B2 — Presidio con cifrado reversible — Anonimizar

**Quién / cuándo:** Paola, 2026-11-03 (el script, la corrida y esta ficha se hicieron con Claude Code, a pedido de Paola).
**Fuente de cada dato:** D = documentación, P = prueba propia. Salvo donde dice D, todo es P. «Código» = leído en el código fuente de la versión instalada.

[← Puerta de entrada](../../docs/README.md) · [A1 (Presidio)](../A1-presidio/ficha.md) · [E3 (evaluador común)](../E3-chequeos-propios/ficha.md) · [Glosario](../../docs/glosario-y-metodo.md)

## En pocas palabras

- **Cifrar y descifrar funciona sin pérdida:** se recuperaron **4.221 de 4.221 valores** exactos, y la base restaurada quedó **idéntica a la original** (huella md5 por tabla). Con todas las restricciones activas, **0 filas rechazadas y 0 direcciones huérfanas**.
- **Pero el cifrado de Presidio nunca repite el valor** (AES-CBC con IV aleatorio, código) y el `hash` tampoco (sal aleatoria por valor, código). El mismo cliente sale distinto en cada corrida: un JOIN por email entre dos corridas empareja **0 de 799**. Con `replace`, todo queda en una etiqueta y el JOIN devuelve 638.401 filas (798 falsas por fila).
- **Se arregla** con una sal fija (el `hash` admite el parámetro `salt`; código) o con un **cifrado determinista propio** (IV derivado del valor), que el `decrypt` de Presidio descifra sin cambios: 799 de 799 emparejados. El costo es que el mismo valor da siempre el mismo texto: filtra igualdades y frecuencias.
- **Se rompe la relación entre columnas:** el email empieza con `nombre.apellido` en el 100 % de las filas de Pagila; después de proteger cada columna por separado, en **0 %** (en las cinco variantes).
- **Cifrar los identificadores no alcanza para proteger a las personas** (E3, informativo): quedan en claro `district`, `city`, `postal_code` y `create_date`. El riesgo de *singling out* es 0,37 a 0,41 (0,99 con `replace`), y el de inferir el código postal, 0,41 a 0,47. Para comparar: publicar la base tal cual da cerca de 0,99; ARX (B3, según la ficha de Jero, todavía en su rama) da cerca de 0 a 0,02.
- **Tiempo:** anonimizar los 4.221 valores toma entre 0,1 y 0,2 s; guardarlos con `UPDATE`, unos 2 s; descifrarlos, 0,08 s.

## Entorno

- Equipo: Mac M1 (arm64), 8 GB de RAM, macOS 26.1. Python 3.11.17.
- Herramienta: presidio-anonymizer 2.2.364, presidio-structured 0.0.8, pandas 3.0.6, cryptography 48.0.1. Versiones exactas en `requirements.lock.txt`.
- Datos: copia de `e3_entrenamiento` (Pagila sin los 200 clientes de control de E3; 799 clientes y 912 direcciones) **con las 132 restricciones de Pagila**, una copia por variante (`b2_<variante>`).
- Columnas protegidas: `customer.first_name`, `last_name`, `email` y `address.address`, `phone`. 4.221 valores. Las columnas clave (`customer_id`, `address_id` y la FK `customer.address_id`) no se tocan.
- Script: `b2_cifrado.py` (esta carpeta). La clave AES se genera al azar y queda en `salidas_grandes/` (fuera del repo).

## Variantes

| Variante | Qué hace |
|---|---|
| `reemplazo` | `replace` de Presidio: etiqueta (`<PERSON>`, `<EMAIL_ADDRESS>`…) |
| `hash_aleatoria` | `hash` sha256 con la sal aleatoria por valor (comportamiento por defecto) |
| `hash_fija` | `hash` sha256 con una sal fija |
| `aes` | `encrypt` de Presidio (AES-CBC, IV aleatorio) |
| `aes_det` | AES propio con IV = HMAC(valor), en el mismo formato de Presidio (no es una construcción auditada: sirve solo para esta prueba) |

## Qué se midió y resultado

Métricas mínimas del plan para «Anonimizar»: si las FK siguen resolviendo, si se conserva la relación entre columnas, si es reversible y el tiempo.

| Variante | FK y restricciones | Reversible | Mismo valor, misma salida | JOIN por email entre dos corridas | Largo medio de la salida | Riesgo de *singling out* (E3) |
|---|---|---|---|---|---|---|
| `reemplazo` | 0 rechazadas | No | Sí, pero una sola salida por columna | 799/799, con 638.401 filas | 6 | 0,99 |
| `hash_aleatoria` | 0 rechazadas | No | No (0 de 68 nombres repetidos) | 0/799 | 64 | 0,37 |
| `hash_fija` | 0 rechazadas | No | Sí | 799/799 | 64 | 0,41 |
| `aes` | 0 rechazadas | **Sí, 4.221/4.221** | No | 0/799 | 44 a 82 | 0,37 |
| `aes_det` | 0 rechazadas | **Sí, 4.221/4.221** | Sí | 799/799 | 44 a 82 | 0,41 |

- **FK:** como no se tocan las columnas clave, siguen resolviendo trivialmente (36 FK, 15 PK, 5 únicos, 75 NOT NULL y 1 CHECK sin violaciones, según E3). La prueba que sí es exigente es la **consistencia por valor** (columnas 4 y 5), que es lo que haría fallar una clave natural usada en dos tablas.
- **Relación entre columnas:** las columnas sin tocar (ciudad, distrito, código postal) conservan sus relaciones. Las protegidas las pierden entre sí: nombre ↔ email baja de 1,00 a 0,00 en todas las variantes.
- **Reversibilidad completa:** se cifra, se guarda en la base con restricciones, se lee, se descifra con Presidio y se compara con el original. Con `aes` y `aes_det` la restauración deja la base idéntica a la original.
- **Largo:** la salida cifrada mide 44 a 88 caracteres (el email pasa de 33 a 81,5 en promedio). Pagila usa `text`, sin límite; en una columna `varchar(50)` habría fallado.
- **Privacidad (E3, `--tipo anonimizada`, bloques integridad y privacidad):** *linkability* 0 en todas. *Inference* de `postal_code`: 0,45 (`reemplazo`), 0,43, 0,47, 0,47 y 0,41; las demás columnas, entre 0,12 y 0,28. Algunos ataques no superan al azar y E3 los marca como no concluyentes (detalle en `resultados/e3_*/`).

## Esfuerzo

- Horas hasta la primera corrida: *(completar)*.
- Problemas encontrados:
  - El contenedor `pagila-db` de antes del renombre de la carpeta no arrancaba (montaba archivos de la ruta vieja). Hubo que recrearlo.
  - Python 3.11 no admite una barra invertida dentro de una f-string, y `tabulate` no está en el entorno; el script no lo necesita.
  - La corrida completa (cinco variantes con sus evaluaciones de E3) tardó pocos minutos.

## Hallazgos

- **Limitaciones vistas en la práctica:**
  - **El `encrypt` y el `hash` por defecto no mantienen JOINs ni claves naturales:** hace falta una sal fija o un cifrado determinista (con la fuga de igualdades que implica) o una tabla de correspondencia («bóveda» de tokens).
  - **Reversible significa seudonimizar, no anonimizar:** quien tenga la clave recupera todo (marco conceptual del informe, sección 2.1).
  - **Presidio solo trata lo que se le indica:** no cuida los cuasi-identificadores. Para eso hace falta otra técnica (por ejemplo, ARX, B3).
  - **No conserva el formato:** un email cifrado deja de ser un email, y un teléfono cifrado ya no es un teléfono. La aplicación probada puede rechazarlo. Para testing hace falta un valor falso con formato (Faker, D4).
  - Las relaciones **entre las columnas protegidas** (nombre ↔ email) se pierden porque cada columna se trata por separado.
- **Requisitos que surgen para el sistema:**
  - Una **desanonimización controlada** (que se pidió en la reunión) necesita, además del cifrado, **gestión de la clave y registro de quién descifra**: eso no lo resuelve Presidio en lo que se probó.
  - Decidir por columna entre tres modos: irreversible con formato (Faker), reversible determinista (cifrado) o reversible con bóveda.
  - Medir siempre la privacidad **después** de transformar, con un conjunto de control, porque proteger identificadores no baja el riesgo si quedan los cuasi-identificadores.
- **Qué no cubre esta prueba:** solo cinco columnas de `customer` y `address`; sin texto libre; el cifrado determinista propio no está auditado; no se midió el costo de gestionar las claves.

## Evidencia

- `resultados/b2_resumen.md`: entorno y todas las tablas.
- `resultados/b2_tiempos_e_integridad.csv`, `b2_metricas_por_columna.csv`, `b2_join_entre_corridas.csv`, `b2_relacion_nombre_email.csv`, `b2_restauracion.csv`.
- `resultados/e3_<variante>/b2_<variante>/`: la evaluación de E3 de cada variante (integridad y privacidad).

## Opcional

- **Reproducibilidad:** la clave se genera al azar, así que los textos cifrados cambian en cada corrida; las métricas no. Se corrió una vez completa.
- **Cómo repetirlo:** con el entorno activado y la base levantada,
  `python pruebas/E3-chequeos-propios/evaluar_bd.py preparar` y después `python pruebas/B2-presidio-cifrado/b2_cifrado.py` (con `--sin-e3` para saltear la evaluación).
