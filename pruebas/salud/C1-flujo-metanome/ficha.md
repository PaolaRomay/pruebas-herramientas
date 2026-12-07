# C1m-flujo / C1s-flujo — Metanome descubre las relaciones y el script propio extrae el subconjunto — Entender el esquema + Extraer subconjuntos

**Quién / cuándo:** Jero (ejecutado por Claude Code a pedido de Jero), 2026-11-17.
**Fuente de cada dato:** P = prueba propia, salvo donde dice D.

[← C1m subconjunto](../C1-subconjunto/ficha.md) · [F2m herramientas](../F2-relaciones-herramientas/ficha.md) ·
[Ficha de Metanome](../../_herramientas/metanome.md)

En C1m el script de subconjuntos usó las relaciones no declaradas **mapeadas a mano** para MIMIC (etapa 1). En el
sistema final no habrá ese mapa: alguien (una herramienta) tiene que proponerlas antes de extraer. Esta prueba corre
el flujo completo sin conocer la base:

1. exportar las tablas y correr **Metanome (BINDER)**;
2. quedarse con las dependencias de inclusión que pasan los **filtros** (padre único y nombre);
3. pasarle esas relaciones al **script propio** de C1 y extraer;
4. medir la integridad del subconjunto contra la verdad (relaciones conocidas).

Se hizo sobre MIMIC (relaciones no declaradas reales) y sobre **Synthea con todas las FK borradas** (base
`synthea_sin_fk`), donde la verdad son las 40 FK que declaraba el cargador.

## En pocas palabras

- **MIMIC: el subconjunto armado con Metanome es idéntico, tabla por tabla, al que usa el mapa hecho a mano** (10 % y
  50 % de los pacientes): 0 relaciones rotas de 27. Sin relaciones extra (solo el catálogo), se rompen 11 relaciones
  (proveedores y cuidadores): 63 000 filas con el 10 %, 334 000 con el 50 %.
- **Synthea sin FK: con el filtro ampliado, el subconjunto es idéntico al que usa las FK declaradas** (102 558 filas,
  0 relaciones rotas de 41).
- **El filtro de nombre ajustado sobre MIMIC no generaliza:** en Synthea las FK se llaman `patient` → `patients.id`,
  y ese filtro (la hija termina en el nombre de la columna padre) deja pasar 11 de 40. El subconjunto queda con la
  mitad de las filas y 4 relaciones rotas (45 612 filas). Hizo falta un segundo criterio: **el nombre de la hija
  nombra a la tabla padre** (ver decisión 34).
- **Sin ninguna relación** (catálogo vacío), el subconjunto de Synthea son solo los 85 pacientes: íntegro, pero
  inútil. Cero relaciones rotas no alcanza como medida; hay que mirar también qué se perdió.
- **Tiempo del flujo completo:** MIMIC (1,4 M filas) 14 s para descubrir (exportar 4 s, BINDER 7 s, filtros 2 s) y
  5–9 s para extraer. Synthea (2,4 M filas, 708 MB de CSV) 30 s y 6 s.

## Entorno

- Equipo: Mac M5 Pro, 16 GB, macOS 26.6.2. PostgreSQL 16.4 (`pagila-db`), Metanome CLI 1.1.0 + BINDERFile 0.0.2 en
  `eclipse-temurin:21-jre` (como en F2m). `.venv` del repo.
- `F2-relaciones-herramientas/metanome_relaciones.py`: **script general** del paso 1–2 (cualquier base y esquemas):
  exporta a CSV, corre BINDER, perfila en PostgreSQL y escribe un CSV de relaciones por filtro con el formato que lee
  el script de subconjuntos.
- `C1-subconjunto/subconjunto_salud.py` sin cambios, con las configuraciones de esta carpeta.
- `evaluar_flujo.py` (MIMIC) y `evaluar_flujo_synthea.py` (Synthea): cuentan, en cada destino, las filas hijas sin
  padre de cada relación de la verdad y separan las que **rompió el subconjunto** (el padre existe en el origen) de las
  **huérfanas que el origen ya tenía**.

```bash
# 1–2. Relaciones (MIMIC y Synthea sin FK)
.venv/bin/python pruebas/salud/F2-relaciones-herramientas/metanome_relaciones.py mimic_demo mimiciv_hosp,mimiciv_icu resultados/flujo_mimic
createdb -T synthea_p1000 synthea_sin_fk   # y se borran sus 40 FK
.venv/bin/python pruebas/salud/F2-relaciones-herramientas/metanome_relaciones.py synthea_sin_fk synthea resultados/flujo_synthea_sin_fk
# 3. Subconjuntos
for f in pruebas/salud/C1-flujo-metanome/*.json; do .venv/bin/python pruebas/salud/C1-subconjunto/subconjunto_salud.py $f; done
# 4. Evaluación
.venv/bin/python pruebas/salud/C1-flujo-metanome/evaluar_flujo.py
.venv/bin/python pruebas/salud/C1-flujo-metanome/evaluar_flujo_synthea.py
```

## Resultados

### MIMIC (verdad: las 25 no declaradas mapeadas + 2 reales que encontró Metanome en F2m)

