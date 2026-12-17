# R1u / R1e · Reglas de negocio descubiertas sin escribirlas a mano — 6 de 7 en las dos clínicas

**Quién / cuándo:** Jero (ejecutado por Claude Code a pedido de Jero), 2026-12-16.
**Fuente de cada dato:** P = prueba propia; D = documentación o código de la herramienta.

[← Pruebas en español](../README.md) · [f02b (reglas escritas a mano)](../../../prototipo/flujos/f02b-sintesis-corregida/ficha.md) ·
[Motor de reglas](../../../prototipo/pasos/reglas_negocio.py)

## En pocas palabras

- **Sobre la base completa, el sistema encuentra 6 de las 7 reglas declaradas a mano**, en UY y en ES, sin conocer la
  base: las tres de fechas, las dos geográficas y la de diagnóstico según el sexo. Falta «embarazo entre 15 y 45
  años»: ningún origen propone un rango de edad condicionado por el diagnóstico (P).
- **Perfilado y LLM se complementan.** El perfilado encuentra lo que está en los datos (dependencias geográficas,
  fechas, incluso con datos sucios); solo el LLM propone reglas con valores concretos, como el diagnóstico según el
  sexo (P).
- **La verificación es necesaria:** descarta 3 a 5 de las 9 reglas del LLM (por ejemplo «brasileños → correo de
  gmail», 0 %). Todas las verificadas son reales o plausibles; la que más merece revisión humana es «la receta empieza
  el día de su consulta», cierta en los datos generados pero no en la realidad (P).
- **El perfilado va sobre la base de origen, no sobre el subconjunto:** con 162 pacientes, «código postal →
  departamento» se pierde (156 códigos distintos en 162 filas: no hay evidencia) (P).
- **Las herramientas de Metanome no sirven tal como vienen:** Hydra no compara dos columnas de una misma fila con < o
  ≤ (solo con = y ≠) y hubo que cambiar una línea; DCFinder, con el mismo cambio, devuelve una restricción vacía y se
  descartó. Para el orden aproximado alcanzó un perfilador propio de pares (P, D).
- **Rápido:** perfilado 9 s, LLM 1 min, verificación < 1 s por base (P).

## Qué se probó

El motor de reglas del prototipo (`prototipo/pasos/reglas_negocio.py`), pasos 1 y 2 de la propuesta de
[DECISIONES 107](../../salud/DECISIONES.md):

1. **Proponer**
   - **HyFD** (Metanome): dependencias funcionales de una columna, sobre las columnas de texto o con ≤ 50 valores de
     cada tabla. Se descartan las de determinante casi único (≥ 90 % de valores distintos): determinan todo.
   - **Hydra** (Metanome, con el cambio propio): restricciones de negación exactas de una comparación, sobre cada
     tabla y cada par hija–padre de las relaciones aprobadas en f01, con las fechas en días.
   - **Perfilador de pares** (propio, 20 líneas): para cada par de fechas o números de esas mismas vistas, el orden que
     se cumple en al menos el umbral de las filas (aproximado).
   - **LLM local** (Gemma 4 12B, temperatura 0): el esquema con 5 valores por columna y las relaciones; devuelve
     reglas en el formato común (orden, dependencia, condición, rango de años).
   - Fuera de las candidatas: claves, columnas de relaciones y texto libre (del catálogo de f01).
2. **Verificar:** cada regla se mide sobre los datos; queda si la cumple al menos el **95 %** de las filas evaluables
   (umbral elegido al correr) y hay al menos 20.

Se compara con las 7 reglas de `conjuntos_es.reglas` (las que mide la validación y corrige f02b); el motor no las ve.
Dos alcances: la base completa (2 000 pacientes) y el subconjunto de f01 (162).

## Resultados

### Reglas declaradas encontradas (base completa; entre paréntesis, quién la propone)

| Regla declarada | UY | ES | Tipo |
|---|---|---|---|
| receta: fin ≥ inicio | sí (Hydra, pares, LLM) | sí (Hydra, pares, LLM) | orden en una tabla |
| consulta después del nacimiento | sí, 97,2 % (pares) | sí, 98,2 % (pares) | orden entre tablas, con datos sucios |
| receta desde su consulta | sí (Hydra, pares, LLM) | sí (Hydra, pares, LLM) | orden entre tablas |
| diagnóstico según el sexo | parcial (LLM: hombre sin Z34) | parcial (LLM: mujer sin C61) | condición con valores |
| embarazo entre 15 y 45 años | **no** | **no** | rango condicionado |
| localidad → departamento / provincia | sí (HyFD) | sí (HyFD) | dependencia |
| código postal → departamento / provincia | sí (HyFD) | sí (HyFD) | dependencia |

