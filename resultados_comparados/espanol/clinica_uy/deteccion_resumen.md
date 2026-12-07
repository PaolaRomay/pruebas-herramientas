# Detección de columnas sensibles: comparación entre pruebas

Generado: 2026-12-05 19:32

## Entradas

- Lista de referencia: `pruebas/espanol/_bases/verdad/uy/verdad_columnas.csv` (sha256 `ffcfe338d749d44f8e1e99400b23b58a4bf6f7732fabdf1290642935f6f35762`): 42 sensibles, 25 no sensibles, 0 dudosas (las dudosas no entran en las métricas)
- Excluidas de las métricas (no evaluables): ninguna
- `pruebas/espanol/A1-presidio/resultados/clinica_uy/a1u_columnas.csv` (formato común, sha256 `d6ba51fc8e25…`)
- `pruebas/espanol/A2-llm-local/resultados/clinica_uy/a2u_pais_a2a_columnas.csv` (formato común, sha256 `d1f6551ea78e…`)
- `pruebas/espanol/A2-llm-local/resultados/clinica_uy/a2u_pais_a2b_columnas.csv` (formato común, sha256 `d5710c6d5e2f…`)
- `pruebas/espanol/A2-llm-local/resultados/clinica_uy/a2u_salud_a2a_columnas.csv` (formato común, sha256 `ab9ed53c3603…`)
- `pruebas/espanol/A2-llm-local/resultados/clinica_uy/a2u_salud_a2b_columnas.csv` (formato común, sha256 `0ea1d0b63bb6…`)
- `pruebas/espanol/A4-gliner2/resultados/clinica_uy/a4u_columnas.csv` (formato común, sha256 `4285463040ed…`)
- `pruebas/espanol/A5-anon-detect/resultados/clinica_uy/a5u_columnas.csv` (formato común, sha256 `54ec00f1cd8c…`)
- `pruebas/espanol/A6-llm-presidio/resultados/clinica_uy/a6u_columnas.csv` (formato común, sha256 `994ddd1d0c87…`)

## Comparación

Orden: F1 y, a igualdad, recall (en anonimización un FN es un dato que se filtra). «Eval.» = columnas que entraron en las métricas: si una herramienta no analizó alguna, su denominador es menor. Las variantes con varias corridas muestran el promedio.

