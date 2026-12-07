# F2u / F2e — SchemaSpy y Metanome descubren relaciones en las bases en español — Entender el esquema

**Quién / cuándo:** Jero (ejecutado por Claude Code a pedido de Jero), 2026-12-06.
**Fuente de cada dato:** P = prueba propia.

[← Pruebas en español](../README.md) · [F2m / F2s (MIMIC y Synthea)](../../salud/F2-relaciones-herramientas/ficha.md) ·
[Bases](../_bases/clinica.md)

## En pocas palabras

- **Es la tercera base que pedía C1-flujo:** ¿los filtros de nombre de F2m / F2s sirven con nombres en español?
  **No:** el filtro ampliado encuentra **1 de las 6** relaciones no declaradas (y 2 de las 4 declaradas).
- **Los datos sí generalizan, otra vez:** Metanome + «padre único» deja pasar **las 10 relaciones** en las dos bases
  (como 51 de 51 en MIMIC y 40 de 40 en Synthea), pero entre 72 propuestas (precisión 0,14).
- **SchemaSpy encuentra 1 de 6** (`paciente.cod_prestador → prestador.cod_prestador`, la única con el mismo nombre
  que la PK).
- **Filtro nuevo, `espanol`** (convenciones de nombres en castellano: el identificador antes o después, `id_`,
  `cod_`, `codigo_`, `nro_`…): **10 de 10, sin falsos**, en las dos bases. Pero se escribió conociendo cómo se
  nombraron las bases (las generamos nosotros), así que **es un resultado optimista** (ver Limitaciones).
- Sobre MIMIC y Synthea, `espanol` no rompe nada si se usa junto con el ampliado (70 de 71 y 40 de 40, como antes).
  Solo, pierde 4 de Synthea (`appointmentid → encounters.id`, `…insuranceid → payers.id`).
- **Para el sistema:** se confirma lo de F2s: los datos (Metanome + padre único) son la señal robusta; los filtros de
  nombre dependen del idioma y de la costumbre de cada base. Hay que combinar varias reglas de nombre y **mostrar al
  usuario las propuestas ordenadas** en lugar de descartar las que no pasan un filtro.

## Entorno

- Igual que F2m / F2s: Metanome CLI 1.1.0 + BINDER 0.0.2 (Java 21 en Docker), SchemaSpy 7.0.2 en Docker, contra
  `clinica_uy` y `clinica_es` en `pagila-db`.
- `metanome_relaciones.py` de F2s **sin cambios**; `f2_espanol.py` (esta carpeta) agrega el filtro `espanol` y mide.
- SchemaSpy se corrió sobre las bases tal cual (con sus 4 FK declaradas); se cuentan solo las relaciones implícitas.

```bash
.venv/bin/python pruebas/salud/F2-relaciones-herramientas/metanome_relaciones.py clinica_uy public \
  ../../espanol/F2-relaciones/resultados/clinica_uy        # y clinica_es
docker run --rm -v "$PWD/pruebas/espanol/F2-relaciones/salidas_grandes/schemaspy_clinica_uy":/output \
  schemaspy/schemaspy:7.0.2 -t pgsql11 -host host.docker.internal -port 55432 -db clinica_uy -u postgres -p postgres -s public
.venv/bin/python pruebas/espanol/F2-relaciones/f2_espanol.py
```

## Verdad

10 relaciones por base, todas sin huérfanas: 4 declaradas (`profesional.id_centro`, `contacto_emergencia.paciente_id`,
`diagnostico.consulta_id`, `receta.id_consulta`) y 6 no declaradas:

| Hija | Padre | Qué tiene de difícil el nombre |
|---|---|---|
| `paciente.cod_prestador` | `prestador.cod_prestador` | nada (mismo nombre) |
| `consulta.paciente_id` | `paciente.id_paciente` | id antes / id después |
| `consulta.cod_profesional` | `profesional.id_profesional` | prefijos distintos |
| `consulta.centro` | `centro.id_centro` | la hija se llama como la tabla |
| `diagnostico.codigo_cie10` | `cie10.codigo` | la padre se llama solo «codigo» |
| `resultado_lab.consulta` | `consulta.id_consulta` | la hija se llama como la tabla |

