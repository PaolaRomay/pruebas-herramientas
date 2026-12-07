# f01 · Flujo recomendado — de la base de producción a la copia validada

**Quién / cuándo:** Jero (ejecutado por Claude Code a pedido de Jero), 2026-12-07.
**Fuente de cada dato:** P = prueba propia.

[← Prototipo](../../README.md) · [Resultados de todas las corridas](../../resultados.md)

## En pocas palabras

- **Las herramientas funcionan encadenadas** en las 4 bases (`clinica_uy`, `clinica_es`, MIMIC demo, Synthea sin
  FK), sin intervención y con la revisión humana simulada. Integridad perfecta, ningún paciente de control en el
  subconjunto, reglas de negocio iguales al origen y **todas las consultas de negocio conservadas** (15, 15, 17 y 14).
- **Las 4 salidas quedan «rechazadas» por privacidad:** el riesgo de inferencia de Anonymeter da 0,88–0,99, contra
  0,5 como máximo. Es el mismo dilema de las pruebas por herramienta: anonimizar identificadores no alcanza, porque
  sexo, edad y ubicación siguen siendo los reales. **Lo que falta es generalizar los cuasi-identificadores (f05,
  ARX)**, y el bloqueo hace lo que tiene que hacer: no entrega una copia riesgosa.
- **Lo que pierde el flujo frente a las herramientas solas está en la detección:** lo que el LLM no marca no se
  anonimiza. En MIMIC quedan sin cambiar 13 ids de evento y de orden (`labevent_id`, `pharmacy_id`, `orderid`…) y en
  Synthea 4 ids de registro y 5 columnas del profesional. En la clínica (política del país) no se escapa ningún
  identificador: 0 de 21 columnas con valores originales.
- **Lo nuevo del flujo, generar las reglas desde lo detectado, funciona:** de 35 a 124 reglas por base, con la clave
  del paciente encontrada por las relaciones de Metanome (fechas desplazadas por paciente en 5 a 47 columnas) y la
  misma función a los dos lados de cada relación (2 a 5 reglas propagadas que el detector no había marcado).
- **Tiempo:** 5–6 minutos en la clínica y 20–33 en Synthea y MIMIC. Las dos terceras partes son el LLM (una consulta
  por tabla) y, en MIMIC, el enmascarado de 640 000 filas con la imagen amd64 emulada (11 min).

## Qué hace cada paso

| # | Paso | Herramienta (prueba de origen) | Entra → sale |
|---|---|---|---|
| 1 | esquema | catálogo de PostgreSQL | base → tablas, tipos, PK, FK, filas |
| 2 | relaciones | Metanome BINDER + filtros `ampliado` ∪ `espanol` (F2m / F2s / F2u / F2e) | datos → relaciones propuestas |
| 3a | detección | LLM local con la política del país + Presidio en cascada (A2, A1, A6) | esquema y 5 valores por columna → columnas sensibles |
| 3b | texto libre | GLiNER2 sobre las columnas de texto largo (etapa 2 en español) | 50 valores por columna → columnas con datos adentro |
| 4 | revisión | humana, simulada: aprueba todo | → catálogo y relaciones aprobados |
| 5 | subconjunto | script propio (C1) | base → muestra íntegra, sin pacientes de control |
| 6 | anonimizar | PostgreSQL Anonymizer con reglas **generadas** (B1) + GLiNER2 en el texto | subconjunto → copia anonimizada |
| 7 | validar | E3 (integridad, reglas, calidad, Anonymeter, ARX) + F1, **con bloqueo** | → «entregada» o «rechazada» |
| 8 | trazabilidad | manifiesto | versiones, parámetros, tiempos y métricas de cada paso |

Muestras y pacientes de control: los de C1 (162, 162, 47 y 85 pacientes), para poder comparar con las pruebas por
herramienta.

### Cómo se generan las reglas (paso 6)

Cada regla sale de la entidad aprobada, del tipo de la columna y de un perfil de sus valores; no se mira la verdad
ni el nombre de la columna:

