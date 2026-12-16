# Comparativa de herramientas

[← Volver a la puerta de entrada](README.md)

Una sección por función del [plan de pruebas](plan-de-pruebas.md). Cada tabla sale de los resultados que ya
están en el repositorio, medidos con las mismas métricas sobre los mismos datos. Los números de esta página son
**al 2026-10-11** (A, al 2026-12-08; B y E, al 2026-12-15; C, al 2026-11-02). Las tablas completas y
actualizadas se regeneran con un script y están enlazadas en cada sección.

| Función | Pruebas con resultados | Tabla completa |
|---|---|---|
| A — Detectar | A1, A3 (A7 en curso) | [`resultados_comparados/deteccion_resumen.md`](../resultados_comparados/deteccion_resumen.md) |
| B — Anonimizar | B1, B2, B3 | [ficha de B1](../pruebas/B1-anon/ficha.md) · [ficha de B2](../pruebas/B2-presidio-cifrado/ficha.md) · [ficha de B3](../pruebas/B3-arx/resultados/b3_resumen.md) |
| C — Extraer subconjuntos | C1 (Condenser y script propio) | [ficha del script propio](../pruebas/C1-script-propio/ficha.md#resultados-frente-a-condenser-corrida-2) |
| D — Sintetizar | D2, D5 | [`resultados_comparados/sintesis_resumen.md`](../resultados_comparados/sintesis_resumen.md) |
| E — Validar privacidad | E1 (SDV), E3 (evaluador común), E5 (vía E3) | [ficha de E1](../pruebas/E1-sdv/ficha.md) y sección Privacidad de la tabla de D |
| F — Utilidad para testing | — | — |
| G — Orquestar con un LLM | — | — |

---

## A — Detectar datos sensibles

**Pregunta:** ¿qué columnas de Pagila marca como sensibles cada herramienta, comparado con la lista hecha a
mano?

Por ahora solo A1 tiene resultados. Cuando A7 (Tonic Textual) y las pruebas con LLM (A2, A6) tengan los suyos,
entran solas en la tabla completa: [`scripts/comparar_deteccion.py`](../scripts/comparar_deteccion.py) lee todos
los `pruebas/A*/resultados/*_columnas.csv`.

Mejor configuración de cada modo de A1 (Presidio), sobre 29 columnas evaluables (lista de referencia congelada
el 2026-12-08):

| Prueba | Configuración | TP | FP | FN | Precisión | Recall | F1 |
|---|---|---|---|---|---|---|---|
| A1 | presidio-structured (las tres estrategias, cualquier umbral) | 15 | 8 | 2 | 0,65 | 0,88 | **0,75** |
| A1 | Presidio valor por valor, umbral 0 | 12 | 7 | 5 | 0,63 | 0,71 | 0,67 |
| A1 | Presidio con el nombre de la columna como contexto, umbral 0 | 12 | 7 | 5 | 0,63 | 0,71 | 0,67 |

**Lo que se escapa:**

- `staff.password` (un hash) y `payment.amount` (un monto) no los detecta ninguna configuración.
- `customer.uuid`, `address.phone` y `address.postal_code` (solo dígitos, los toma por fecha) se escapan según
  la configuración.

**Falsos positivos estables:** `country.country`, `language.name`, `film.description`, las tres fechas de
negocio (`payment.payment_date`, `rental.rental_date`, `rental.return_date`, ahora «no sensibles» en la lista
congelada) y, con structured, `film.title`. Detalle y motivos en la [ficha de A1](../pruebas/A1-presidio/ficha.md).

---

## D — Sintetizar

**Pregunta:** ¿cuánto cuesta generar una versión sintética de Pagila, se puede restaurar con sus
restricciones, se parece a la real y protege a las personas?

| | **D2 · MOSTLY AI** | **D5 · Tonic Fabricate** |
|---|---|---|
| Cómo genera | Aprende de los datos (entrenado sin el control) | Solo del esquema: no ve datos |
| Dónde corre | Local, en la Mac (CPU) | Nube de Tonic (versión de prueba) |
| Entrenamiento / generación | 8,5 min / 12,1 min | no medido (nube) |
| Memoria máxima | 8,1 GB (en la generación) | no aplica |
| Filas cargadas vs. Pagila | 88 % | 5 % (se pidió el 20 %; los pagos no entraron) |
| **¿Carga con todas las restricciones?** | **No:** 3 sentencias rechazadas por duplicados; 33 de 36 FK | **No:** 4 sentencias rechazadas (todos los pagos, por fecha); 36 de 36 FK |
| Filas huérfanas | **0** | **0** (también en los pagos rechazados) |
| Filas duplicadas (PK / únicos) | 269 (`film_actor`, `film_category`, gerentes de `store`) | 0 |
| **Calidad** (SDMetrics) | **0,768** | 0,601 |
| Diagnóstico (validez y estructura) | 0,969 | 0,935 |
| **Riesgo de privacidad** (Anonymeter, máximo) | **0,005** | 0,182 * |
| Copias exactas de personas | 0 % | 0 % |

\* A D5 no se le pasaron datos, pero consultó en internet la base pública. Su riesgo bajo es medido (0 % de copias exactas), no por construcción. El 0,18 de singling out es compatible
con coincidencias en valores comunes (nombres o países frecuentes), no con una filtración.

![Distribuciones: Pagila real contra cada base sintética](../resultados_comparados/graficos/sintesis_distribuciones.png)

**Cómo leer el gráfico:**

- **Montos:** Pagila solo tiene montos terminados en ,99. MOSTLY los corre a otros tramos; Fabricate los
  respeta bastante mejor.
- **Duración:** MOSTLY acumula películas en los extremos porque su protección recorta los valores extremos al
  borde del rango. Fabricate inventa su propia distribución.
- **Rating:** las dos herramientas lo reproducen razonablemente.
- **Alquileres por mes:** MOSTLY sigue la forma real; los de Fabricate caen todos en 2005, fuera del rango del
  esquema.

**En una línea:** MOSTLY se parece más a los datos reales y no deja huérfanas, pero rompe la unicidad de las
tablas de relación y borra las tablas de catálogo (todo `_RARE_`). Fabricate respeta la estructura pero no el
esquema real: genera el Sakila clásico y pierde todos los pagos por la fecha.

---

## E — Validar privacidad

- **E3** es el evaluador común. Su validación con bases armadas a propósito está en su
  [ficha](../pruebas/E3-chequeos-propios/ficha.md):
  - detecta huérfanas que PostgreSQL acepta sin error;
  - da riesgo ≈ 1 cuando se «publican» los datos tal cual;
  - baja la calidad justo en la columna alterada.
- **E5** (Anonymeter sobre la salida de Fabricate): son los resultados de privacidad de la columna D5 de la
  tabla anterior. Que E5 quede cubierta así es una propuesta a confirmar.
- **E1** (SDV + Anonymeter), sobre la misma cadena de 4 tablas de la persona que usa E3 (`country`→`city`→
  `address`→`customer`, `e3_entrenamiento`):

| | Calidad (SDMetrics) | Riesgo (Anonymeter, máx.) |
|---|---|---|
| E1 · SDV (sintetizar) | 0,635 | 0,108 |
| B1 · PostgreSQL Anonymizer, nativas (anonimizar) | 0,910 | 0,215 |
| B1 · PostgreSQL Anonymizer, consistentes (anonimizar) | 0,910 | 0,160 |

  Sintetizar de verdad con SDV da menos riesgo que anonimizar, pero a una calidad bastante peor: una columna
  (`customer.create_date`) quedó constante en las 799 filas sintéticas, sin que el enmascarado lo señale.
  Detalle en la [ficha de E1](../pruebas/E1-sdv/ficha.md).

---

## B — Anonimizar

**Pregunta:** ¿se puede anonimizar la base en el lugar, sin romper las claves, conservando lo útil y sin dejar
reconocer a nadie?

B1, B2 y B3 sobre las 799 personas de `e3_entrenamiento`:

| Herramienta | Qué queda de cada persona | Restricciones violadas | Riesgo (Anonymeter, máx.) | Calidad (SDMetrics) |
|---|---|---|---|---|
| B1 · PostgreSQL Anonymizer (nativas) | `district` sin enmascarar (sin función nativa) | 0 | 0,215 | 0,910 |
| B1 · PostgreSQL Anonymizer (consistentes) | nada identificable directo | 0 | 0,160 | 0,910 |
| B3 · ARX, k = 2 | país, año de alta | 0 | 0,000 | — |
| B3 · ARX, k = 5 | 1 dígito del CP, año de alta | 0 | 0,010 | — |
| B3 · ARX, k = 5, solo ciudad/país/fecha | mes de alta | 0 | 0,019 | — |

**En una línea:** ninguna rompe las claves. ARX protege muy bien pero, con una base chica y dispersa, borra casi
toda la información útil, no genera valores falsos (deja `*`) y trabaja con una sola tabla. PostgreSQL Anonymizer
genera valores falsos con buen formato y mantiene la base utilizable (calidad 0,910), pero sus funciones nativas
no cubren todas las columnas marcadas sensibles: la variante «nativas» deja `district` sin tapar, y eso explica
casi todo su riesgo residual; una función propia de 14 líneas (reutilizar los valores reales de la columna como
diccionario) lo cierra sin costo de calidad. Detalle en las fichas de [B1](../pruebas/B1-anon/ficha.md) y
[B3](../pruebas/B3-arx/ficha.md).

---

## C — Extraer subconjuntos

**Pregunta:** ¿se puede sacar una porción chica de la base (un ancla y un filtro, y todo lo que dependa de ellos)
que siga siendo una base válida, sin claves rotas, y que se pueda repetir?

C1, sobre Pagila. Ancla `customer` y filtro determinista: 98 clientes. Resultados al 2026-11-02:

| Herramienta | Relaciones a mano | `payment` | Ciclo `store` ↔ `staff` | Violaciones (catálogo / E3) | Secuencias | Registro | Tiempo |
|---|---|---|---|---|---|---|---|
| Condenser (MIT, sin mantenimiento desde 2023) | 147 | 5 249 (descarta 1 sin aviso) | No lo resuelve | 0 / **2** | En 1 | No | 3–4 s |
| Script propio | 1 | 5 250 | Cerrado (9 rondas) | 0 / **0** | Ajustadas | Manifiesto | 1,6 s |

**En una línea:** Condenser solo sigue las FK declaradas y no cierra ciclos. El script propio lleva las FK de las
particiones a la tabla raíz, cierra el grafo por punto fijo y registra lo que agrega. Es genérico para PostgreSQL:
lo propio de cada base es la configuración, que en el sistema proponen las capas anteriores y confirma una persona.
Es candidato a componente de la capa de extracción. Detalle en las fichas de
[Condenser](../pruebas/C1-condenser/ficha.md) y del [script propio](../pruebas/C1-script-propio/ficha.md).

---

## F, G

Sin resultados todavía. Ver el estado de cada prueba en el [plan](plan-de-pruebas.md#todas-las-pruebas-y-su-estado).
