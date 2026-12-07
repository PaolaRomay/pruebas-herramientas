# B1u / B1e — PostgreSQL Anonymizer con datos en español — Anonimizar

**Quién / cuándo:** Jero (ejecutado por Claude Code a pedido de Jero), 2026-12-07.
**Fuente de cada dato:** P = prueba propia, D = documentación.

[← Pruebas en español](../README.md) · [B1m / B1s (MIMIC y Synthea)](../../salud/B1-anon/ficha.md) ·
[C1u / C1e (subconjunto)](../C1-subconjunto/ficha.md) · [Texto libre (etapa 2)](../AT-texto-libre/ficha.md)

## En pocas palabras

- **La extensión no tiene datos falsos en español** (P): `anon.dummy_*_locale` solo acepta `en_US`, `fr_FR`,
  `pt_BR`, `ar_SA`, `ja_JP`, `zh_CN` y `zh_TW`; con `es_ES` o `es_AR` da error. Con lo que trae, un paciente
  uruguayo pasa a llamarse «Karolann Grant».
- **Con las funciones nativas, la base queda íntegra pero inservible para un país:** 0 de 162 cédulas / DNI
  válidos, 0 credenciales y 0 NSS con su formato, ~40 % de los teléfonos fuera del formato del país, solo 34 de 162
  nombres en español, 0 correos coherentes con el nombre, y las fechas desordenadas (121–142 recetas que terminan
  antes de empezar, 368–404 resultados de laboratorio antes de su consulta). El texto libre queda **entero**.
- **`anon.partial` sobre la cédula o el DNI hace fallar toda la anonimización:** produce valores repetidos, la
  columna es única y la transacción se revierte. Hubo que pasar a `anon.hash` (64 caracteres hexadecimales).
- **Con funciones propias en español (`masc_es.sql`), todo se mantiene:**
  - 162 de 162 documentos válidos (dígito de la cédula, letra del DNI / NIE, control del NSS), todos distintos y
    ninguno igual al original; un NIE sigue siendo NIE;
  - nombres en español y coherentes con el sexo (162 de 162), correos coherentes con el nombre, teléfonos con el
    prefijo del país;
  - un único desplazamiento de fechas por paciente (162 de 162) y **0 incoherencias nuevas**.
- **Texto libre coherente con las columnas:** GLiNER2 detecta y cada fragmento pasa por la misma función que su
  columna. El nombre del paciente en el texto coincide con el de la columna en 164 de 165 (UY) y 207 de 217 (ES), y
  el documento en 53 de 54 y 67 de 67. Quedan en el texto el 5–6 % de los datos originales: direcciones que GLiNER no
  detecta y localidades que se llaman como su departamento.
- **Para el sistema:** el país tiene que elegir el juego de funciones (documentos, nombres, teléfonos), igual que
  elegía los reconocedores de Presidio en A1u / A1e; y el texto libre se anonimiza con las **mismas** funciones que
  las columnas, para no contradecirse.

## Entorno

- PostgreSQL Anonymizer 3.3.2 sobre PostgreSQL 18.6 (contenedor `salud-anon`, imagen amd64 emulada en la Mac), igual
  que B1m / B1s. Copia de los subconjuntos `clinica_uy_c1_espanol` y `clinica_es_c1_espanol` (C1u / C1e: 162
  pacientes, ~3 200 filas cada uno); el origen no se modifica.
- `masc.sql` de B1m / B1s (hash con sal, desplazamiento de fechas por paciente) + `masc_es.sql` (esta carpeta) +
  `b1_anon_es.py` (copia, reglas, texto libre, enmascaramiento y mediciones). GLiNER2 de la etapa 2 para el texto.
- Reglas generadas desde la verdad congelada (`verdad_columnas.csv`): toda columna `ident_*` (salvo los ids internos),
  las fechas, los lugares y el código postal tienen regla; el script falla si alguna queda sin regla. 23 columnas
  por base.

```bash
.venv/bin/python pruebas/espanol/B1-anon/b1_anon_es.py --pais uy --variante nativas   # y espanol; --pais es
```

### Reglas

| Dato | `nativas` (solo la extensión) | `espanol` (funciones propias) |
|---|---|---|
| Nombres y apellidos | `anon.pseudo_first_name` / `pseudo_last_name` (inglés) | palabra por palabra, de listas en español (UY: las del generador; ES: Faker `es_ES`), respetando mujer / hombre / ambiguo; nunca el mismo |
| Nombre completo del familiar | `anon.dummy_name()` (una regla admite una sola llamada: no se puede concatenar) | ídem nombres |
| Cédula / DNI / NIE | `anon.hash` (con `anon.partial` falla, ver arriba) | número seudónimo + dígito o letra de control correctos; misma forma escrita (`1.234.567-8`) |
| NSS, credencial cívica | `anon.partial` | NSS: misma provincia + control mod 97; credencial: serie y número con el formato |
| CIP, n.º de afiliado, registro MSP, colegiado | `anon.partial` | mismo formato (dígito por dígito, letra por letra) |
| Teléfono | `anon.partial` | mismo prefijo de país y 2 primeros dígitos; el resto seudónimo |
| Correo | `anon.dummy_free_email()` | `nombre.apellido` seudónimos, mismo dominio |
| Dirección | `anon.fake_address()` (EE. UU.) | otra calle del país, otro número |
| Localidad | `anon.pseudo_city` | generalizada al departamento / provincia |
| Código postal | `anon.partial` | 2 primeros dígitos |
| Fechas | `anon.dnoise` (±180 días, por fila) | `masc.desplazar` por paciente (recetas y resultados, por el paciente de su consulta) |
| Texto libre | sin cambios (la extensión no detecta) | GLiNER2 + las mismas funciones; edades, centros y profesiones quedan |
| Ids internos, datos de salud | quedan | quedan |