| Prueba | Variante | Corridas | Eval. | TP | FP | FN | TN | Precisión | Recall | F1 | Etiqueta |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A2u | pais_a2b | 1 | 67 | 41 | 0 | 1 | 25 | 1.00 | 0.98 | 0.99 | 21/22 |
| A2u | pais_a2a | 1 | 67 | 40 | 1 | 2 | 24 | 0.98 | 0.95 | 0.96 | 21/22 |
| A6u | cascada (pais_a2b + presidio) | 1 | 67 | 41 | 5 | 1 | 20 | 0.89 | 0.98 | 0.93 | 21/22 |
| A6u | cascada (pais_a2a + presidio) | 1 | 67 | 40 | 5 | 2 | 20 | 0.89 | 0.95 | 0.92 | 21/22 |
| A2u | salud_a2a | 1 | 67 | 42 | 8 | 0 | 17 | 0.84 | 1.00 | 0.91 | 19/22 |
| A2u | salud_a2b | 1 | 67 | 41 | 8 | 1 | 17 | 0.84 | 0.98 | 0.90 | 19/22 |
| A6u | interseccion (pais_a2b + presidio) | 1 | 67 | 34 | 0 | 8 | 25 | 1.00 | 0.81 | 0.89 | 21/22 |
| A6u | interseccion (pais_a2a + presidio) | 1 | 67 | 33 | 1 | 9 | 24 | 0.97 | 0.79 | 0.87 | 21/22 |
| A6u | union (pais_a2a + presidio) | 1 | 67 | 42 | 20 | 0 | 5 | 0.68 | 1.00 | 0.81 | 21/22 |
| A6u | union (pais_a2b + presidio) | 1 | 67 | 42 | 20 | 0 | 5 | 0.68 | 1.00 | 0.81 | 21/22 |
| A4u | etiquetas_en umbral 0.3 | 1 | 67 | 38 | 16 | 4 | 9 | 0.70 | 0.90 | 0.79 | 17/22 |
| A4u | etiquetas_es_contexto umbral 0.7 | 1 | 67 | 33 | 10 | 9 | 15 | 0.77 | 0.79 | 0.78 | 21/22 |
| A4u | etiquetas_es_contexto umbral 0.5 | 1 | 67 | 36 | 15 | 6 | 10 | 0.71 | 0.86 | 0.77 | 21/22 |
| A1u | en_defecto structured:highest_confidence umbral 0.0 | 1 | 67 | 38 | 20 | 4 | 5 | 0.66 | 0.90 | 0.76 | 14/22 |
| A1u | en_defecto structured:highest_confidence umbral 0.4 | 1 | 67 | 38 | 20 | 4 | 5 | 0.66 | 0.90 | 0.76 | 14/22 |
| A1u | en_defecto structured:highest_confidence umbral 0.6 | 1 | 67 | 38 | 20 | 4 | 5 | 0.66 | 0.90 | 0.76 | 14/22 |
| A1u | en_defecto structured:mixed umbral 0.0 | 1 | 67 | 38 | 20 | 4 | 5 | 0.66 | 0.90 | 0.76 | 14/22 |
| A1u | en_defecto structured:mixed umbral 0.4 | 1 | 67 | 38 | 20 | 4 | 5 | 0.66 | 0.90 | 0.76 | 14/22 |
| A1u | en_defecto structured:mixed umbral 0.6 | 1 | 67 | 38 | 20 | 4 | 5 | 0.66 | 0.90 | 0.76 | 14/22 |
| A1u | en_defecto structured:most_common umbral 0.0 | 1 | 67 | 38 | 20 | 4 | 5 | 0.66 | 0.90 | 0.76 | 17/22 |
| A1u | en_defecto structured:most_common umbral 0.4 | 1 | 67 | 38 | 20 | 4 | 5 | 0.66 | 0.90 | 0.76 | 17/22 |
| A1u | en_defecto structured:most_common umbral 0.6 | 1 | 67 | 38 | 20 | 4 | 5 | 0.66 | 0.90 | 0.76 | 17/22 |
| A4u | etiquetas_es umbral 0.3 | 1 | 67 | 38 | 20 | 4 | 5 | 0.66 | 0.90 | 0.76 | 20/22 |
| A4u | etiquetas_es_contexto umbral 0.3 | 1 | 67 | 37 | 21 | 5 | 4 | 0.64 | 0.88 | 0.74 | 21/22 |
| A4u | etiquetas_en umbral 0.5 | 1 | 67 | 33 | 15 | 9 | 10 | 0.69 | 0.79 | 0.73 | 16/22 |
| A4u | etiquetas_es umbral 0.7 | 1 | 67 | 27 | 5 | 15 | 20 | 0.84 | 0.64 | 0.73 | 20/22 |
| A4u | etiquetas_en_contexto umbral 0.3 | 1 | 67 | 35 | 19 | 7 | 6 | 0.65 | 0.83 | 0.73 | 21/22 |
| A4u | etiquetas_en_contexto umbral 0.5 | 1 | 67 | 32 | 14 | 10 | 11 | 0.70 | 0.76 | 0.73 | 21/22 |
| A4u | etiquetas_en umbral 0.7 | 1 | 67 | 28 | 7 | 14 | 18 | 0.80 | 0.67 | 0.73 | 16/22 |
| A4u | etiquetas_es umbral 0.5 | 1 | 67 | 33 | 16 | 9 | 9 | 0.67 | 0.79 | 0.73 | 20/22 |
| A1u | es_config structured:highest_confidence umbral 0.0 | 1 | 67 | 35 | 20 | 7 | 5 | 0.64 | 0.83 | 0.72 | 18/22 |
| A1u | es_config structured:highest_confidence umbral 0.4 | 1 | 67 | 35 | 20 | 7 | 5 | 0.64 | 0.83 | 0.72 | 18/22 |
| A1u | es_config structured:highest_confidence umbral 0.6 | 1 | 67 | 35 | 20 | 7 | 5 | 0.64 | 0.83 | 0.72 | 18/22 |
| A1u | es_config structured:mixed umbral 0.0 | 1 | 67 | 35 | 20 | 7 | 5 | 0.64 | 0.83 | 0.72 | 18/22 |
| A1u | es_config structured:mixed umbral 0.4 | 1 | 67 | 35 | 20 | 7 | 5 | 0.64 | 0.83 | 0.72 | 18/22 |
| A1u | es_config structured:mixed umbral 0.6 | 1 | 67 | 35 | 20 | 7 | 5 | 0.64 | 0.83 | 0.72 | 18/22 |
| A1u | es_config structured:most_common umbral 0.0 | 1 | 67 | 35 | 20 | 7 | 5 | 0.64 | 0.83 | 0.72 | 19/22 |
| A1u | es_config structured:most_common umbral 0.4 | 1 | 67 | 35 | 20 | 7 | 5 | 0.64 | 0.83 | 0.72 | 19/22 |
| A1u | es_config structured:most_common umbral 0.6 | 1 | 67 | 35 | 20 | 7 | 5 | 0.64 | 0.83 | 0.72 | 19/22 |
| A1u | es_defecto structured:highest_confidence umbral 0.0 | 1 | 67 | 34 | 19 | 8 | 6 | 0.64 | 0.81 | 0.72 | 16/22 |
| A1u | es_defecto structured:highest_confidence umbral 0.4 | 1 | 67 | 34 | 19 | 8 | 6 | 0.64 | 0.81 | 0.72 | 16/22 |
| A1u | es_defecto structured:highest_confidence umbral 0.6 | 1 | 67 | 34 | 19 | 8 | 6 | 0.64 | 0.81 | 0.72 | 16/22 |
| A1u | es_defecto structured:mixed umbral 0.0 | 1 | 67 | 34 | 19 | 8 | 6 | 0.64 | 0.81 | 0.72 | 16/22 |
| A1u | es_defecto structured:mixed umbral 0.4 | 1 | 67 | 34 | 19 | 8 | 6 | 0.64 | 0.81 | 0.72 | 16/22 |
| A1u | es_defecto structured:mixed umbral 0.6 | 1 | 67 | 34 | 19 | 8 | 6 | 0.64 | 0.81 | 0.72 | 16/22 |
| A1u | es_defecto structured:most_common umbral 0.0 | 1 | 67 | 34 | 19 | 8 | 6 | 0.64 | 0.81 | 0.72 | 17/22 |
| A1u | es_defecto structured:most_common umbral 0.4 | 1 | 67 | 34 | 19 | 8 | 6 | 0.64 | 0.81 | 0.72 | 17/22 |
| A1u | es_defecto structured:most_common umbral 0.6 | 1 | 67 | 34 | 19 | 8 | 6 | 0.64 | 0.81 | 0.72 | 17/22 |
| A1u | en_defecto manual_contexto umbral 0.4 | 1 | 67 | 26 | 6 | 16 | 19 | 0.81 | 0.62 | 0.70 | 15/22 |
| A1u | en_defecto manual_contexto umbral 0.0 | 1 | 67 | 27 | 8 | 15 | 17 | 0.77 | 0.64 | 0.70 | 15/22 |
| A4u | etiquetas_en_contexto umbral 0.7 | 1 | 67 | 29 | 12 | 13 | 13 | 0.71 | 0.69 | 0.70 | 20/22 |
| A1u | es_config manual_contexto umbral 0.0 | 1 | 67 | 27 | 10 | 15 | 15 | 0.73 | 0.64 | 0.68 | 21/22 |
| A1u | es_config manual_contexto umbral 0.4 | 1 | 67 | 27 | 10 | 15 | 15 | 0.73 | 0.64 | 0.68 | 21/22 |
| A1u | en_defecto manual umbral 0.0 | 1 | 67 | 24 | 5 | 18 | 20 | 0.83 | 0.57 | 0.68 | 17/22 |
| A1u | es_config manual_contexto umbral 0.6 | 1 | 67 | 26 | 9 | 16 | 16 | 0.74 | 0.62 | 0.68 | 21/22 |
| A1u | es_defecto manual_contexto umbral 0.0 | 1 | 67 | 25 | 8 | 17 | 17 | 0.76 | 0.60 | 0.67 | 19/22 |
| A1u | es_defecto manual_contexto umbral 0.4 | 1 | 67 | 25 | 8 | 17 | 17 | 0.76 | 0.60 | 0.67 | 19/22 |
| A1u | en_defecto manual_contexto umbral 0.6 | 1 | 67 | 23 | 6 | 19 | 19 | 0.79 | 0.55 | 0.65 | 12/22 |
| A1u | en_defecto manual umbral 0.4 | 1 | 67 | 22 | 4 | 20 | 21 | 0.85 | 0.52 | 0.65 | 17/22 |
| A1u | es_defecto manual_contexto umbral 0.6 | 1 | 67 | 22 | 8 | 20 | 17 | 0.73 | 0.52 | 0.61 | 16/22 |
| A1u | es_config manual umbral 0.0 | 1 | 67 | 22 | 9 | 20 | 16 | 0.71 | 0.52 | 0.60 | 20/22 |
| A1u | es_config manual umbral 0.4 | 1 | 67 | 22 | 9 | 20 | 16 | 0.71 | 0.52 | 0.60 | 20/22 |
| A1u | en_defecto manual umbral 0.6 | 1 | 67 | 19 | 4 | 23 | 21 | 0.83 | 0.45 | 0.58 | 14/22 |
| A1u | es_defecto manual umbral 0.0 | 1 | 67 | 20 | 7 | 22 | 18 | 0.74 | 0.48 | 0.58 | 18/22 |
| A1u | es_defecto manual umbral 0.4 | 1 | 67 | 20 | 7 | 22 | 18 | 0.74 | 0.48 | 0.58 | 18/22 |
| A1u | es_config manual umbral 0.6 | 1 | 67 | 19 | 7 | 23 | 18 | 0.73 | 0.45 | 0.56 | 17/22 |
| A1u | es_defecto manual umbral 0.6 | 1 | 67 | 17 | 7 | 25 | 18 | 0.71 | 0.40 | 0.52 | 15/22 |
| A5u | es_ES | 1 | 67 | 16 | 5 | 26 | 20 | 0.76 | 0.38 | 0.51 | 11/22 |
| A5u | es_ES_directos | 1 | 67 | 14 | 5 | 28 | 20 | 0.74 | 0.33 | 0.46 | 10/22 |
| A5u | en_US | 1 | 67 | 0 | 0 | 42 | 25 | 0.00 | 0.00 | 0.00 | 0/22 |
| A5u | en_US_directos | 1 | 67 | 0 | 0 | 42 | 25 | 0.00 | 0.00 | 0.00 | 0/22 |
| A5u | fr_FR | 1 | 67 | 0 | 0 | 42 | 25 | 0.00 | 0.00 | 0.00 | 0/22 |
| A5u | fr_FR_directos | 1 | 67 | 0 | 0 | 42 | 25 | 0.00 | 0.00 | 0.00 | 0/22 |

