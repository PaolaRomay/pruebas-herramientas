# A4u / A4e — GLiNER2 (multilingüe) con datos en español — Detectar

**Quién / cuándo:** Jero (ejecutado por Claude Code a pedido de Jero), 2026-12-05.
**Fuente de cada dato:** P = prueba propia.

[← Pruebas en español](../README.md) · [A4m / A4s (inglés)](../../salud/A4-gliner2/ficha.md)

## En pocas palabras

- **Funciona en español sin configurar nada:** F1 0,79 (UY) y 0,78 (ES), apenas por debajo de inglés (A4s 0,85; A4m
  0,83). Es el mismo modelo multilingüe de A4m.
- **Pedir las etiquetas en español mejora la etiqueta, no el F1:** con etiquetas en inglés, la cédula sale como
  «teléfono» (UY); con etiquetas en español y el nombre de la columna como contexto, sale como «documento de
  identidad». Etiquetas bien: 17 → 21 de 22 (UY); 21 → 22 de 23 (ES).
- **Encuentra lo que Presidio no ve:** medicamento, nacionalidad, credencial cívica, nº de afiliado, CIP, NSS, nº de
  colegiado (como identificadores genéricos).
- **Sigue fallando donde fallaba en inglés:** ids técnicos y códigos (`id_consulta`, `codigo_prueba`, `cie10.codigo`)
  y los señuelos institucionales (`centro.nombre`, `centro.telefono`): 16–18 falsos positivos. No sabe si un
  teléfono es de una persona o de un hospital.
- **Texto libre (`observaciones`):** lo marca, pero por el teléfono que aparece; el detalle por fragmento queda para
  la etapa 2.

## Entorno

- `.venv` del repo: gliner2 2.1.0, transformers 5.22.2; modelo `fastino/gliner2-privacy-filter-PII-multi`; GPU de la
  Mac (`mps`).
- Script: `a4_gliner2_es.py` (reusa el muestreo de A4m / A4s). 100 valores por columna, umbrales 0,3, 0,5, 0,7;
  columna marcada si ≥ 50 % de los valores tiene una detección.
- Variantes: `etiquetas_en` (18 etiquetas en inglés, como A4m pero con identificadores genéricos en lugar de los de
  EE. UU.) y `etiquetas_es` (las mismas en español), cada una con y sin `_contexto` (nombre de la columna delante).

```bash
.venv/bin/python pruebas/espanol/A4-gliner2/a4_gliner2_es.py --base clinica_uy   # y clinica_es
```

## Resultados (mejores variantes)

| Base | Variante | Precisión | Recall | F1 | Etiqueta bien |
|---|---|---|---|---|---|
| UY | etiquetas_en 0,3 | 0,70 | 0,90 | **0,79** | 17/22 |
| UY | etiquetas_es_contexto 0,7 | 0,77 | 0,79 | 0,78 | **21/22** |
| UY | etiquetas_es 0,3 | 0,66 | 0,90 | 0,76 | 20/22 |
| ES | etiquetas_es_contexto 0,5 | 0,72 | 0,86 | **0,78** | **22/23** |
| ES | etiquetas_es 0,3 | 0,67 | 0,89 | 0,76 | 21/23 |
| ES | etiquetas_en 0,3 | 0,68 | 0,86 | 0,76 | 21/23 |

**Tiempo:** 65–110 s por variante (67–69 columnas × 100 valores); las etiquetas en español tardan ~40 % más
(texto más largo).

## Documentos y salud (etiqueta asignada)

| Columna | etiquetas_en | etiquetas_es | etiquetas_es_contexto |
|---|---|---|---|
| `cedula` (UY) | teléfono | identificación | identificación |
| documento del familiar (UY) | teléfono | identificación | documento de identidad |
| `dni_nie` (ES) | identificación | identificación | documento de identidad |
| `nss` (ES) | teléfono | identificación | identificación |
| `nro_afiliado` (UY) | teléfono | identificación | nº de afiliado |
| `medicamento` | medicamento | medicamento | medicamento |
| `motivo` | persona (mal) | persona (mal) | no (falso negativo) |

## Hallazgos

- **GLiNER2 es el detector «sin configuración» más robusto al idioma** de los probados: no depende de reconocedores
  por país.
- **No distingue formatos:** ve «un número» y elige la etiqueta por lo que pide el usuario. Para saber que un número
  es una cédula válida hace falta el patrón con dígito verificador (Presidio configurado). Son complementarios.

## Evidencia

- `resultados/<base>/a4<u|e>_columnas.csv` y `a4<u|e>_corrida.md`; `log_<base>.txt`.
- `resultados_comparados/espanol/<base>/`.
