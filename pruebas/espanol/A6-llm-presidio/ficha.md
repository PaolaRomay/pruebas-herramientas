# A6u / A6e — LLM propone, Presidio confirma (datos en español) — Detectar

**Quién / cuándo:** Jero (ejecutado por Claude Code a pedido de Jero), 2026-12-05.
**Fuente de cada dato:** P = prueba propia.

[← Pruebas en español](../README.md) · [A6m / A6s (inglés)](../../salud/A6-llm-presidio/ficha.md)

## En pocas palabras

- **Combinar no mejora al LLM solo**, igual que en A6m / A6s (P):
  - **intersección** (el LLM propone y Presidio confirma): precisión 1,00 pero recall 0,80 (Presidio no ve columnas
    de salud ni ids);
  - **unión:** recall 1,00 pero 20–23 falsos positivos (todo el ruido de Presidio);
  - **cascada** (decide el LLM; Presidio agrega solo formatos fuertes: cédula, DNI/NIE, correo, teléfono): F1 0,92–0,93,
    por debajo del LLM solo (0,99). Los 5 falsos positivos son «teléfonos»: el de los centros y **4 columnas de ids
    numéricos** (`id_receta`, `consulta`, `id_diagnostico`…), que el reconocedor de teléfonos con regiones UY y ES
    toma como números de teléfono.
- Con la política del país, el LLM ya etiqueta bien los documentos; Presidio no le agrega nada.
- **Uso que sí tendría Presidio configurado:** validar el formato (dígito verificador) de una columna que el LLM ya
  marcó como documento, para elegir la transformación. No como detector.

## Entorno

- Script: `a6_combinar_es.py`. No vuelve a correr herramientas: combina A2 (`pais_a2b` y `pais_a2a`) con A1
  `es_config structured:most_common umbral 0.0` (la configuración equivalente a la de A6m / A6s, fijada antes de ver
  los resultados).

## Resultados

| Base | Regla | Precisión | Recall | F1 |
|---|---|---|---|---|
| UY | LLM solo (pais_a2b, referencia) | 1,00 | 0,98 | **0,99** |
| UY | cascada | 0,89 | 0,98 | 0,93 |
| UY | intersección | 1,00 | 0,81 | 0,89 |
| UY | unión | 0,68 | 1,00 | 0,81 |
| ES | LLM solo (pais_a2b, referencia) | 1,00 | 0,98 | **0,99** |
| ES | cascada | 0,90 | 0,98 | 0,93 |
| ES | intersección | 1,00 | 0,80 | 0,89 |
| ES | unión | 0,66 | 1,00 | 0,79 |

## Evidencia

- `resultados/<base>/a6<u|e>_columnas.csv` (con lo que marcó cada herramienta por separado).