## Resultados (162 pacientes por base)

| Medición | UY nativas | UY espanol | ES nativas | ES espanol |
|---|---|---|---|---|
| FK válidas | 5 de 5 | 5 de 5 | 5 de 5 | 5 de 5 |
| Documento del paciente válido | **0** | **162** | **0** | **162** |
| Documentos distintos / iguales al original | 162 / 0 | 162 / 0 | 162 / 0 | 162 / 0 |
| Documento del familiar válido (UY) | 0 de 58 | 58 de 58 | — | — |
| Credencial con formato (UY) / NSS válido (ES) | 0 de 130 | 130 de 130 | 0 de 137 | 137 de 137 |
| Teléfono con el formato del país | 92 de 156 | 156 de 156 | 99 de 155 | 155 de 155 |
| Nombre en español | 34 | 162 | 34 | 162 |
| Nombre coherente con el sexo | 18 | 162 | 17 | 162 |
| Correos (origen: 118 UY, 119 ES) | **162** (inventa los que no había) | 118 | **162** | 119 |
| Correo coherente con el nombre | 0 | 118 de 118 | 0 | 119 de 119 |
| Un único desplazamiento de fechas por paciente | 0 de 162 | 162 de 162 | 0 de 162 | 162 de 162 |
| Receta que termina antes de empezar (origen 0) | **121** | 0 | **142** | 0 |
| Receta antes de su consulta (origen 0) | **189** | 0 | **217** | 0 |
| Resultado de laboratorio antes de su consulta (origen 0) | **368** | 0 | **404** | 0 |
| Consulta antes del nacimiento (origen 22 UY / 18 ES) | 24 | 22 | 16 | 18 |
| **Texto:** datos originales que quedan enteros | 882 de 882 | 50 de 882 | 923 de 923 | 43 de 923 |
| Texto: nombres con alguna palabra original | 312 de 312 | 8 de 312 | 393 de 396 | 16 de 396 |
| Texto: nombre del paciente igual que en la columna | 0 de 165 | 164 de 165 | 0 de 217 | 207 de 217 |
| Texto: documento igual que en la columna | 0 de 54 | 53 de 54 | 0 de 67 | 67 de 67 |
| Tiempo de enmascarar (s) | 0,9 | 2,4 (+ 20 s de GLiNER2) | 1,0 | 3,0 (+ 20 s) |

Las consultas anteriores al nacimiento ya estaban en el origen: es un defecto del generador (bebés con consultas
previas), no de la anonimización.

**Lo que queda en el texto (`espanol`):** direcciones (28 de 82 en UY, 29 de 50 en ES: GLiNER2 tiene recall 0,78 y
0,31 para direcciones, ver etapa 2) y localidades (22 de 82 y 13 de 50; en UY, 17 de las 22 son ciudades que se
llaman como su departamento, como Montevideo, así que generalizar deja el mismo nombre). Los nombres que no
coinciden con la columna son fragmentos que GLiNER2 cortó por la mitad («Valeria» sin «Sola»).

## Hallazgos

- **La integridad sale gratis; el formato y la coherencia, no** (igual que en B1m / B1s). Un documento inválido
  rompe cualquier validación posterior (sistema que verifica la cédula), y la extensión no conoce ningún documento
  de ningún país.
- **Una sola llamada por regla** limita bastante: no se puede armar «nombre + apellido» con funciones nativas, ni
  pasar dos columnas a una función que no sea propia.
- **Las funciones nativas inventan datos:** `dummy_free_email()` pone un correo a los 44 pacientes que no tenían. Para
  un subconjunto de prueba puede ser aceptable; para análisis de completitud, no.
- **Reemplazar palabra por palabra** (cada nombre original siempre por el mismo seudónimo) es lo que da la coherencia
  entre columnas y texto, pero **conserva las frecuencias**: el nombre más común sigue siendo el más común. Con
  listas chicas (UY: ~23 nombres) es una sustitución reversible por frecuencias si alguien conoce la distribución
  original. Es el mismo compromiso que `anon.pseudo_*`.
- **Nombres ambiguos:** José, María, Rosario, Reyes… están en las listas de mujer y de hombre de Faker; hubo que
  tratarlos como un grupo aparte para que el seudónimo respete el sexo y siga siendo coherente con el texto.
- **El cuello de botella del texto es la detección, no el reemplazo:** todo lo que GLiNER2 encontró quedó bien
  reemplazado; lo que queda es lo que no detectó.

## Limitaciones

- Subconjuntos chicos (162 pacientes); bases generadas por nosotros (los formatos son exactamente los esperados).
- Las listas de reemplazo de Uruguay son las mismas del generador (pocos nombres); en un sistema real harían falta
  listas más grandes (por ejemplo, de nombres del INE o de la Intendencia).
- Las políticas (±180 días, localidad al departamento, código postal a 2 dígitos) son una propuesta, no validada con
  la Ley 18.331 ni con el RGPD.
- No se midió reversión (ver B1m / B1s: con la sal se revierte; sin ella, no hay forma conocida).

## Evidencia

- `resultados/<pais>_<variante>.json`: reglas aplicadas, conteos y métricas (sin valores).
- Las bases anonimizadas (`b1u_*`, `b1e_*`) quedan en `salud-anon`.
