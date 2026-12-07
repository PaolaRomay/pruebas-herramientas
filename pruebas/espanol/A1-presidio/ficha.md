# A1u / A1e — Presidio con datos en español (Uruguay y España) — Detectar

**Quién / cuándo:** Jero (ejecutado por Claude Code a pedido de Jero), 2026-12-05.
**Fuente de cada dato:** P = prueba propia, D = documentación.

[← Pruebas en español](../README.md) · [A1m / A1s (inglés)](../../salud/A1-presidio/ficha.md) ·
[Bases](../_bases/clinica.md)

## En pocas palabras

- **El F1 por columna casi no cambia entre inglés y español** (0,70 a 0,76), pero por razones equivocadas: con el
  modelo en inglés, los ids numéricos salen como «fecha» o «teléfono» y la columna queda marcada «por casualidad».
- **Lo que cambia es la etiqueta:** con la configuración por país, 21 de 22 (UY) y 22 de 23 (ES) columnas con tipo
  esperado quedan bien etiquetadas; con el modelo en inglés, 15–17 y 13–15.
- **Documentos (P):**

| Columna | Inglés por defecto | Español por defecto | Español configurado |
|---|---|---|---|
| `cedula` (UY) | marcada como **licencia de EE. UU.** | **no la detecta** | **UY_CEDULA** |
| documento del familiar (UY) | licencia de EE. UU. | no la detecta | UY_CEDULA |
| `dni_nie` (ES) | licencia de EE. UU. | **ES_NIF** (trae reconocedor) | ES_NIF |
| `nss` (ES) | nº de cuenta de EE. UU. | teléfono | lugar (ruido) |
| `cip` (ES) | licencia médica | lugar (ruido) | lugar (ruido) |
| `credencial_civica`, `nro_registro_msp` (UY) | fecha | lugar (ruido) | lugar (ruido) |

- **Presidio necesita configuración por país:** para Uruguay hay que escribir el reconocedor de cédula (no existe) y
  agregar la región `UY` a los teléfonos (por defecto solo conoce EE. UU., Reino Unido, Alemania, Israel, India,
  Canadá, Brasil). Para España trae DNI y NIE, pero no NSS ni CIP.
- **Los reconocedores de un país molestan en el otro:** con el de cédula activo sobre la base española, el nº de
  colegiado (7 dígitos) sale como cédula. En el sistema, el parámetro «país» tiene que elegir qué reconocedores se
  cargan.
- **Agregar las regiones UY y ES a los teléfonos tiene un costo:** ids numéricos (`id_receta`, `id_resultado`,
  `consulta`) pasan a salir como teléfono (ver A6u / A6e). En Uruguay un fijo tiene 8 dígitos sin prefijo, igual que
  muchos ids. Hay que exigir contexto o formato (espacios, `09`, `+598`) o no correr el reconocedor sobre columnas
  enteras.
- **El modelo de spaCy en español mete ruido en columnas numéricas:** ids, códigos CIE y dosis salen como «lugar» u
  «organización» con score bajo. Hay que subir el umbral o ignorar el NER en columnas no textuales.

## Entorno

- Mac M5 Pro, 16 GB. `.venv` del repo: presidio-analyzer y presidio-structured 2.2.364, spaCy 3.8.16,
  `en_core_web_lg` 3.8.0, `es_core_news_lg` 3.8.0 (instalado para esta prueba).
- Script: `a1_presidio_es.py` (reusa las funciones de muestreo de A1m / A1s sin modificarlas).
- Misma metodología que A1m / A1s: 200 valores por columna (manual), 100 filas por tabla (structured), umbrales 0,
  0,4 y 0,6; columna marcada si ≥ 50 % de los valores tiene una detección.

### Configuraciones

| Config | Qué es |
|---|---|
| `en_defecto` | `AnalyzerEngine()` sin configurar (modelo en inglés) |
| `es_defecto` | `es_core_news_lg` + reconocedores predefinidos para `es` (DNI, NIE, correo, teléfono, tarjeta, IBAN…) |
| `es_config` | `es_defecto` + `PhoneRecognizer` con regiones `UY` y `ES` + reconocedor propio `UY_CEDULA` (patrones `1.234.567-8`, `1234567-8`, `12345678`, validados con el dígito verificador; contexto «cédula», «CI», «documento») |

El reconocedor de cédula es propio porque el de A3 (Paola) no está en el repositorio.

```bash
.venv/bin/python pruebas/espanol/A1-presidio/a1_presidio_es.py --base clinica_uy
.venv/bin/python pruebas/espanol/A1-presidio/a1_presidio_es.py --base clinica_es
.venv/bin/python pruebas/espanol/comparar_espanol.py --base clinica_uy   # y clinica_es
```

## Resultados (mejor variante por configuración y modo)

| Base | Config | Mejor variante | Precisión | Recall | F1 | Etiqueta bien |
|---|---|---|---|---|---|---|
| UY | en_defecto | structured most_common 0,4 | 0,66 | 0,90 | 0,76 | 17/22 |
| UY | es_defecto | structured highest_confidence 0,6 | 0,64 | 0,81 | 0,72 | 16/22 |
| UY | es_config | structured most_common 0,6 | 0,64 | 0,83 | 0,72 | 19/22 |
| UY | es_config | manual_contexto 0,0 | 0,73 | 0,64 | 0,68 | **21/22** |
| ES | en_defecto | manual_contexto 0,0 | 0,79 | 0,70 | 0,75 | 13/23 |
| ES | es_defecto | structured most_common 0,6 | 0,64 | 0,89 | 0,74 | 21/23 |
| ES | es_config | structured highest_confidence 0,4 | 0,61 | 0,82 | 0,70 | 21/23 |
| ES | es_config | manual_contexto 0,6 | 0,74 | 0,64 | 0,68 | **22/23** |

Referencia en inglés: A1s (Synthea) F1 0,78, 38 de 41 etiquetas bien; A1m (MIMIC) F1 0,78.

**Tiempo:** 7–12 s por variante manual; 104–255 s structured (las tres estrategias × tres umbrales).

## Hallazgos

- **En inglés, Presidio «acierta» columnas en español por accidente:** detecta fechas y teléfonos dentro de números
  de documento o ids. La métrica por columna no lo distingue; la etiqueta sí. Para el sistema importa la etiqueta,
  porque decide qué transformación se aplica (no es lo mismo enmascarar una fecha que una cédula).
- **Extender Presidio a Uruguay es barato:** el reconocedor de cédula son 20 líneas (patrón + dígito verificador),
  y los teléfonos, un parámetro. Es la extensibilidad que se buscaba (D: Presidio permite reconocedores propios).
- **Presidio solo ve valores:** las columnas de salud (motivo, medicamento, diagnóstico) no las detecta en ningún
  idioma; eso sigue siendo trabajo del LLM o de GLiNER2.

## Limitaciones

- Bases generadas por nosotros (ver `_bases/clinica.md`).
- El reconocedor de cédula se probó con las cédulas del generador, que siguen exactamente el formato esperado.

## Evidencia

- `resultados/<base>/a1<u|e>_columnas.csv` y `a1<u|e>_corrida.md`; `log_<base>.txt`.
- `resultados_comparados/espanol/<base>/`: métricas por variante y detección por columna.