## Columnas sensibles que se escaparon

Por prueba: configuraciones (variante × corrida) que no la marcaron / que la analizaron.

- Ninguna herramienta la detectó: ninguna
- consulta.cod_profesional: A1u 45/45, A4u 9/12, A5u 6/6, A6u 2/6
- receta.frecuencia: A1u 36/45, A4u 12/12, A5u 6/6, A6u 2/6
- paciente.sexo: A1u 45/45, A4u 3/12, A5u 5/6, A6u 2/6
- paciente.codigo_postal: A1u 33/45, A4u 9/12, A5u 4/6, A6u 2/6
- consulta.motivo: A1u 30/45, A4u 7/12, A5u 6/6, A6u 2/6
- receta.dosis: A1u 27/45, A4u 9/12, A5u 6/6
- paciente.cod_prestador: A1u 18/45, A2u 3/4, A4u 6/12, A5u 6/6, A6u 4/6
- profesional.id_profesional: A1u 21/45, A2u 1/4, A4u 6/12, A5u 6/6, A6u 2/6
- resultado_lab.valor: A1u 18/45, A4u 11/12, A5u 6/6
- contacto_emergencia.paciente_id: A1u 24/45, A4u 3/12, A5u 4/6, A6u 2/6
- paciente.id_paciente: A1u 21/45, A4u 3/12, A5u 4/6, A6u 2/6
- contacto_emergencia.parentesco: A1u 15/45, A4u 7/12, A5u 6/6
- contacto_emergencia.documento: A1u 21/45, A5u 6/6
- paciente.nro_afiliado: A1u 17/45, A4u 3/12, A5u 6/6
- profesional.nro_registro_msp: A1u 16/45, A4u 4/12, A5u 6/6
- paciente.cedula: A1u 18/45, A4u 1/12, A5u 6/6
- receta.medicamento: A1u 18/45, A5u 6/6
- paciente.estado_civil: A1u 12/45, A4u 4/12, A5u 6/6
- diagnostico.codigo_cie10: A1u 10/45, A4u 4/12, A5u 6/6
- resultado_lab.prueba: A1u 12/45, A4u 2/12, A5u 6/6
- consulta.paciente_id: A1u 15/45, A5u 4/6
- paciente.nacionalidad: A1u 12/45, A5u 6/6
- paciente.credencial_civica: A1u 9/45, A4u 2/12, A5u 6/6
- paciente.direccion: A1u 6/45, A5u 4/6
- contacto_emergencia.telefono: A1u 5/45, A5u 4/6
- paciente.telefono: A1u 5/45, A5u 4/6
- profesional.telefono: A1u 5/45, A5u 4/6
- consulta.fecha_hora: A5u 6/6
- consulta.observaciones: A5u 6/6
- paciente.departamento: A5u 6/6
- paciente.primer_apellido: A5u 6/6
- paciente.segundo_apellido: A5u 6/6
- receta.fecha_fin: A5u 6/6
- receta.fecha_inicio: A5u 6/6
- resultado_lab.fecha: A5u 6/6
- paciente.fecha_nacimiento: A5u 5/6
- contacto_emergencia.nombre_completo: A5u 4/6
- paciente.correo: A5u 4/6
- paciente.localidad: A5u 4/6
- paciente.nombre: A5u 4/6
- profesional.apellidos: A5u 4/6
- profesional.nombre: A5u 4/6

