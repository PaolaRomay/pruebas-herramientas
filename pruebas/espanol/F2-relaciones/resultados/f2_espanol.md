# F2u / F2e: relaciones no declaradas en las bases en español (generado por f2_espanol.py)

## clinica_uy

| Variante | Propuestas | Declaradas | No declaradas | Fuera de la verdad | Precisión |
|---|---|---|---|---|---|
| SchemaSpy (implícitas) | 1 | 0 de 4 | 1 de 6 | 0 | 1.0 |
| Metanome + clave | 72 | 4 de 4 | 6 de 6 | 62 | 0.14 |
| Metanome + nombre | 3 | 2 de 4 | 1 de 6 | 0 | 1.0 |
| Metanome + nombre_tabla | 3 | 2 de 4 | 1 de 6 | 0 | 1.0 |
| Metanome + ampliado | 3 | 2 de 4 | 1 de 6 | 0 | 1.0 |
| Metanome + clave + espanol | 10 | 4 de 4 | 6 de 6 | 0 | 1.0 |
| Metanome + clave + (ampliado o espanol) | 10 | 4 de 4 | 6 de 6 | 0 | 1.0 |

Metanome sin filtro: 104 dependencias de inclusión. Tiempos (s): {'exportar': 1.2, 'binder_con_docker': 4.4, 'perfilar_y_filtrar': 0.1}.

- SchemaSpy (implícitas): faltan consulta.centro -> centro.id_centro, consulta.cod_profesional -> profesional.id_profesional, consulta.paciente_id -> paciente.id_paciente, diagnostico.codigo_cie10 -> cie10.codigo, resultado_lab.consulta -> consulta.id_consulta
- Metanome + nombre: faltan consulta.centro -> centro.id_centro, consulta.cod_profesional -> profesional.id_profesional, consulta.paciente_id -> paciente.id_paciente, diagnostico.codigo_cie10 -> cie10.codigo, resultado_lab.consulta -> consulta.id_consulta
- Metanome + nombre_tabla: faltan consulta.centro -> centro.id_centro, consulta.cod_profesional -> profesional.id_profesional, consulta.paciente_id -> paciente.id_paciente, diagnostico.codigo_cie10 -> cie10.codigo, resultado_lab.consulta -> consulta.id_consulta
- Metanome + ampliado: faltan consulta.centro -> centro.id_centro, consulta.cod_profesional -> profesional.id_profesional, consulta.paciente_id -> paciente.id_paciente, diagnostico.codigo_cie10 -> cie10.codigo, resultado_lab.consulta -> consulta.id_consulta

## clinica_es

| Variante | Propuestas | Declaradas | No declaradas | Fuera de la verdad | Precisión |
|---|---|---|---|---|---|
| SchemaSpy (implícitas) | 1 | 0 de 4 | 1 de 6 | 0 | 1.0 |
| Metanome + clave | 72 | 4 de 4 | 6 de 6 | 62 | 0.14 |
| Metanome + nombre | 3 | 2 de 4 | 1 de 6 | 0 | 1.0 |
| Metanome + nombre_tabla | 3 | 2 de 4 | 1 de 6 | 0 | 1.0 |
| Metanome + ampliado | 3 | 2 de 4 | 1 de 6 | 0 | 1.0 |
| Metanome + clave + espanol | 10 | 4 de 4 | 6 de 6 | 0 | 1.0 |
| Metanome + clave + (ampliado o espanol) | 10 | 4 de 4 | 6 de 6 | 0 | 1.0 |

Metanome sin filtro: 105 dependencias de inclusión. Tiempos (s): {'exportar': 2.0, 'binder_con_docker': 3.5, 'perfilar_y_filtrar': 0.1}.

- SchemaSpy (implícitas): faltan consulta.centro -> centro.id_centro, consulta.cod_profesional -> profesional.id_profesional, consulta.paciente_id -> paciente.id_paciente, diagnostico.codigo_cie10 -> cie10.codigo, resultado_lab.consulta -> consulta.id_consulta
- Metanome + nombre: faltan consulta.centro -> centro.id_centro, consulta.cod_profesional -> profesional.id_profesional, consulta.paciente_id -> paciente.id_paciente, diagnostico.codigo_cie10 -> cie10.codigo, resultado_lab.consulta -> consulta.id_consulta
- Metanome + nombre_tabla: faltan consulta.centro -> centro.id_centro, consulta.cod_profesional -> profesional.id_profesional, consulta.paciente_id -> paciente.id_paciente, diagnostico.codigo_cie10 -> cie10.codigo, resultado_lab.consulta -> consulta.id_consulta
- Metanome + ampliado: faltan consulta.centro -> centro.id_centro, consulta.cod_profesional -> profesional.id_profesional, consulta.paciente_id -> paciente.id_paciente, diagnostico.codigo_cie10 -> cie10.codigo, resultado_lab.consulta -> consulta.id_consulta

