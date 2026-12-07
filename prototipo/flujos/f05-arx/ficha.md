# f05 · f01 + generalización con ARX — los cuasi-identificadores también se tocan

**Quién / cuándo:** Jero (ejecutado por Claude Code a pedido de Jero), 2026-12-07.
**Fuente de cada dato:** P = prueba propia.

[← Prototipo](../../README.md) · [f01](../f01-recomendado/ficha.md) · [Resultados de todas las corridas](../../resultados.md)

## En pocas palabras

- **Las 4 salidas se entregan.** Agregar un paso de ARX (k = 5, supresión ≤ 10 %) entre anonimizar y validar baja
  el riesgo de inferencia de 0,88–0,99 (f01) a 0,04–0,39, y singling out y linkability a 0–0,26. Integridad y reglas
  de negocio siguen perfectas.
- **El precio es la demografía.** De los 36 cuasi-identificadores que elige el flujo, ARX generaliza 24 y los 24 van
  directo a `*`: la fecha de nacimiento y la edad en las 4 bases, y además departamento, sexo, prestador,
  raza o ubicación según la base. Se pierden 1 a 3 consultas de negocio (las de edad, sexo, departamento o
  prestador) y la calidad baja de 0,72–0,99 a 0,54–0,84. Clinica_es queda justo en el umbral (12 de 15 = 0,8).
- **Es lo mismo que mostró B3m / B3s con ARX como medidor:** en muestras de 47 a 162 pacientes, k = 5 solo se
  alcanza borrando la edad. La diferencia es que acá el flujo lo hace solo, sin elegir columnas a mano.
- **«Entregada» no quiere decir «sin fugas».** En MIMIC y Synthea siguen sin cambiar los 13 y 9 identificadores
  que el LLM no marcó (ids de evento, de orden y de registro). El bloqueo no los ve porque solo mide el registro por
  paciente; los ve la medición contra la verdad. La revisión humana sigue siendo el punto crítico (hallazgo de f01).
- **Tiempo:** el paso de ARX tarda 2 a 7 s; el resto es igual que f01.

## Qué cambia respecto de f01

| # | Paso | f05 |
|---|---|---|
| 1–5 | esquema → subconjunto | **reutilizados de f01** (mismo catálogo, relaciones y subconjunto: la única diferencia es el paso nuevo) |
| 6 | anonimizar | igual que f01, sobre una copia nueva del subconjunto |
| 6b | **generalizar** | **ARX 3.9.2: k-anonimato del registro por paciente, recodificación global sobre la base** |
| 7 | validar | igual que f01; además, una regla que no se puede evaluar porque el dato quedó en `*` no cuenta como violada |

### Cómo elige y aplica la generalización (paso 6b)

- **Cuasi-identificadores, sin mirar la verdad ni los nombres:**
  - lo DEMOGRÁFICO que el paso 6 dejó como estaba;
  - las ubicaciones que quedaron (gruesas) o que siguen informando algo (código postal recortado, coordenada
    redondeada);
  - las fechas de la tabla del paciente con ≥ 90 % de valores (nacimiento, no muerte).
  
  Solo se toman tablas con camino al paciente. Si una tabla tiene varias filas por paciente, el registro usa la
  primera.
- **Jerarquías genéricas por tipo:**
  - número: valor → intervalo → el doble → el cuádruple → `*`;
  - fecha: año → 5 → 10 → 20 años → `*`;
  - texto: valor → primera palabra → `*`.
- **Qué se escribe en la base:** en números y fechas, el menor valor real del grupo (no el inicio del intervalo, que
  inventaba edades menores de 18). El nivel `*` se escribe como `*` en texto y como NULL en el resto; en columnas NOT
  NULL, como una constante.
- **Pacientes suprimidos:** no se borran, porque se rompería la integridad. Quedan con todos sus
  cuasi-identificadores en `*`.
- **Búsqueda:** la óptima de ARX. En Synthea (11 cuasi-identificadores) el espacio de soluciones es demasiado
  grande y se usa la heurística `BEST_EFFORT_BOTTOM_UP`, con 60 s.

| Base | Cuasi-identificadores que eligió el flujo | Generalizados (todos a `*`) | Pacientes suprimidos |
|---|---|---|---|
| clinica_uy | sexo, fecha de nacimiento, departamento, código postal, nacionalidad, estado civil, parentesco del contacto | fecha de nacimiento, departamento, código postal, parentesco | 10 de 162 |
| clinica_es | ídem + provincia, comunidad, prestador | fecha de nacimiento, sexo, prestador, estado civil, nacionalidad, parentesco | 12 de 162 |
| MIMIC | sexo, edad, año ancla, grupo de años, idioma, estado civil, raza, lugar de ingreso y de alta | edad, año ancla, estado civil, raza, lugar de ingreso y de alta | 4 de 47 |
| Synthea | sexo, nacimiento, estado, condado, FIPS, zip, lat, lon, estado civil, lugar de servicio, tipo de plan | nacimiento, condado, FIPS, zip, lat, lon, estado civil, lugar de servicio | 0 de 85 |