## Resultados (iguales en UY y ES)

| Variante | Propuestas | Declaradas | No declaradas | Fuera de la verdad | Precisión |
|---|---|---|---|---|---|
| SchemaSpy (implícitas) | 1 | — | 1 de 6 | 0 | 1,00 |
| Metanome, todas las IND | 104 (UY) / 105 (ES) | 4 de 4 | 6 de 6 | — | — |
| Metanome + padre único | 72 | 4 de 4 | **6 de 6** | 62 | 0,14 |
| Metanome + nombre (F2m) | 3 | 2 de 4 | 1 de 6 | 0 | 1,00 |
| Metanome + nombre_tabla (F2s) | 3 | 2 de 4 | 1 de 6 | 0 | 1,00 |
| Metanome + ampliado (F2s) | 3 | 2 de 4 | **1 de 6** | 0 | 1,00 |
| **Metanome + padre único + espanol** | **10** | **4 de 4** | **6 de 6** | **0** | **1,00** |

**Tiempo:** 1–2 s exportar, 3,5–4,4 s BINDER, 0,1 s filtros; SchemaSpy 4 s. Bases de ~38 000 filas.

### El filtro `espanol` sobre las otras bases

| Base | ampliado | espanol | ampliado o espanol |
|---|---|---|---|
| MIMIC demo (71 que se cumplen) | 70, 3 fuera | 70, 2 fuera | 70, 3 fuera |
| Synthea (40 FK) | 40, 2 fuera | 36, 2 fuera | 40, 2 fuera |
| clinica_uy / clinica_es (10) | 3, 0 fuera | 10, 0 fuera | 10, 0 fuera |

## Hallazgos

- **Los filtros de F2m / F2s estaban atados al inglés:** `nombre` necesita que la hija termine en el nombre de la
  padre (`admit_provider_id → provider_id`), y en español el «id» va adelante (`paciente_id` vs `id_paciente`);
  `nombre_tabla` espera tablas en plural con `s` y la PK `id`.
- **Las 62 propuestas falsas de «padre único»** vienen de los ids autoincrementales: cualquier columna de enteros
  1…N queda contenida en la PK de una tabla con más filas (`centro.id_centro ⊆ consulta.id_consulta`,
  `consulta.centro ⊆ receta.id_receta`…). Es el mismo ruido que en MIMIC y Synthea; un filtro de nombre (cualquiera)
  lo elimina.
- **Tercera base, misma conclusión:** «padre único» no pierde ninguna relación en ninguna de las cuatro bases; los
  nombres hay que tratarlos como una señal más para ordenar, no como filtro fijo.

## Limitaciones

- **Riesgo de sobreajuste del filtro `espanol`:** el plan pedía ajustar la regla sin mirar la verdad, pero las bases
  las generamos nosotros y los nombres ya se conocían. La regla se escribió a partir de convenciones generales
  (prefijos y sufijos de clave en castellano) y se probó también en MIMIC y Synthea, pero el 10 de 10 hay que leerlo
  como techo. Para medirlo de verdad hace falta una base en español que no hayamos hecho nosotros (pregunta abierta 1
  del plan: un esquema real de un prestador).
- Bases chicas (2 000 pacientes): con más filas, menos columnas quedarían únicas «por casualidad».

## Evidencia

- `resultados/<base>/relaciones_<filtro>.csv` y `resumen.json` (de `metanome_relaciones.py`),
  `resultados/<base>/relaciones_espanol.csv`, `resultados/f2_espanol.json` y `.md`.
- CSV exportados en `pruebas/salud/F2-relaciones-herramientas/salidas_grandes/<base>/` y salida de SchemaSpy en
  `salidas_grandes/` de esta carpeta (fuera del repo).
