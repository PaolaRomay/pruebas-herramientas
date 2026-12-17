# f02d · f02c + buscador de reglas condicionales — las 7 reglas descubiertas, 0 violaciones, sin costo de utilidad

**Quién / cuándo:** Jero (ejecutado por Claude Code a pedido de Jero), 2026-12-16.
**Fuente de cada dato:** P = prueba propia.

[← Prototipo](../../README.md) · [f02c](../f02c-reglas-descubiertas/ficha.md) ·
[R1 (perfilado de reglas)](../../../pruebas/espanol/R1-perfilado-reglas/ficha.md)

## En pocas palabras

- **Un buscador propio de reglas condicionales** encuentra las dos reglas que faltaban en f02c: «diagnóstico según
  el sexo» (C61 solo en hombres; C50.9, M81.0, O80 y, en ES, Z34.9 solo en mujeres) y «embarazo entre 14 y 45
  años». Con eso se descubren **las 7 reglas declaradas**, más otras que nadie declaró (tamoxifeno y ácido fólico
  solo en mujeres). Tarda menos de 1 s.
- **Las reglas de negocio quedan en 0 en todas las corridas** (f02c: 3 a 23 violaciones).
- **No cuestan utilidad:** sobre la misma salida sintética (f02cx vs f02dx) la utilidad es idéntica y las dos
  clínicas se entregan; en 3 corridas con semilla, f02c y f02d dan la misma utilidad media (12,7 de 15 en UY y 11,7
  en ES) y 5 de 6 entregadas cada uno.
- **La variación entre corridas de MOSTLY AI pesa más que las reglas:** la misma configuración da de 10 a 14
  consultas de 15. La primera corrida de f02d (10 y 11 de 15, rechazadas) fue una corrida mala, no un efecto de las
  reglas.
- **MOSTLY AI es reproducible con semilla** (`random_state` en el entrenamiento y en la generación): dos corridas con
  la misma semilla dan tablas idénticas. Corrige lo que decíamos desde D2 («no tiene semilla»).

## Qué cambia respecto de f02c

Solo el paso `reglas`, con `condicionales: true`. El buscador (`reglas_negocio.condicionales`) une cada tabla con sus
ancestros por las relaciones aprobadas y busca, para cada valor `a` de una columna categórica con ≥ 20 filas:

| Tipo | Se propone si… | Ejemplo |
|---|---|---|
| condición | otra columna de pocos valores toma un mismo valor en ≥ 95 % de esas filas, y ese valor es al menos 20 puntos menos frecuente en toda la vista | si `codigo_cie10` ∈ {C61} entonces `sexo` = M |
| rango de años | entre dos fechas que casi siempre están en orden, los años del 95 % central caben en un intervalo de a lo sumo la mitad del de toda la vista | si `codigo_cie10` ∈ {O80}: entre 14 y 43 años del nacimiento a la consulta |

Filtros: se descartan las condiciones que valen para todos los valores (son dependencias, las encuentra HyFD), los
valores que son prefijo de otro («Hemoglobina» / «Hemoglobina glicosilada») y se aceptan columnas de relación que son
códigos (`codigo_cie10` → `cie10`), que el resto del perfilado excluye.

Además, para medir: parámetros `semilla` (MOSTLY AI, entrenamiento y generación) y `reusar_sintesis` (corregir y
validar la salida sintética de otro flujo sin volver a entrenar), `prototipo/repetir.py` (repeticiones con semilla) y
los flujos de experimento `f02cx-misma-sintesis` y `f02dx-misma-sintesis`.

## Resultados

Reglas (base de origen completa, umbral 0,95):

| | clinica_uy | clinica_es |
|---|---|---|
| Propuestas / aprobadas (en alcance) | 24 / 19 (19) | 29 / 23 (19) |
| Aprobadas por tipo | 5 orden, 5 dependencia, 8 condición, 1 rango | 5 orden, 8 dependencia, 8 condición, 2 rango |
| Violaciones antes → después del corrector | 665 → 0 | 692 → 0 |
| Filas borradas por el corrector | 4 diagnósticos | 7 diagnósticos, 6 recetas |

Misma salida sintética (la de f02c), distinta base de reglas:

| | f02cx (reglas de f02c) | f02dx (reglas de f02d) |
|---|---|---|
| clinica_uy | entregada · 13/15 · 0,650 · 9 violaciones | **entregada · 13/15 · 0,649 · 0** |
| clinica_es | rechazada (reglas) · 14/15 · 0,641 · 23 | **entregada · 14/15 · 0,640 · 0** |

Tres corridas con semilla (1, 2, 3; la semilla de esta tanda solo fijaba el entrenamiento, así que son tres sorteos
independientes de la misma configuración):

| | utilidad (media, mín–máx) | entregadas | reglas violadas | riesgo máximo |
|---|---|---|---|---|
| f02c · clinica_uy | 12,7 (12–13) | 3 de 3 | 3–9 | 0,072 |
| f02d · clinica_uy | 12,7 (12–13) | 3 de 3 | **0** | 0,072 |
| f02c · clinica_es | 11,7 (11–12) | 2 de 3 | 11–18 | 0,072 |
| f02d · clinica_es | 11,7 (11–12) | 2 de 3 | **0** | 0,063 |

Las rechazadas son por utilidad (11 de 15 < 0,8). f02c en ES pasa el chequeo de reglas cuando sus violaciones no
superan las del origen (18): pasa por margen, no porque cumpla.

## Hallazgos

1. **El descubrimiento automático alcanza las 7 reglas declaradas** con perfilado (HyFD, Hydra, pares, condicionales)
   + LLM + verificación. El LLM ya no es necesario para ninguna de las 7; aporta reglas de sentido común.
2. **Hacer cumplir reglas condicionales cuesta casi nada:** se borran 4 a 13 filas hoja.
3. **Una sola corrida de síntesis no sirve para comparar configuraciones** con 162 pacientes: la diferencia entre
   corridas (± 2 consultas) es mayor que la de cambiar las reglas. Hay que comparar sobre la misma salida o con
   repeticiones.
4. **Reproducibilidad:** con `random_state` en entrenamiento y generación, MOSTLY AI (SDK 6.1.4, local, misma máquina)
   da exactamente la misma salida.

## Limitaciones

- Aprobación simulada (todas las verificadas).
- El chequeo de reglas de la validación usa las 7 reglas escritas por nosotros; en el sistema real usaría las reglas
  aprobadas, y solo atraparía lo que se descubrió.
- El buscador necesita ≥ 20 filas por valor: en UY no encuentra Z34.9 (en el sexo ni en la edad).
- El corrector solo borra filas hoja; una condición sobre una tabla con hijas queda sin corregir.
- Solo las dos clínicas. Reproducibilidad comprobada en una base y una semilla.

## Evidencia

- `resultados/<base>/reglas_negocio.json`, `reglas.json`, `corregir_reglas.json`, `validar.json`.
- `resultados/<base>/repeticiones/semilla_<n>/` y `repeticiones/resumen.json` (también en f02c).
- `../f02cx-misma-sintesis/` y `../f02dx-misma-sintesis/`.
- Código: `prototipo/pasos/reglas_negocio.py` (`condicionales`), `prototipo/repetir.py`.