| Entidad | Regla |
|---|---|
| Nombre | palabra por palabra, del mismo sexo, de listas del país (UY del generador, ES y EN de Faker) |
| Documento, seguridad social | con dígito o letra de control válidos si los valores lo son (cédula, DNI / NIE, NSS); si no, mismo formato |
| Teléfono, correo | mismo prefijo; correo coherente con los nombres |
| Ubicación | queda si tiene ≥ 5 filas por valor (departamento, provincia, condado); las más finas se generalizan a ella; dirección: otra; código postal a 2 dígitos; coordenadas a 1 decimal |
| Fecha | desplazada por paciente (±180 días); la clave del paciente se busca siguiendo las relaciones aprobadas, con una tabla de mapeo si está a 2 o más saltos |
| Id de persona o de profesional | ids enteros: permutación con clave (sin colisiones); UUID: hash con el mismo formato |
| Número marcado como teléfono o documento | se trata como id (Presidio marca ids enteros como teléfonos) |
| Salud, demográfico, categorías | quedan (son la utilidad; generalizarlas es de f05) |

## Resultados

| Medición | clinica_uy | clinica_es | MIMIC | Synthea |
|---|---|---|---|---|
| Detección: F1 (precisión / exhaustividad) | 0,93 (0,89 / 0,98) | 0,94 (0,90 / 0,98) | 0,86 (0,91 / 0,81) | 0,82 (0,80 / 0,85) |
| Columnas sensibles que el revisor tendría que agregar | 1 | 1 | 47 | 24 |
| Texto libre marcado por GLiNER2 | `observaciones` | `observaciones` | ninguna (10 candidatas) | ninguna (17 candidatas) |
| Relaciones no declaradas encontradas | 6 de 6 | 6 de 6 | 20 de 25 (+3 fuera de la verdad) | 40 de 40 (+2) |
| Subconjunto: pacientes / filas | 162 / 3 167 | 162 / 3 499 | 47 / 639 942 | 85 / 102 558 |
| Pacientes de control adentro | 0 | 0 | 0 | 0 |
| Reglas generadas (propagadas por relaciones) | 35 (2) | 35 (3) | 124 (3) | 117 (5) |
| Fragmentos de texto reemplazados | 808 | 872 | — | — |
| Integridad (FK sin padre + PK repetidas) | 0 | 0 | 0 | 0 |
| Reglas de negocio violadas (en el subconjunto real) | 22 (22) | 18 (18) | 0 (0) | 36 (36) |
| Consultas de negocio que se conservan | **15 de 15** | **15 de 15** | **17 de 17** | **14 de 14** |
| Calidad (SDMetrics) | 0,74 | 0,72 | 0,99 | 0,94 |
| Riesgo: singling out / linkability / inference | 0,13 / 0,26 / **0,99** | 0,08 / 0,23 / **0,98** | **0,89** / 0,28 / **0,88** | 0,28 / 0,31 / **0,97** |
| Columnas identificadoras con > 5 % de filas sin cambiar | 0 de 21 | 0 de 21 | 13 de 89 | 9 de 64 |
| **Veredicto** | **rechazada** | **rechazada** | **rechazada** | **rechazada** |
| Tiempo total | 4,7 min | 5,9 min | 33,2 min | 20,1 min |

Las violaciones de reglas del subconjunto real son defectos de los orígenes (consultas antes del nacimiento en la
clínica, encuentros fuera de fecha en Synthea), que la anonimización no agrega ni corrige.

### Herramienta sola contra herramienta dentro del flujo

