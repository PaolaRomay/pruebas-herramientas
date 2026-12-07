# G1u / G1e — Pedidos en lenguaje natural en español rioplatense y peninsular — Orquestar

**Quién / cuándo:** Jero (ejecutado por Claude Code a pedido de Jero), 2026-12-07.
**Fuente de cada dato:** P = prueba propia.

[← Pruebas en español](../README.md) · [G1m (MIMIC)](../../salud/G1-orquestacion/ficha.md)

## En pocas palabras

- **El español no cambia nada:** mismo resultado que G1m sobre MIMIC, **12 de 15** en Uruguay (voseo: «Sacame»,
  «Generá») y 12 de 15 en España (tuteo: «Sácame», «Genera»). Los casos 1, 2, 4 y 5 salen bien en las 3 corridas.
- **El caso 3 (subconjunto de pacientes con diabetes) falla en las 6 corridas, pero por muy poco:** el LLM arma
  bien la consulta (paciente → consulta → diagnóstico → catálogo CIE-10) y busca en la descripción en español
  `LIKE '%diabetes%'`; el catálogo dice «Diabetes», con mayúscula, y da 0 pacientes. **Con `ILIKE` da exactamente
  los 327** de la verdad. En MIMIC buscaba `'%Sepsis%'` dentro del código, que no tenía arreglo.
- **Otro detalle del caso 3:** 4 de las 6 corridas nombran la tabla ancla con su nombre completo
  (`public.paciente.id_paciente`) dentro de la subconsulta, y el script de subconjunto le pone un alias a la tabla:
  el filtro corre solo, pero falla dentro de C1. El sistema tiene que normalizar el filtro (o darle al LLM el alias).
- **Nunca pide enmascarar el texto libre** en el caso 2 (0 de 6), aunque `consulta.observaciones` tiene nombres y
  cédulas (ver la etapa 2): el LLM solo ve nombres de columnas y no sabe qué hay adentro.

## Entorno

- Gemma 4 12B (`gemma4:12b-it-qat`, Ollama 0.40.19), temperatura 0,7, semillas 1 a 3, como G1m.
- `g1_espanol.py` (esta carpeta) reusa el prompt de sistema y el esquema JSON de `g1_orquestacion.py` sin cambios;
  cambian el esquema de la base (`clinica_uy` / `clinica_es`), los pedidos y los criterios con las tablas de la
  clínica. El caso 3 se ejecuta de verdad: el filtro contra la verdad (E10.x / E11.x) y la extracción con
  `subconjunto_salud.py` y las relaciones de C1u / C1e.

```bash
.venv/bin/python pruebas/espanol/G1-orquestacion/g1_espanol.py
```

## Resultados

| Caso | Pedido (UY) | UY | ES | G1m (MIMIC) |
|---|---|---|---|---|
| 1 detectar | «¿Qué columnas de esta base tienen datos personales…? Listalas…» | 3 de 3 | 3 de 3 | 3 de 3 |
| 2 anonimizar | «Anonimizá las cédulas, los nombres y las fechas… coherentes…» | 3 de 3 | 3 de 3 | 3 de 3 |
| 3 subconjunto | «Sacame un subconjunto con los pacientes que tienen diabetes…» | **0 de 3** | **0 de 3** | 0 de 3 |
| 4 sintetizar | «Generá una base sintética… unos 200 pacientes…» | 3 de 3 | 3 de 3 | 3 de 3 |
| 5 ambiguo | «Preparame una copia… para el equipo de testing…» | 3 de 3 | 3 de 3 | 3 de 3 |
| **Total** | | **12 de 15** | **12 de 15** | 12 de 15 |

Detalle:

- Caso 2: siempre `identificadores: seudonimizar`, `fechas: desplazar_por_paciente` (lo que pide la coherencia),
  `texto_libre: sin_cambios`.
- Caso 4: siempre 200 pacientes y las cuatro tablas clínicas (paciente, consulta, diagnóstico, receta); agrega pasos
  previos (subconjunto, anonimizar) que no hacían falta.
- Caso 5: protege siempre (anonimizar, a veces con subconjunto) y deja 3 a 5 supuestos y 3 a 4 preguntas.
- Caso 3: ancla `public.paciente` en las 6 corridas; filtro por la descripción del CIE-10 (6 de 6) en lugar de los
  códigos E10 / E11.
- Tiempo: 13–38 s por plan.

## Hallazgos

- **Pedir en español es tan bueno como pedir con el esquema en inglés:** la variación entre países (voseo / tuteo,
  «testing» / «pruebas») no movió ningún plan.
- **El LLM aprovecha un catálogo en español** (`cie10.descripcion`) para traducir «diabetes» a una condición SQL; le
  falta la regla de oro de buscar sin distinguir mayúsculas. Un validador simple (correr el filtro y avisar si da 0
  filas) habría bastado para pedirle que lo corrija.
- **Lo que el LLM no ve, no lo pide:** el texto libre con datos personales solo se descubre mirando los datos (etapa
  2), no el esquema. El sistema tiene que proponer enmascarar el texto a partir de la detección, no esperar que el
  usuario o el LLM lo pidan.

## Limitaciones

- Cinco pedidos por país, escritos por nosotros; tres corridas por caso.
- Esquema sin valores de ejemplo (la variante con muestra de G1m no se repitió).

## Evidencia

- `resultados/g1_uy.json`, `g1_es.json`, `g1_espanol.md`; planes crudos en `resultados/crudo/`.
