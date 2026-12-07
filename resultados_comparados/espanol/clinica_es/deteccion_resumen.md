# Detección de columnas sensibles: comparación entre pruebas

Generado: 2026-12-05 19:32

## Entradas

- Lista de referencia: `pruebas/espanol/_bases/verdad/es/verdad_columnas.csv` (sha256 `ede590da53e6499d8c16d02516da5846d8b67e1e661d4571aabf5521110502b6`): 44 sensibles, 25 no sensibles, 0 dudosas (las dudosas no entran en las métricas)
- Excluidas de las métricas (no evaluables): ninguna
- `pruebas/espanol/A1-presidio/resultados/clinica_es/a1e_columnas.csv` (formato común, sha256 `937f0355a57c…`)
- `pruebas/espanol/A2-llm-local/resultados/clinica_es/a2e_pais_a2a_columnas.csv` (formato común, sha256 `1ec41b3041a1…`)
- `pruebas/espanol/A2-llm-local/resultados/clinica_es/a2e_pais_a2b_columnas.csv` (formato común, sha256 `f7f5c4553f06…`)
- `pruebas/espanol/A2-llm-local/resultados/clinica_es/a2e_salud_a2a_columnas.csv` (formato común, sha256 `5b8c81b888cd…`)
- `pruebas/espanol/A2-llm-local/resultados/clinica_es/a2e_salud_a2b_columnas.csv` (formato común, sha256 `c7619ef6a064…`)
- `pruebas/espanol/A4-gliner2/resultados/clinica_es/a4e_columnas.csv` (formato común, sha256 `aa1ad680b21d…`)
- `pruebas/espanol/A5-anon-detect/resultados/clinica_es/a5e_columnas.csv` (formato común, sha256 `d33ee8e2f689…`)
- `pruebas/espanol/A6-llm-presidio/resultados/clinica_es/a6e_columnas.csv` (formato común, sha256 `ae2be2711a1a…`)

## Comparación

Orden: F1 y, a igualdad, recall (en anonimización un FN es un dato que se filtra). «Eval.» = columnas que entraron en las métricas: si una herramienta no analizó alguna, su denominador es menor. Las variantes con varias corridas muestran el promedio.

