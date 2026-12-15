# f02b · f02 + corrección por reglas declaradas — la síntesis cumple las reglas, pero no alcanza la utilidad

**Quién / cuándo:** Jero (ejecutado por Claude Code a pedido de Jero), 2026-12-15.
**Fuente de cada dato:** P = prueba propia.

[← Prototipo](../../README.md) · [f02](../f02-sintesis/ficha.md) · [f05](../f05-arx/ficha.md) ·
[Resultados de todas las corridas](../../resultados.md)

## En pocas palabras

- **Las reglas de negocio quedan en 0 en las 4 bases** (en f02: 210 a 23 771). Basta con que el usuario declare sus
  reglas y cómo se corrige cada una; la corrección tarda 1 a 2 segundos.
- **clinica_es se entrega; las otras 3 se rechazan por utilidad** (11 de 15, 6 de 17 y 9 de 14, con 0,8 como
  mínimo). La corrección no recupera utilidad: en la clínica y en Synthea pierde una consulta más que f02.
- **La privacidad casi no cambia** (inference 0–0,05, singling out 0–0,16): corregir mueve datos sintéticos, no
  acerca nada a los reales.
- **MOSTLY AI tapa las categorías poco frecuentes con `_RARE_`** (hallazgo nuevo): departamento, nacionalidad,
  medicamento, raza, códigos de condición… En Synthea son 1 921 valores. Se sortean entre los demás valores de la
  columna, pero lo que era raro (lo que más identifica) no vuelve a aparecer.
- **Conclusión para el sistema:** con muestras de 47 a 162 pacientes, la síntesis es más útil como generador de
  datos «con forma real» que como copia fiel; donde el destino necesita reproducir consultas de negocio, gana f05
  (anonimizar + ARX).

## Qué cambia respecto de f02

| # | Paso | f02b |
|---|---|---|
| 1–6 | esquema → sintetizar | **reutilizados de f02** (misma base sintética, copiada) |
| 6c | **corregir** | **hace cumplir las reglas de negocio declaradas** |
| 7 | validar | igual |

### Restricciones declaradas y su corrección

Se supone que el usuario declara sus reglas de negocio (como declara la ley o la entidad principal), cada una con su
corrección. Son las mismas reglas que mide la validación, a propósito: no se busca pasar el chequeo, sino medir cuánto
cuesta en utilidad y en privacidad hacerlas cumplir.

| Tipo | Corrección | Ejemplos |
|---|---|---|
| Fechas invertidas en la fila | se intercambian | receta, internación, emergencia, UCI, encuentro, condición |
| Fecha hija fuera del padre | se lleva dentro (conservando la duración, si la hay) | receta desde su consulta, UCI dentro de la internación, observación dentro de su encuentro |
| Dato derivado | se recalcula desde el dato del que depende | código postal con el prefijo de la región, localidad generalizada, marca de muerte, día de muerte, estadía en UCI |
| Nacimiento posterior a la primera atención | se adelanta a esa fecha | clínica, Synthea |
| Edad < 18 en una base de adultos | se sube la edad ancla lo justo | MIMIC |
| Dato imposible en una tabla hoja | se borra la fila | diagnóstico del otro sexo, embarazo fuera de 15–45 años |
| Categoría `_RARE_` | se sortea entre los demás valores de la columna | todas las columnas de texto |

## Resultados

| Medición | clinica_uy | clinica_es | MIMIC | Synthea |
|---|---|---|---|---|
| Valores `_RARE_` sorteados | 167 | 97 | 105 | 1 921 |
| Filas corregidas por reglas / borradas | 454 / 4 | 601 / 24 | 212 / 0 | 20 888 / 0 |
| Reglas violadas: f02 → **f02b** (real) | 417 → **0** (22) | 559 → **0** (18) | 210 → **0** (0) | 23 771 → **0** (36) |
| Consultas que se conservan: f02 → **f02b** | 12 → **11** de 15 | 13 → **12** de 15 | 6 → **6** de 17 | 10 → **9** de 14 |
| Calidad (SDMetrics) | 0,61 | 0,64 | 0,71 | 0,76 |
| Riesgo: singling out / linkability / inference | 0,04 / 0 / 0 | 0,02 / 0 / 0,05 | 0,16 / 0 / 0 | 0 / 0,04 / 0 |
| Integridad | 0 | 0 | 0 | 0 |
| **Veredicto** | rechazada (utilidad) | **entregada** | rechazada (utilidad) | rechazada (utilidad) |
| Tiempo de la corrección | 1 s | 1 s | 2 s | 2 s |

Consultas que se pierden después de corregir:

| Base | Consultas |
|---|---|
| clinica_uy | pacientes por departamento; diagnósticos del departamento con más pacientes; pacientes por diagnóstico; **duración media de la receta** |
| clinica_es | pacientes por provincia; **diagnósticos de la provincia con más pacientes**; duración media de la receta |
| MIMIC | diagnósticos (2); **estadía media en UCI** (la columna `los`, recalculada) y estadía calculada con las fechas; duración de la internación; mortalidad (2); tipo de admisión; reinternación; laboratorios más pedidos; primera unidad de UCI |
| Synthea | duración del encuentro; % de fallecidos; observaciones por encuentro; encuentros por año; **edad mediana** |

En negrita, las que se pierden por la corrección (en MIMIC, a cambio, vuelve «pacientes por grupo de edad»).

## Hallazgos

- **Hacer cumplir reglas declaradas es barato y efectivo:** 1–2 segundos, 0 violaciones, sin tocar la privacidad.
  El sistema puede ofrecerlo como paso propio después de cualquier sintetizador. Lo caro es que el usuario declare las
  reglas: el sistema no las descubre solo.
- **Corregir no es gratis en utilidad.** Correr las recetas a la fecha de su consulta y recalcular la estadía en UCI cambian
  duraciones. Adelantar el
  nacimiento de 67 pacientes de Synthea cambia la edad mediana. Las consultas que dependen de la distribución
  conjunta que el sintetizador no aprendió (diagnósticos por región, estadías, mortalidad) no se arreglan corrigiendo
  filas.
- **`_RARE_` es una protección de MOSTLY AI, no un error:** reemplaza las categorías con pocos casos para que no
  identifiquen. Al sortearlas, el dato vuelve a ser válido, pero las categorías raras desaparecen; eso explica parte
  de la pérdida en «pacientes por departamento / provincia».
- **El tamaño manda:** en MIMIC (47 pacientes, 5 tablas, 50 000 filas) MOSTLY AI conserva 6 de 17 consultas con o sin
  corrección; en la clínica (162 pacientes) conserva 11–13 de 15.

## Limitaciones

- Las correcciones están escritas para las reglas de estas bases (como las declararía el usuario); no son un motor
  de reglas general.
- Una sola síntesis por base (la de f02), una sola corrida de la validación.
- Al sortear `_RARE_` se usan los demás valores sintéticos de la columna, no los reales.

## Evidencia

- `resultados/<base>/`: lo de f02 (copiado), `corregir.json` (correcciones por regla, filas antes y después, tablas
  reescritas), `validar.json` y `manifiesto.json`.
- Código: `prototipo/pasos/corregir.py`.
