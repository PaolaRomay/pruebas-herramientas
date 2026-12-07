# A2u / A2e — LLM local (Gemma 4 12B) con datos en español y la ley de cada país — Detectar

**Quién / cuándo:** Jero (ejecutado por Claude Code a pedido de Jero), 2026-12-05.
**Fuente de cada dato:** P = prueba propia.

[← Pruebas en español](../README.md) · [A2m / A2s (inglés)](../../salud/A2-llm-local/ficha.md)

## En pocas palabras

- **El LLM sigue siendo el mejor detector, también en español:**
  - con la **política genérica de salud** de A2m / A2s (Ley 18.331 + HIPAA), **F1 0,90–0,93**, por encima de lo que
    daba en inglés (A2s 0,88, A2m 0,88);
  - con la **política escrita para cada país**, **F1 0,99** (UY: 41 de 42, 0 falsos positivos; ES: 43 de 44, 0 falsos
    positivos).
- **Qué aporta la política del país:**
  - elimina los 7–8 falsos positivos (dirección, localidad y teléfono de los centros; ids técnicos), porque dice que
    los datos de instituciones no son sensibles aunque tengan dirección o teléfono;
  - pone la etiqueta correcta a los documentos locales: con la política genérica, cédula, credencial cívica, nº de
    afiliado y nº de registro del MSP salen como «id de paciente»; con la del país, como documento de identidad,
    seguridad social o profesional.
- **Advertencia:** la política del país y la lista de verdad las escribió la misma persona (el asistente), con el
  mismo criterio. El 0,99 es un **techo**: muestra que si la persona usuaria explica bien su criterio, el LLM lo
  sigue. La cifra comparable con las otras herramientas es la de la política genérica.
- **Sin contaminación posible:** la base es nueva y no es pública; el LLM no puede conocer su esquema (en MIMIC y
  Synthea sí, ver A2m).

## Entorno

- Ollama 0.40.19, `gemma4:12b-it-qat`, temperatura 0, `think: false`, salida JSON forzada, 1 corrida (en A2m las
  corridas con temperatura 0 fueron idénticas).
- Script: `a2_llm_es.py` (reusa el de A2m / A2s sin modificarlo; cambia solo la política).
- Variantes: `a2a` (solo esquema) y `a2b` (esquema + 5 valores distintos por columna) × política `salud` o `pais`.
- Las dos políticas por país están en el script (`POLITICAS_PAIS`): Uruguay (Ley 18.331 art. 4, URCDP, cédula,
  credencial cívica, mutualistas, departamentos, registro del MSP) y España (RGPD art. 4.1 y 9, LOPDGDD, DNI/NIE,
  NSS, CIP, provincias, nº de colegiado).

```bash
.venv/bin/python pruebas/espanol/A2-llm-local/a2_llm_es.py --base clinica_uy --politica pais --variante a2b
```

## Resultados

| Base | Política | Entrada | Precisión | Recall | F1 | Etiqueta bien |
|---|---|---|---|---|---|---|
| UY | país | a2b | **1,00** | 0,98 | **0,99** | 21/22 |
| UY | país | a2a | 0,98 | 0,95 | 0,96 | 21/22 |
| UY | salud | a2a | 0,84 | 1,00 | 0,91 | 19/22 |
| UY | salud | a2b | 0,84 | 0,98 | 0,90 | 19/22 |
| ES | país | a2b | **1,00** | 0,98 | **0,99** | 22/23 |
| ES | país | a2a | 0,95 | 0,95 | 0,95 | 22/23 |
| ES | salud | a2a / a2b | 0,86 | 1,00 | 0,93 | 20/23 |

- Únicos falsos negativos con la política del país: `paciente.cod_prestador` (UY) y `profesional.id_profesional`
  (ES).
- **Tiempo:** 3 a 4 minutos por corrida (10 tablas), más que en MIMIC por tabla porque las tablas tienen más columnas
  de texto.

## Hallazgos

- **La «ley aplicable» como parámetro funciona:** cambiar la política (sin cambiar nada más) mejora la precisión de
  0,84–0,86 a 1,00. Es el parámetro de la hoja «Parámetros del sistema».
- **Los valores ayudan poco** cuando los nombres de columna son claros (a2a ≈ a2b), igual que en A2m / A2s.
- **El español no es un problema para el LLM:** clasifica igual o mejor que en inglés.

## Limitaciones

- Política del país y verdad del mismo autor (ver advertencia). *Para cerrar:* que Paola (o las tutoras) escriban la
  política sin ver la verdad, o revisen la verdad sin ver la política.
- Esquema con nombres claros en español; con nombres opacos (`col_03`) el LLM dependería de los valores (variante
  ofuscada de A2m, no repetida acá).
- Una corrida.

## Evidencia

- `resultados/<base>/a2<u|e>_<politica>_<variante>_columnas.csv` y `_corrida.md`; respuestas crudas en
  `resultados/<base>/crudo/` (sin valores de filas); `log_*.txt`.