| Prueba | Variante | Corridas | Eval. | TP | FP | FN | TN | Precisión | Recall | F1 | Etiqueta |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A2e | pais_a2b | 1 | 69 | 43 | 0 | 1 | 25 | 1.00 | 0.98 | 0.99 | 22/23 |
| A2e | pais_a2a | 1 | 69 | 42 | 2 | 2 | 23 | 0.95 | 0.95 | 0.95 | 22/23 |
| A6e | cascada (pais_a2b + presidio) | 1 | 69 | 43 | 5 | 1 | 20 | 0.90 | 0.98 | 0.93 | 22/23 |
| A2e | salud_a2a | 1 | 69 | 44 | 7 | 0 | 18 | 0.86 | 1.00 | 0.93 | 20/23 |
| A2e | salud_a2b | 1 | 69 | 44 | 7 | 0 | 18 | 0.86 | 1.00 | 0.93 | 20/23 |
| A6e | cascada (pais_a2a + presidio) | 1 | 69 | 42 | 6 | 2 | 19 | 0.88 | 0.95 | 0.91 | 22/23 |
| A6e | interseccion (pais_a2b + presidio) | 1 | 69 | 35 | 0 | 9 | 25 | 1.00 | 0.80 | 0.89 | 22/23 |
| A6e | interseccion (pais_a2a + presidio) | 1 | 69 | 34 | 2 | 10 | 23 | 0.94 | 0.77 | 0.85 | 22/23 |
| A6e | union (pais_a2a + presidio) | 1 | 69 | 44 | 23 | 0 | 2 | 0.66 | 1.00 | 0.79 | 22/23 |
| A6e | union (pais_a2b + presidio) | 1 | 69 | 44 | 23 | 0 | 2 | 0.66 | 1.00 | 0.79 | 22/23 |
| A4e | etiquetas_es_contexto umbral 0.5 | 1 | 69 | 38 | 15 | 6 | 10 | 0.72 | 0.86 | 0.78 | 22/23 |
| A4e | etiquetas_es umbral 0.3 | 1 | 69 | 39 | 19 | 5 | 6 | 0.67 | 0.89 | 0.76 | 21/23 |
| A4e | etiquetas_en umbral 0.3 | 1 | 69 | 38 | 18 | 6 | 7 | 0.68 | 0.86 | 0.76 | 21/23 |
| A4e | etiquetas_es_contexto umbral 0.3 | 1 | 69 | 39 | 20 | 5 | 5 | 0.66 | 0.89 | 0.76 | 22/23 |
| A4e | etiquetas_en_contexto umbral 0.3 | 1 | 69 | 38 | 19 | 6 | 6 | 0.67 | 0.86 | 0.75 | 22/23 |
| A4e | etiquetas_es_contexto umbral 0.7 | 1 | 69 | 33 | 11 | 11 | 14 | 0.75 | 0.75 | 0.75 | 22/23 |
| A4e | etiquetas_en umbral 0.7 | 1 | 69 | 30 | 6 | 14 | 19 | 0.83 | 0.68 | 0.75 | 21/23 |
| A1e | en_defecto manual_contexto umbral 0.0 | 1 | 69 | 31 | 8 | 13 | 17 | 0.79 | 0.70 | 0.75 | 13/23 |
| A1e | es_defecto structured:highest_confidence umbral 0.0 | 1 | 69 | 39 | 22 | 5 | 3 | 0.64 | 0.89 | 0.74 | 21/23 |
| A1e | es_defecto structured:highest_confidence umbral 0.4 | 1 | 69 | 39 | 22 | 5 | 3 | 0.64 | 0.89 | 0.74 | 21/23 |
| A1e | es_defecto structured:highest_confidence umbral 0.6 | 1 | 69 | 39 | 22 | 5 | 3 | 0.64 | 0.89 | 0.74 | 21/23 |
| A1e | es_defecto structured:mixed umbral 0.0 | 1 | 69 | 39 | 22 | 5 | 3 | 0.64 | 0.89 | 0.74 | 21/23 |
| A1e | es_defecto structured:mixed umbral 0.4 | 1 | 69 | 39 | 22 | 5 | 3 | 0.64 | 0.89 | 0.74 | 21/23 |
| A1e | es_defecto structured:mixed umbral 0.6 | 1 | 69 | 39 | 22 | 5 | 3 | 0.64 | 0.89 | 0.74 | 21/23 |
| A1e | es_defecto structured:most_common umbral 0.0 | 1 | 69 | 39 | 22 | 5 | 3 | 0.64 | 0.89 | 0.74 | 21/23 |
| A1e | es_defecto structured:most_common umbral 0.4 | 1 | 69 | 39 | 22 | 5 | 3 | 0.64 | 0.89 | 0.74 | 21/23 |
| A1e | es_defecto structured:most_common umbral 0.6 | 1 | 69 | 39 | 22 | 5 | 3 | 0.64 | 0.89 | 0.74 | 21/23 |
| A4e | etiquetas_en_contexto umbral 0.5 | 1 | 69 | 34 | 14 | 10 | 11 | 0.71 | 0.77 | 0.74 | 22/23 |
| A1e | en_defecto structured:highest_confidence umbral 0.0 | 1 | 69 | 37 | 20 | 7 | 5 | 0.65 | 0.84 | 0.73 | 15/23 |
| A1e | en_defecto structured:highest_confidence umbral 0.4 | 1 | 69 | 37 | 20 | 7 | 5 | 0.65 | 0.84 | 0.73 | 15/23 |
| A1e | en_defecto structured:highest_confidence umbral 0.6 | 1 | 69 | 37 | 20 | 7 | 5 | 0.65 | 0.84 | 0.73 | 15/23 |
| A1e | en_defecto structured:mixed umbral 0.0 | 1 | 69 | 37 | 20 | 7 | 5 | 0.65 | 0.84 | 0.73 | 15/23 |
| A1e | en_defecto structured:mixed umbral 0.4 | 1 | 69 | 37 | 20 | 7 | 5 | 0.65 | 0.84 | 0.73 | 15/23 |
| A1e | en_defecto structured:mixed umbral 0.6 | 1 | 69 | 37 | 20 | 7 | 5 | 0.65 | 0.84 | 0.73 | 15/23 |
| A1e | en_defecto structured:most_common umbral 0.0 | 1 | 69 | 37 | 20 | 7 | 5 | 0.65 | 0.84 | 0.73 | 15/23 |
| A1e | en_defecto structured:most_common umbral 0.4 | 1 | 69 | 37 | 20 | 7 | 5 | 0.65 | 0.84 | 0.73 | 15/23 |
| A1e | en_defecto structured:most_common umbral 0.6 | 1 | 69 | 37 | 20 | 7 | 5 | 0.65 | 0.84 | 0.73 | 15/23 |
| A4e | etiquetas_en umbral 0.5 | 1 | 69 | 34 | 15 | 10 | 10 | 0.69 | 0.77 | 0.73 | 21/23 |
| A4e | etiquetas_en_contexto umbral 0.7 | 1 | 69 | 32 | 12 | 12 | 13 | 0.73 | 0.73 | 0.73 | 22/23 |
| A4e | etiquetas_es umbral 0.5 | 1 | 69 | 34 | 17 | 10 | 8 | 0.67 | 0.77 | 0.72 | 21/23 |
| A1e | en_defecto manual umbral 0.0 | 1 | 69 | 27 | 5 | 17 | 20 | 0.84 | 0.61 | 0.71 | 15/23 |
| A4e | etiquetas_es umbral 0.7 | 1 | 69 | 27 | 5 | 17 | 20 | 0.84 | 0.61 | 0.71 | 20/23 |
| A1e | es_config structured:highest_confidence umbral 0.0 | 1 | 69 | 36 | 23 | 8 | 2 | 0.61 | 0.82 | 0.70 | 21/23 |
| A1e | es_config structured:highest_confidence umbral 0.4 | 1 | 69 | 36 | 23 | 8 | 2 | 0.61 | 0.82 | 0.70 | 21/23 |
| A1e | es_config structured:highest_confidence umbral 0.6 | 1 | 69 | 36 | 23 | 8 | 2 | 0.61 | 0.82 | 0.70 | 21/23 |
| A1e | es_config structured:mixed umbral 0.0 | 1 | 69 | 36 | 23 | 8 | 2 | 0.61 | 0.82 | 0.70 | 21/23 |
| A1e | es_config structured:mixed umbral 0.4 | 1 | 69 | 36 | 23 | 8 | 2 | 0.61 | 0.82 | 0.70 | 21/23 |
| A1e | es_config structured:mixed umbral 0.6 | 1 | 69 | 36 | 23 | 8 | 2 | 0.61 | 0.82 | 0.70 | 21/23 |
| A1e | es_config structured:most_common umbral 0.0 | 1 | 69 | 36 | 23 | 8 | 2 | 0.61 | 0.82 | 0.70 | 21/23 |
| A1e | es_config structured:most_common umbral 0.4 | 1 | 69 | 36 | 23 | 8 | 2 | 0.61 | 0.82 | 0.70 | 21/23 |
| A1e | es_config structured:most_common umbral 0.6 | 1 | 69 | 36 | 23 | 8 | 2 | 0.61 | 0.82 | 0.70 | 21/23 |
| A1e | es_config manual_contexto umbral 0.6 | 1 | 69 | 28 | 10 | 16 | 15 | 0.74 | 0.64 | 0.68 | 22/23 |
| A1e | es_config manual_contexto umbral 0.0 | 1 | 69 | 28 | 11 | 16 | 14 | 0.72 | 0.64 | 0.67 | 22/23 |
| A1e | es_config manual_contexto umbral 0.4 | 1 | 69 | 28 | 11 | 16 | 14 | 0.72 | 0.64 | 0.67 | 22/23 |
| A1e | es_defecto manual_contexto umbral 0.0 | 1 | 69 | 25 | 9 | 19 | 16 | 0.74 | 0.57 | 0.64 | 19/23 |
| A1e | es_defecto manual_contexto umbral 0.4 | 1 | 69 | 25 | 9 | 19 | 16 | 0.74 | 0.57 | 0.64 | 19/23 |
| A1e | es_defecto manual_contexto umbral 0.6 | 1 | 69 | 25 | 9 | 19 | 16 | 0.74 | 0.57 | 0.64 | 19/23 |
| A1e | en_defecto manual_contexto umbral 0.4 | 1 | 69 | 24 | 7 | 20 | 18 | 0.77 | 0.55 | 0.64 | 13/23 |
| A1e | en_defecto manual_contexto umbral 0.6 | 1 | 69 | 24 | 7 | 20 | 18 | 0.77 | 0.55 | 0.64 | 13/23 |
| A1e | es_config manual umbral 0.0 | 1 | 69 | 25 | 11 | 19 | 14 | 0.69 | 0.57 | 0.62 | 22/23 |
| A1e | es_config manual umbral 0.4 | 1 | 69 | 25 | 11 | 19 | 14 | 0.69 | 0.57 | 0.62 | 22/23 |
| A1e | en_defecto manual umbral 0.4 | 1 | 69 | 21 | 4 | 23 | 21 | 0.84 | 0.48 | 0.61 | 15/23 |
| A1e | es_config manual umbral 0.6 | 1 | 69 | 22 | 9 | 22 | 16 | 0.71 | 0.50 | 0.59 | 19/23 |
| A1e | es_defecto manual umbral 0.0 | 1 | 69 | 22 | 9 | 22 | 16 | 0.71 | 0.50 | 0.59 | 19/23 |
| A1e | es_defecto manual umbral 0.4 | 1 | 69 | 22 | 9 | 22 | 16 | 0.71 | 0.50 | 0.59 | 19/23 |
| A1e | es_defecto manual umbral 0.6 | 1 | 69 | 22 | 9 | 22 | 16 | 0.71 | 0.50 | 0.59 | 19/23 |
| A1e | en_defecto manual umbral 0.6 | 1 | 69 | 19 | 4 | 25 | 21 | 0.83 | 0.43 | 0.57 | 15/23 |
| A5e | es_ES | 1 | 69 | 17 | 5 | 27 | 20 | 0.77 | 0.39 | 0.52 | 11/23 |
| A5e | es_ES_directos | 1 | 69 | 15 | 5 | 29 | 20 | 0.75 | 0.34 | 0.47 | 10/23 |
| A5e | en_US | 1 | 69 | 0 | 0 | 44 | 25 | 0.00 | 0.00 | 0.00 | 0/23 |
| A5e | en_US_directos | 1 | 69 | 0 | 0 | 44 | 25 | 0.00 | 0.00 | 0.00 | 0/23 |
| A5e | fr_FR | 1 | 69 | 0 | 0 | 44 | 25 | 0.00 | 0.00 | 0.00 | 0/23 |
| A5e | fr_FR_directos | 1 | 69 | 0 | 0 | 44 | 25 | 0.00 | 0.00 | 0.00 | 0/23 |

