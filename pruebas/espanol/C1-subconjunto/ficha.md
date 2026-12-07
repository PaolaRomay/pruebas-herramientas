# C1u / C1e — Subconjunto de las bases en español con las relaciones de Metanome — Extraer un subconjunto

**Quién / cuándo:** Jero (ejecutado por Claude Code a pedido de Jero), 2026-12-06.
**Fuente de cada dato:** P = prueba propia.

[← Pruebas en español](../README.md) · [F2u / F2e (relaciones)](../F2-relaciones/ficha.md) ·
[C1-flujo (MIMIC y Synthea)](../../salud/C1-flujo-metanome/ficha.md) · [Bases](../_bases/clinica.md)

## En pocas palabras

- **Pregunta:** el flujo «Metanome → filtro → subconjunto» de C1-flujo, ¿funciona con una base en español?
- **Con las relaciones del catálogo o del filtro ampliado, el subconjunto sale íntegro pero casi vacío:** tiene los
  162 pacientes y nada de su historia clínica (273–283 filas en lugar de 3 167–3 499). Como
  `consulta.paciente_id` no está declarada, el script nunca llega de un paciente a sus consultas, ni de ahí a
  diagnósticos, recetas y resultados. **No hay ninguna FK rota, así que un control de integridad no lo detecta.**
- **Con el filtro `espanol`, el subconjunto es idéntico, tabla por tabla, al armado con la verdad** (0 filas rotas,
  0 de más, 0 de menos).
- **Sin filtro de nombre («padre único», 72 relaciones con 62 falsas) se lleva la base entera:** las relaciones
  falsas entre ids autoincrementales (`centro.id_centro ⊆ paciente.id_paciente`…) arrastran a los 2 000 pacientes,
  **incluidos los 410 de control** que debían quedar afuera para E3. Es un problema de privacidad, no solo de tamaño.
- **Para el sistema:** después de extraer hay que medir **completitud** (cuántas filas por paciente, comparado con el
  origen), no solo integridad; y tope o alerta si el subconjunto crece mucho más que la fracción pedida.

## Entorno

- `subconjunto_salud.py` de C1m / C1s **sin cambios** (cierre por relaciones en rondas, FK recreadas en el destino,
  pacientes de control separados con el mismo hash que en MIMIC y Synthea).
- `c1_espanol.py` (esta carpeta): escribe un CSV de relaciones y una configuración por variante, corre el script y
  evalúa contra la verdad del generador.
- 10 % de los pacientes (`hashtext('c1' || id_paciente) % 10 = 0`, sin los de control); **ninguna tabla se copia
  entera** (`cie10`, `prestador` y `centro` también tienen que llegar por relaciones).

```bash
.venv/bin/python pruebas/espanol/C1-subconjunto/c1_espanol.py            # corre las 10 extracciones y evalúa
.venv/bin/python pruebas/espanol/C1-subconjunto/c1_espanol.py --solo-evaluar
```

### Variantes (relaciones no declaradas que se le pasan al script, además de las 4 FK del catálogo)

| Variante | Relaciones | De dónde |
|---|---|---|
| `catalogo` | 0 | solo el catálogo |
| `ampliado` | 1 | Metanome + padre único + filtro ampliado de F2s |
| `espanol` | 6 | Metanome + padre único + filtro `espanol` de F2u / F2e |
| `padre_unico` | 68 | Metanome + padre único, sin filtro de nombre |
| `verdad` | 6 | las no declaradas de la verdad (referencia) |

## Resultados

Filas de menos / de más: diferencia, tabla por tabla, con el subconjunto de referencia (`verdad`).

| Base | Variante | Pacientes | Filas | Filas rotas | Filas de menos / de más | Control adentro | s |
|---|---|---|---|---|---|---|---|
| UY | catalogo | 162 | 273 | 162 (`cod_prestador`) | **2 894** / 0 | 0 | 0,8 |
| UY | ampliado | 162 | 283 | 0 | **2 884** / 0 | 0 | 0,5 |
| UY | **espanol** | 162 | **3 167** | **0** | **0 / 0** | 0 | 0,6 |
| UY | padre_unico | **2 000** | 37 686 | 0 | 0 / **34 519** | **410** | 2,0 |
| UY | verdad | 162 | 3 167 | 0 | — | 0 | 0,5 |
| ES | catalogo | 162 | 276 | 162 (`cod_prestador`) | **3 223** / 0 | 0 | 0,5 |
| ES | ampliado | 162 | 283 | 0 | **3 216** / 0 | 0 | 0,4 |
| ES | **espanol** | 162 | **3 499** | **0** | **0 / 0** | 0 | 0,5 |
| ES | padre_unico | **2 000** | 37 963 | 0 | 0 / **34 464** | **410** | 2,0 |
| ES | verdad | 162 | 3 499 | 0 | — | 0 | 0,4 |

En `catalogo` y `ampliado` faltan todas las consultas (686–750), diagnósticos (895–957), recetas, resultados de
laboratorio, profesionales y centros de los pacientes elegidos. La única fila rota de `catalogo` es
`paciente.cod_prestador` (el prestador no llega); el ampliado la recupera porque se llama igual que la PK.

## Hallazgos

- **Una relación no declarada en el lugar equivocado deja afuera media base sin romper nada.** En MIMIC y Synthea
  (C1-flujo) faltar relaciones dejaba filas rotas, que se ven; acá la relación que falta es la que va del paciente a
  sus consultas, y el cierre simplemente no entra a esa rama. La integridad referencial del destino es perfecta y el
  subconjunto no sirve para nada.
- **Relaciones de más también son peligrosas:** con las propuestas sin filtrar, el subconjunto deja de ser un
  subconjunto. Que entren los pacientes de control rompe la evaluación de privacidad de E3 (que supone que esos
  pacientes no se vieron).
- **El filtro de nombre decide el resultado:** con el mismo Metanome, el subconjunto va de inútil (ampliado) a
  perfecto (espanol). Junto con F2u / F2e: el sistema tiene que mostrarle al usuario las relaciones propuestas y el
  tamaño esperado del subconjunto antes de extraer.
- **Escala:** < 1 s por extracción (bases de ~38 000 filas); con 68 relaciones, 2 s.

## Limitaciones

- El filtro `espanol` se escribió conociendo los nombres de estas bases (ver F2u / F2e): el resultado perfecto es
  optimista.
- Bases chicas y generadas por nosotros; una sola semilla (10 %).

## Evidencia

- `configs/*.json`, `relaciones/<base>/relaciones_<variante>.csv`, `resultados/<base>_<variante>/manifiesto.json` y
  `conteos.csv` (de `subconjunto_salud.py`), `resultados/evaluacion.json` y `.md`.
- Las bases destino (`clinica_uy_c1_<variante>`, `clinica_es_c1_<variante>`) quedan en `pagila-db`.
