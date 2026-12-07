# A5e: anon.detect sobre el esquema de clinica_es

- Corrida: 2026-12-05 18:51
- PostgreSQL Anonymizer 3.3.2 sobre PostgreSQL 18.6 (Debian 18.6-1.pgdg13+2) (contenedor `salud-anon`, imagen `sha256:379c4c88a598…`)
- Diccionario `en_US`: 78 nombres de columna
- Referencia: `pruebas/espanol/_bases/verdad/es/verdad_columnas.csv`; 69 columnas
- Columnas detectadas: 0; tiempo de `anon.detect`: 0.43 s

| Columna | Categoría | Directo |
|---|---|---|


# A5e: anon.detect sobre el esquema de clinica_es

- Corrida: 2026-12-05 18:51
- PostgreSQL Anonymizer 3.3.2 sobre PostgreSQL 18.6 (Debian 18.6-1.pgdg13+2) (contenedor `salud-anon`, imagen `sha256:379c4c88a598…`)
- Diccionario `fr_FR`: 94 nombres de columna
- Referencia: `pruebas/espanol/_bases/verdad/es/verdad_columnas.csv`; 69 columnas
- Columnas detectadas: 0; tiempo de `anon.detect`: 0.38 s

| Columna | Categoría | Directo |
|---|---|---|


# A5e: anon.detect sobre el esquema de clinica_es

- Corrida: 2026-12-05 18:51
- PostgreSQL Anonymizer 3.3.2 sobre PostgreSQL 18.6 (Debian 18.6-1.pgdg13+2) (contenedor `salud-anon`, imagen `sha256:379c4c88a598…`)
- Diccionario `es_ES`: 61 nombres de columna
- Referencia: `pruebas/espanol/_bases/verdad/es/verdad_columnas.csv`; 69 columnas
- Columnas detectadas: 22; tiempo de `anon.detect`: 0.37 s

| Columna | Categoría | Directo |
|---|---|---|
| centro.direccion | street_address | sí |
| centro.localidad | city | sí |
| centro.nombre | firstname | sí |
| centro.telefono | phone_number | sí |
| consulta.paciente_id | medical_record_id | sí |
| contacto_emergencia.nombre_completo | name | sí |
| contacto_emergencia.paciente_id | medical_record_id | sí |
| contacto_emergencia.telefono | phone_number | sí |
| paciente.codigo_postal | zipcode | sí |
| paciente.correo | email | sí |
| paciente.direccion | street_address | sí |
| paciente.fecha_nacimiento | birth_date | no |
| paciente.id_paciente | medical_record_id | sí |
| paciente.localidad | city | sí |
| paciente.nombre | firstname | sí |
| paciente.nss | social_security_id | sí |
| paciente.sexo | gender | no |
| paciente.telefono | phone_number | sí |
| prestador.nombre | firstname | sí |
| profesional.apellidos | name | sí |
| profesional.nombre | firstname | sí |
| profesional.telefono | phone_number | sí |