## Columnas sensibles que se escaparon

Por prueba: configuraciones (variante × corrida) que no la marcaron / que la analizaron.

- Ninguna herramienta la detectó: ninguna
- receta.frecuencia: A1e 36/45, A4e 12/12, A5e 6/6, A6e 2/6
- paciente.sexo: A1e 45/45, A4e 3/12, A5e 5/6, A6e 2/6
- paciente.tipo_documento: A1e 42/45, A4e 5/12, A5e 6/6, A6e 2/6
- paciente.codigo_postal: A1e 36/45, A4e 8/12, A5e 4/6, A6e 2/6
- consulta.motivo: A1e 30/45, A4e 7/12, A5e 6/6, A6e 2/6
- resultado_lab.valor: A1e 27/45, A4e 11/12, A5e 6/6
- consulta.cod_profesional: A1e 27/45, A4e 9/12, A5e 6/6
- receta.dosis: A1e 27/45, A4e 9/12, A5e 6/6
- profesional.id_profesional: A1e 21/45, A2e 1/4, A4e 6/12, A5e 6/6, A6e 2/6
- consulta.paciente_id: A1e 24/45, A4e 4/12, A5e 4/6, A6e 2/6
- contacto_emergencia.paciente_id: A1e 24/45, A4e 3/12, A5e 4/6, A6e 2/6
- paciente.nacionalidad: A1e 27/45, A5e 6/6
- paciente.id_paciente: A1e 21/45, A4e 3/12, A5e 4/6, A6e 2/6
- contacto_emergencia.parentesco: A1e 15/45, A4e 7/12, A5e 6/6
- receta.medicamento: A1e 18/45, A5e 6/6
- resultado_lab.prueba: A1e 12/45, A2e 1/4, A4e 2/12, A5e 6/6, A6e 2/6
- paciente.estado_civil: A1e 12/45, A4e 4/12, A5e 6/6
- diagnostico.codigo_cie10: A1e 10/45, A4e 4/12, A5e 6/6
- paciente.cod_prestador: A1e 6/45, A2e 1/4, A4e 4/12, A5e 6/6, A6e 2/6
- paciente.nss: A1e 15/45, A5e 4/6
- profesional.nro_colegiado: A1e 9/45, A4e 3/12, A5e 6/6
- contacto_emergencia.telefono: A1e 11/45, A5e 4/6
- paciente.telefono: A1e 11/45, A5e 4/6
- profesional.telefono: A1e 11/45, A5e 4/6
- paciente.cip: A1e 6/45, A4e 1/12, A5e 6/6
- contacto_emergencia.documento: A1e 4/45, A5e 6/6
- paciente.localidad: A4e 6/12, A5e 4/6
- paciente.dni_nie: A1e 2/45, A5e 6/6
- consulta.fecha_hora: A5e 6/6
- consulta.observaciones: A5e 6/6
- paciente.comunidad_autonoma: A5e 6/6
- paciente.primer_apellido: A5e 6/6
- paciente.provincia: A5e 6/6
- paciente.segundo_apellido: A5e 6/6
- receta.fecha_fin: A5e 6/6
- receta.fecha_inicio: A5e 6/6
- resultado_lab.fecha: A5e 6/6
- paciente.direccion: A4e 1/12, A5e 4/6
- paciente.fecha_nacimiento: A5e 5/6
- contacto_emergencia.nombre_completo: A5e 4/6
- paciente.correo: A5e 4/6
- paciente.nombre: A5e 4/6
- profesional.apellidos: A5e 4/6
- profesional.nombre: A5e 4/6