En Synthea, raza y etnia no están entre los cuasi-identificadores porque el LLM no las marcó como demográficas;
igual el riesgo medido (que sí las incluye) queda bajo.

## Resultados

| Medición | clinica_uy | clinica_es | MIMIC | Synthea |
|---|---|---|---|---|
| Riesgo singling out / linkability / inference — f01 | 0,13 / 0,26 / 0,99 | 0,08 / 0,23 / 0,98 | 0,89 / 0,28 / 0,88 | 0,28 / 0,31 / 0,97 |
| Riesgo singling out / linkability / inference — **f05** | **0 / 0 / 0,39** | **0 / 0 / 0,04** | **0,26 / 0 / 0,06** | **0,03 / 0 / 0,09** |
| Consultas que se conservan — f01 | 15 de 15 | 15 de 15 | 17 de 17 | 14 de 14 |
| Consultas que se conservan — **f05** | **13 de 15** | **12 de 15** | **15 de 17** | **13 de 14** |
| Consultas que se pierden | edad mediana; pacientes por departamento | edad mediana; por sexo; por prestador | mortalidad y pacientes por grupo de edad | edad mediana |
| Calidad (SDMetrics) — f01 → f05 | 0,74 → 0,65 | 0,72 → 0,54 | 0,99 → 0,74 | 0,94 → 0,84 |
| Integridad / reglas violadas (real) | 0 / 0 (22) | 0 / 0 (18) | 0 / 0 (0) | 0 / 36 (36) |
| Identificadores con > 5 % de filas sin cambiar | 0 de 21 | 0 de 21 | 13 de 89 | 9 de 64 |
| **Veredicto** f01 → f05 | rechazada → **entregada** | rechazada → **entregada** | rechazada → **entregada** | rechazada → **entregada** |
| Tiempo del paso de ARX | 2 s | 2 s | 2 s | 7 s |

En la clínica, las 22 y 18 violaciones del original («consulta antes del nacimiento») desaparecen porque la fecha de
nacimiento quedó en `*`: la regla ya no se puede evaluar.

## Hallazgos

- **Con muestras chicas, k-anonimato es todo o nada.** ARX nunca eligió un nivel intermedio: lo que generaliza, lo
  lleva a `*`. Con 47 a 162 pacientes no hay clases de 5 con edades de 20 años de ancho y el resto de los datos
  reales. Es el mismo resultado que B3m / B3s, y sigue siendo el argumento para la síntesis (f02) cuando el destino
  necesita edad y sexo.
- **Ahora el bloqueo decide por utilidad, no por privacidad.** En f01 la utilidad sobraba y fallaba la privacidad;
  en f05 la privacidad sobra y la utilidad queda en 0,8–0,93. Clinica_es entra justo. Con un umbral de 0,85 quedaría
  rechazada clinica_es, y con 0,9, tres de las cuatro: el umbral es una decisión del usuario, no técnica.
- **El bloqueo no reemplaza a la revisión:** MIMIC y Synthea se entregan con identificadores de registro sin cambiar.
  El chequeo de privacidad mide el registro por paciente (lo que pide la ley sobre reidentificación) y no ve una
  columna de ids que nadie marcó. Hace falta un chequeo propio del sistema antes de entregar, por ejemplo: columnas
  únicas o con forma de id que quedaron iguales a las del origen.
- **Detalles de ARX que hubo que resolver** (y que un sistema tiene que saber):
  - ARX marca las filas suprimidas con `*`. Si la jerarquía también usa `*` como nivel más alto, cuenta como
    suprimidos a todos los que llegaron a `*`: 42 de 47 en MIMIC en lugar de 4.
  - La búsqueda óptima no acepta espacios de soluciones grandes: con 11 cuasi-identificadores hay que usar la
    heurística.
  - Escribir el inicio del intervalo inventa valores fuera del dominio (edades menores de 18 en una base de adultos).
  - Los valores vacíos tienen que poder subir a `*`, o forman clases aparte que obligan a suprimir.

## Limitaciones

- Una sola configuración (k = 5, supresión ≤ 10 %, la de B3m / B3s), fijada antes de correr. No se probó l-diversidad
  (en B3 no cambiaba nada con k = 5).
- Un solo registro por paciente: en tablas con varias filas por paciente (internaciones de MIMIC), la generalización
  se decide con la primera fila y se aplica a todas por recodificación global; la supresión se aplica a todas.
- El riesgo lo mide Anonymeter con los cuasi-identificadores de E3, que no son exactamente los que eligió el flujo.
- Una corrida por base.

## Evidencia

- `resultados/<base>/`: los archivos de f01 (pasos 1 a 5, copiados), `reglas.csv`, `anonimizar.json`,
  `generalizar.json` (cuasi-identificadores, niveles, suprimidos, riesgo de ARX antes y después, algoritmo),
  `validar.json` y `manifiesto.json` (los pasos reutilizados figuran como `reutilizado`, `de: f01-recomendado`).
- El registro por paciente y las jerarquías quedan en `salidas_grandes/`, fuera del repo.
- Código: `prototipo/pasos/generalizar.py` y `prototipo/pasos/ArxGeneralizar.java`.
