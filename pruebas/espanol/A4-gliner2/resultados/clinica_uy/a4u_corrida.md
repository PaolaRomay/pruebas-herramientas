# A4u: GLiNER2-PII sobre clinica_uy

- Corrida: 2026-12-05 18:57
- Equipo: arm64, macOS 26.6.2, Python 3.11.16, dispositivo `mps`
- gliner2 2.1.0, transformers 5.22.2, torch 2.14.1; modelo `fastino/gliner2-privacy-filter-PII-multi`
- Referencia: `pruebas/espanol/_bases/verdad/uy/verdad_columnas.csv`; columnas con valores: 67 de 67
- Parámetros: 100 valores por columna, marcar con ≥50%, umbrales 0.3,0.5,0.7, semilla `a1`, lote 32
- Etiquetas `etiquetas_en`: person name, date, location, street address, national identity document number, social security number, health insurance member number, phone number, email address, identification number, medical condition, medication, medical procedure, lab test, gender, nationality, marital status, health insurance
- Etiquetas `etiquetas_es`: nombre de persona, fecha, lugar, dirección, número de documento de identidad, número de seguridad social, número de afiliado al seguro de salud, número de teléfono, correo electrónico, número de identificación, enfermedad o diagnóstico, medicamento, procedimiento médico, análisis de laboratorio, sexo, nacionalidad, estado civil, prestador o seguro de salud
- Tiempos: muestreo 1 s, etiquetas_en 66 s, etiquetas_en_contexto 72 s, etiquetas_es 110 s, etiquetas_es_contexto 93 s