## Falsos positivos compartidos

No sensibles marcadas por más de una prueba (herramienta distinta).

- centro.direccion: A1e, A2e, A4e, A5e, A6e
- centro.id_centro: A1e, A4e, A6e
- centro.localidad: A1e, A2e, A4e, A5e, A6e
- centro.nombre: A1e, A2e, A4e, A5e, A6e
- centro.provincia: A1e, A2e, A4e, A6e
- centro.telefono: A1e, A2e, A4e, A5e, A6e
- cie10.codigo: A1e, A4e, A6e
- cie10.descripcion: A1e, A4e, A6e
- consulta.centro: A1e, A4e, A6e
- consulta.id_consulta: A1e, A4e, A6e
- contacto_emergencia.id_contacto: A1e, A4e
- diagnostico.consulta_id: A1e, A2e, A4e, A6e
- diagnostico.id_diagnostico: A1e, A4e, A6e
- diagnostico.principal: A1e, A6e
- prestador.cod_prestador: A1e, A4e, A6e
- prestador.nombre: A1e, A2e, A4e, A5e, A6e
- prestador.tipo: A1e, A6e
- profesional.especialidad: A1e, A4e, A6e
- profesional.id_centro: A1e, A4e, A6e
- receta.id_consulta: A1e, A2e, A4e, A6e
- receta.id_receta: A1e, A4e, A6e
- resultado_lab.codigo_prueba: A1e, A4e, A6e
- resultado_lab.consulta: A1e, A4e, A6e
- resultado_lab.id_resultado: A1e, A2e, A4e, A6e

Detalle en `deteccion_metricas.csv` (una fila por prueba + variante + corrida, con FN y FP) y `deteccion_por_columna.csv` (matriz columna × configuración).