| | Sola (prueba) | Dentro de f01 |
|---|---|---|
| Detección, clínica | A6u / A6e cascada: F1 0,93 | 0,93 / 0,94 |
| Relaciones, clínica | F2u / F2e filtro `espanol`: 6 de 6 | 6 de 6 |
| Relaciones, Synthea sin FK | C1s-flujo filtro ampliado: 40 de 40 | 40 de 40 |
| Anonimización, clínica (UY / ES) | B1u / B1e funciones en español: 15 de 15, inferencia 0,99 / 0,97, calidad 0,74 / 0,72 | 15 de 15, 0,99 / 0,98, 0,74 / 0,72 |
| Anonimización, MIMIC | B1m consistentes (reglas a mano): 17 de 17, inferencia 0,75, singling out 0,72, calidad 0,91 | 17 de 17, 0,88, 0,89, 0,99 |
| Anonimización, Synthea | B1s consistentes (reglas a mano): 14 de 14, inferencia 0,87, calidad 0,90 | 14 de 14, 0,97, 0,94 |

En la clínica, las reglas generadas igualan a las escritas a mano. En MIMIC y Synthea protegen menos y conservan más
calidad: las reglas a mano de B1m / B1s también generalizaban la edad a décadas y la geografía según HIPAA, y el
generador deja los datos demográficos como están (eso queda para f05).

## Hallazgos

- **La revisión humana es el punto crítico del flujo, no un trámite.** Con «aprobar todo», los identificadores que el
  LLM no marca llegan sin cambiar a la copia (ids de evento y de orden de MIMIC, ids de registro de Synthea). En la
  clínica, con la política del país, la detección es casi completa. El sistema tiene que mostrarle al revisor qué no
  se marcó y por qué (p. ej., columnas únicas o con forma de id).
- **Las reglas no se pueden pensar columna por columna:** cuando el detector marca solo un lado de una relación
  (`resultado_lab.consulta` sí, `consulta.id_consulta` no), enmascarar solo ese lado rompe la relación. Propagar la
  regla por las relaciones de Metanome lo resolvió en las 4 bases (0 FK sin padre).
- **La clave del paciente se obtiene de las relaciones descubiertas:** con eso, las fechas de recetas, resultados y
  diagnósticos se desplazan igual que las de su paciente, sin escribir nada a mano para cada base.
- **Presidio marca ids enteros como teléfonos** (`id_receta`, `id_diagnostico`), y la cascada los agrega. El generador
  lo resuelve tratando como id todo número marcado como dato personal.
- **Conservar el largo de un id chico produce colisiones seguras** (1..2000 tiene solo 1 000 valores de 4 dígitos que
  empiezan igual). Una permutación con clave evita colisiones y respeta todas las relaciones.
- **La base entregada no puede llevar lo que se usó para enmascarar.** En la primera corrida quedaban en la salida
  la tabla de mapeo al paciente (con los ids originales), las funciones auxiliares y la sal como parámetro de la base
  (con la sal, los seudónimos de ids chicos se revierten probando todos). Se agregó la limpieza al final de la
  validación y se aplicó a las cuatro bases ya generadas (las tablas no cambian).
- **El bloqueo funciona y explica por qué:** ninguna salida se entrega, y el manifiesto dice qué chequeo falló. Hoy
  siempre falla la privacidad: es la señal para f05.

## Limitaciones

- Revisión simulada (aprueba todo); umbrales del bloqueo elegidos por nosotros antes de correr (riesgo ≤ 0,5 en cada
  ataque, ≥ 80 % de consultas, 0 FK rotas, no más violaciones que el origen).
- La medición contra la verdad (detección, relaciones, fugas) no la usa el flujo; las fugas se miden fila a fila con
  una copia numerada que el paso 7 borra antes de terminar.
- El texto libre se busca solo en columnas de texto largo; MIMIC demo y Synthea no tienen notas clínicas.
- Una corrida por base (el LLM corre con temperatura 0).

## Evidencia

- `resultados/<base>/`: `manifiesto.json` (pasos, parámetros, tiempos, versiones, veredicto), `esquema.json`,
  `relaciones_propuestas.csv`, `detecciones.csv`, `texto_libre.csv`, `revision.json`, `catalogo_aprobado.csv`,
  `subconjunto/`, `reglas.csv`, `anonimizar.json`, `validar.json`. Sin valores de filas.
- Las bases quedan en los contenedores: `f01_<base>_sub` (pagila-db) y `f01_<base>_anon` (salud-anon).
