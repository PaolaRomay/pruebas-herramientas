# A1e: Presidio sobre clinica_es

- Corrida: 2026-12-05 19:07
- Equipo: arm64, macOS 26.6.2, Python 3.11.16
- presidio-analyzer 2.2.364, presidio-structured 0.0.8, spaCy 3.8.16, en_core_web_lg 3.8.0, es_core_news_lg 3.8.0
- Referencia: `pruebas/espanol/_bases/verdad/es/verdad_columnas.csv`; columnas con valores: 69 de 69
- Configuraciones: en_defecto,es_defecto,es_config
- Parámetros: 200 valores por columna (manual), 100 filas por tabla (structured), marcar con ≥50%, umbrales 0,0.4,0.6, semilla `a1`
- Tiempos: muestreo 0 s, en_defecto manual 8 s, en_defecto manual_contexto 11 s, en_defecto structured 137 s, es_defecto manual 10 s, es_defecto manual_contexto 12 s, es_defecto structured 113 s, es_config manual 8 s, es_config manual_contexto 11 s, es_config structured 255 s