«Parcial»: el LLM propone el tipo de regla correcto pero con 1 código de los 5 declarados (O80, Z34.9, M81.0, C50.9 en
mujeres; C61 en hombres).

### Cantidades

| | UY completa | ES completa | UY subconjunto | ES subconjunto |
|---|---|---|---|---|
| Reglas declaradas encontradas | **6 de 7** | **6 de 7** | 5 de 7 | 5 de 7 |
| Propuestas (sin repetir) | 22 | 24 | 19 | 22 |
| Verificadas (≥ 95 %) | 17 | 21 | 16 | 18 |
| Verificadas fuera de la lista declarada | 11 | 15 | 11 | 13 |
| Del LLM: propuestas / verificadas | 9 / 4 | 9 / 6 | 7 / 4 | 10 / 6 |
| Tiempo: HyFD + Hydra / LLM | 8 s / 67 s | 9 s / 64 s | 7 s / 54 s | 8 s / 75 s |

Las verificadas fuera de la lista son reglas reales que no habíamos declarado: código de prueba ↔ nombre → unidad,
medicamento → dosis y frecuencia, nombre → sexo, provincia → comunidad autónoma, nacionalidad → tipo de documento
(DNI o NIE), resultado de laboratorio no anterior a su consulta. Ninguna casualidad pasó la verificación después del
filtro de determinantes casi únicos (antes pasaban «dirección → nacionalidad» y «número de afiliado → apellido»).

## Hallazgos

- **Cada tipo de regla tiene su origen:** dependencias → HyFD; órdenes exactos → Hydra; órdenes con datos sucios →
  perfilador de pares (Hydra exige el 100 %); condiciones con valores → solo el LLM. Ninguno solo alcanza.
- **Hydra encuentra la regla más fuerte:** en los datos la receta empieza siempre el día de la consulta, y Hydra
  devuelve la igualdad, no «inicio ≥ consulta». Se tradujo a dos órdenes.
- **El LLM reconoce el tipo de regla pero no su contenido completo:** propone «diagnóstico según el sexo» con un solo
  código, y nunca el rango de edad del embarazo. Las propuestas sin respaldo en los datos las filtra la verificación.
- **Hydra solo compara columnas con promedios parecidos:** con las fechas como días desde 2000, los nacimientos daban
  negativos y no se comparaban con las consultas. Se cuentan desde 1800 (P, D: `PredicateBuilder.isComparable`).
- **Para la tesis:** el patrón «proponer → verificar → aprobar» funciona igual que con las relaciones. El usuario
  revisa ~20 reglas verificadas en lugar de escribirlas.

## Limitaciones

- Una sola clínica generada por nosotros: las reglas reales que trae son las que el generador puso. Falta MIMIC y
  Synthea.
- Solo reglas de una comparación (el corrector de f02c no sabe más); dependencias de un determinante.
- Una sola corrida del LLM por alcance (temperatura 0; el prompt cambia con los valores de muestra).
- El cambio en Hydra (una línea, `cambio_orden_en_fila.patch` en `herramientas-externas/metanome`) es nuestro: no
  está publicado.

## Cómo reproducir

```
# una vez: compilar Metanome (núcleo y línea de comandos 1.2) y HyFD / Hydra con Maven en Docker,
# aplicar cambio_orden_en_fila.patch a Hydra y copiar los jar a ../herramientas-externas/metanome
.venv/bin/python pruebas/espanol/R1-perfilado-reglas/r1_reglas.py --pais uy [--umbral 0.95] [--sin-llm]
```

## Evidencia

- `resultados/r1_<pais>.json`: resumen por alcance (tiempos, cantidades, reglas declaradas encontradas).
- `resultados/reglas_<pais>_<alcance>.json`: todas las propuestas con origen, cumplimiento y si quedaron verificadas.
- `resultados/llm_<pais>_<alcance>.json`: respuesta cruda del LLM.

> **Actualización (2026-12-16):** la regla que falta (embarazo 15–45) y la de sexo–diagnóstico completa las encuentra
> el buscador de reglas condicionales de [f02d](../../../prototipo/flujos/f02d-reglas-condicionales/ficha.md): con él
> se descubren las 7.