| % de pacientes | Relaciones que usa el script | Pacientes | Filas | Relaciones rotas | Filas rotas | Huérfanas que ya estaban |
|---|---|---|---|---|---|---|
| 10 | solo catálogo (51 FK) | 9 | 372 077 | 11 de 27 | 63 245 | 180 |
| 10 | **catálogo + Metanome (23)** | 9 | **374 349** | **0** | **0** | 180 |
| 10 | catálogo + mapa a mano (25), C1m | 9 | 374 349 | 0 | 0 | 180 |
| 50 | solo catálogo | 47 | 719 036 | 11 de 27 | 334 132 | 231 |
| 50 | **catálogo + Metanome** | 47 | **732 996** | **0** | **0** | 231 |
| 50 | catálogo + mapa a mano, C1m | 47 | 732 996 | 0 | 0 | 231 |

- Los conteos por tabla de «Metanome» y «mapa a mano» son **idénticos** en las 31 tablas.
- Las relaciones que rompe el catálogo solo: 6 × `*_provider_id → provider` y 5 × `caregiver_id → caregiver`
  (las tablas sin PK). Las demás no declaradas (`labevents → admissions`…) no se rompen porque el paciente ya arrastra
  esas filas por otras relaciones.
- **Las 5 relaciones con huérfanas que Metanome no ve** (`emar.poe_id → poe`…) **tampoco se rompen**: sus padres
  entran igual por el paciente. Es suerte del esquema de MIMIC, no una propiedad del flujo.
- Metanome agrega 23 relaciones (20 no declaradas + `poe.discontinued_by_poe_id`, `procedureevents.linkorderid` y
  la falsa `icustays.intime → transfers.intime`); la falsa no agrega filas.

### Synthea sin FK (verdad: las 40 FK del cargador + `claims_transactions.placeofservice → organizations.id`)

| Relaciones que usa el script | Propuestas | FK recuperadas | Filas | Relaciones rotas | Filas rotas |
|---|---|---|---|---|---|
| ninguna (catálogo vacío) | 0 | 0 | 85 | 0 de 41 | 0 |
| Metanome + filtro de nombre (F2m) | 13 | 11 de 40 | 50 058 | 4 de 41 | 45 612 |
| **Metanome + filtro ampliado** | 42 | **40 de 40** | **102 558** | **0** | **0** |
| referencia: FK declaradas (C1s, `synthea_c1_10`) | — | — | 102 558 | 0 | 0 |

- Conteos por tabla de «ampliado» y la referencia: **idénticos** en las 18 tablas.
- Con el filtro de nombre se rompen `encounters.organization`, `encounters.payer`, `providers.organization` y
  `placeofservice`: faltan los padres de los encuentros, y con ellos la mitad de las filas.
- `placeofservice → organizations.id` es real y no la deja pasar ningún filtro de nombre. No se rompe porque las
  organizaciones entran por `encounters.organization`.

## Hallazgos

- **El flujo «Metanome → filtros → script propio» reemplaza al mapa hecho a mano** en las dos bases, con los mismos
  subconjuntos. Es la evidencia más fuerte de que la funcionalidad F2 (entender el esquema) se puede automatizar con
  herramientas abiertas.
- **Los filtros de nombre son la parte frágil:** el primero se eligió mirando MIMIC y falló en Synthea. El ampliado
  funciona en las dos, pero se agregó después de ver Synthea (riesgo de sobreajuste). Hace falta una tercera base para
  confirmarlo; en el sistema, la revisión humana de las propuestas sigue siendo necesaria.
- **El filtro «padre único» sí generaliza:** en las dos bases deja pasar todas las FK reales (51 de 51; 40 de 40).
- **«0 relaciones rotas» no alcanza:** un subconjunto sin relaciones también da 0. La evaluación tiene que comparar
  qué se trae (filas por tabla) con una referencia o con la proporción esperada.

## Limitaciones

- Una sola semilla de pacientes por porcentaje (las mismas de C1m y C1s, para poder comparar).
- La verdad de MIMIC sigue siendo el mapa hecho a mano más lo que encontró Metanome; puede faltar alguna relación.
- Synthea sin FK es un caso artificial (las FK existían y se borraron): el esquema está bien nombrado y los datos son
  limpios (sin huérfanas). Una base real con relaciones sin declarar suele tener también datos sucios.
- Solo relaciones de una columna (limitación de los jar de Metanome, ver F2m).

## Evidencia

- `resultados/evaluacion.json` / `.md` (MIMIC) y `resultados/evaluacion_synthea.json` / `.md`: relaciones rotas por
  subconjunto y por relación.
- `resultados/<subconjunto>/manifiesto.json` y `conteos.csv`: tiempos, rondas, escala y filas por tabla.
- `../F2-relaciones-herramientas/resultados/flujo_mimic`, `flujo_synthea` y `flujo_synthea_sin_fk`: CSV de relaciones
  por filtro y `resumen.json` (tiempos y conteos).
- Bases en `pagila-db`: `mimic_flujo_*`, `synthea_sin_fk`, `synthea_flujo_*` (fuera del repo).
