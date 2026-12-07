# A5u / A5e — `anon.detect` (PostgreSQL Anonymizer) con nombres de columna en español — Detectar

**Quién / cuándo:** Jero (ejecutado por Claude Code a pedido de Jero), 2026-12-05.
**Fuente de cada dato:** P = prueba propia, D = documentación.

[← Pruebas en español](../README.md) · [A5m / A5s (inglés)](../../salud/A5-anon-detect/ficha.md)

## En pocas palabras

- PostgreSQL Anonymizer trae diccionarios de nombres de columna en **inglés (78) y francés (94)**; **no en español**
  (P, `anon.identifier`).
- Con los diccionarios que trae: **0 columnas detectadas** en las dos bases (P).
- Con un **diccionario propio en español** (`diccionario_es.sql`: traducción entrada por entrada del inglés, 61
  nombres, escrito sin mirar nuestras columnas): 21 (UY) y 22 (ES) columnas, **precisión 0,76–0,77, recall
  0,38–0,39, F1 0,51–0,52** (P). Mejor que en inglés sobre MIMIC / Synthea (F1 0,02–0,08), porque nuestro esquema
  usa nombres «de manual» (`nombre`, `telefono`, `correo`).
- **No ve los documentos** (cédula, DNI): el diccionario original no tiene la categoría «documento nacional», así que
  la traducción tampoco. Solo `nss` (ES) cae en «seguridad social».
- **Cae en los señuelos:** `centro.nombre` y `prestador.nombre` como nombres de persona, `centro.direccion` y
  `centro.telefono` como datos personales. Coincidencia exacta de nombre, sin mirar valores ni tabla.

## Entorno

- Contenedor `salud-anon` (imagen `registry.gitlab.com/dalibo/postgresql_anonymizer:stable`) con el esquema de
  `clinica_uy` y `clinica_es` sin filas, más `diccionario_es.sql`.
- Script: `a5_anon_detect_es.py` (reusa el de A5m / A5s sin modificarlo; corre los diccionarios `en_US`, `fr_FR` y
  `es_ES`).

```bash
for b in clinica_uy clinica_es; do
  docker exec salud-anon psql -U postgres -c "create database $b"
  docker exec pagila-db pg_dump -U postgres --schema-only --no-owner --no-privileges $b \
    | docker exec -i salud-anon psql -U postgres -d $b
  docker exec salud-anon psql -U postgres -d $b -c "select anon.init()"
  docker exec -i salud-anon psql -U postgres -d $b < pruebas/espanol/A5-anon-detect/diccionario_es.sql
done
.venv/bin/python pruebas/espanol/A5-anon-detect/a5_anon_detect_es.py --base clinica_uy   # y clinica_es
```

## Resultados

| Base | Diccionario | Detectadas | Precisión | Recall | F1 | Etiqueta bien |
|---|---|---|---|---|---|---|
| UY | en_US / fr_FR | 0 | — | 0 | 0 | 0/22 |
| UY | es_ES (propio) | 21 | 0,76 | 0,38 | 0,51 | 11/22 |
| ES | en_US / fr_FR | 0 | — | 0 | 0 | 0/23 |
| ES | es_ES (propio) | 22 | 0,77 | 0,39 | 0,52 | 11/23 |

Tiempo: menos de 1 s.

## Hallazgos

- **Agregar un idioma es fácil** (un `insert` en `anon.identifier`), pero el método (nombre exacto) no generaliza:
  depende de que la base use los nombres del diccionario. Sirve, a lo sumo, como pista barata para el LLM.
- Confirma A5m / A5s: no es candidata como detector del sistema.

## Evidencia

- `resultados/<base>/a5<u|e>_columnas.csv` y `a5<u|e>_corrida.md` (columnas detectadas con su categoría).
- `diccionario_es.sql`.