## Falsos positivos compartidos

No sensibles marcadas por más de una prueba (herramienta distinta).

- centro.departamento: A1u, A2u, A4u, A6u
- centro.direccion: A1u, A2u, A4u, A5u, A6u
- centro.id_centro: A1u, A4u, A6u
- centro.localidad: A1u, A2u, A4u, A5u, A6u
- centro.nombre: A1u, A2u, A4u, A5u, A6u
- centro.telefono: A1u, A2u, A4u, A5u, A6u
- cie10.codigo: A1u, A4u, A6u
- cie10.descripcion: A1u, A4u, A6u
- consulta.centro: A1u, A4u
- consulta.id_consulta: A1u, A4u, A6u
- contacto_emergencia.id_contacto: A1u, A2u, A4u
- diagnostico.consulta_id: A1u, A2u, A4u, A6u
- diagnostico.id_diagnostico: A1u, A4u, A6u
- diagnostico.principal: A1u, A6u
- prestador.cod_prestador: A1u, A4u, A6u
- prestador.nombre: A1u, A2u, A4u, A5u, A6u
- prestador.tipo: A1u, A4u
- profesional.especialidad: A1u, A4u, A6u
- receta.id_consulta: A1u, A2u, A4u, A6u
- receta.id_receta: A1u, A4u, A6u
- resultado_lab.codigo_prueba: A1u, A4u, A6u
- resultado_lab.consulta: A1u, A4u, A6u
- resultado_lab.id_resultado: A1u, A2u, A4u, A6u

FP de una sola prueba: profesional.id_centro (A4u)

Detalle en `deteccion_metricas.csv` (una fila por prueba + variante + corrida, con FN y FP) y `deteccion_por_columna.csv` (matriz columna × configuración).
