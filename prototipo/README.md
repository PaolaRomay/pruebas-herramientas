# Prototipo de punta a punta

Encadena las herramientas elegidas en las pruebas como las ejecutaría el sistema: la salida de cada paso es la
entrada del siguiente, casi sin intervención, con el punto de revisión humana marcado. Sirve para:

- ver si las herramientas que funcionan solas siguen funcionando **juntas** (formatos, órdenes, supuestos);
- comparar flujos (cambiar una herramienta o el orden) sobre las mismas bases y con la misma vara;
- poner en la misma tabla «herramienta sola» (las fichas de `pruebas/`) y «herramienta dentro del flujo».

No reescribe las herramientas: cada paso llama a los scripts de las pruebas (sin modificarlos) y agrega solo lo que
falta para encadenarlos, sobre todo **generar las reglas de anonimización a partir de lo que se detectó** (en las
pruebas por herramienta se escribían a mano a partir de la verdad).

## Estructura

```
prototipo/
  ejecutar.py        corre un flujo sobre una base y deja el manifiesto
  comparar.py        tabla de todas las corridas → resultados.md
  bases.yaml         perfiles de base: qué base, qué ley, entidad principal, muestra; y dónde está la verdad
  pasos/             un módulo por paso, todos con la misma interfaz: ejecutar(contexto, parámetros) -> métricas
    esquema.py         catálogo de PostgreSQL
    relaciones.py      Metanome + filtros de nombre (F2)
    deteccion.py       LLM local + Presidio en cascada (A2, A1, A6)
    texto_libre.py     GLiNER2 sobre las columnas de texto largo (etapa 2 en español)
    revision.py        revisión humana simulada + medición contra la verdad
    subconjunto.py     script propio de subconjunto (C1)
    anonimizar.py      PostgreSQL Anonymizer con reglas generadas (B1) · flujo.sql: funciones nuevas
    sintetizar.py      MOSTLY AI (D2) + posproceso con las funciones del país · mostly_sintetizar.py (../.venv)
    corregir.py        hace cumplir las reglas de negocio declaradas sobre una salida sintética
    generalizar.py     ARX: k-anonimato del registro por paciente (B3) · ArxGeneralizar.java
    validar.py         E3 + F1 con bloqueo
  flujos/
    f01-recomendado/
      flujo.yaml       pasos y parámetros
      ficha.md         por qué este orden, resultados y hallazgos
      resultados/<base>/   manifiesto.json y la salida de cada paso (sin valores de filas)
      salidas_grandes/     fuera del repo
```

## Cómo se corre

```bash
.venv/bin/python prototipo/ejecutar.py f01-recomendado --base clinica_uy
.venv/bin/python prototipo/ejecutar.py f01-recomendado --base mimic --desde subconjunto   # retomar
.venv/bin/python prototipo/comparar.py
```

Requiere los contenedores `pagila-db` (55432) y `salud-anon` (55434), Ollama con `gemma4:12b-it-qat`, Docker para
Metanome y ARX, y el `.venv` del repo.

## Cómo se agrega un flujo

Copiar `flujos/f01-recomendado/` con otro nombre, cambiar `flujo.yaml` (otro paso, otros parámetros, otro orden) y,
si hace falta una herramienta nueva, agregar su módulo en `pasos/` con la misma interfaz. Con `reutiliza` (ver
`flujos/f05-arx/flujo.yaml`) se copian las salidas de los primeros pasos de otro flujo, para que la comparación
cambie solo lo que se quiere comparar.

## Flujos

| Flujo | Qué es | Estado |
|---|---|---|
| [f01-recomendado](flujos/f01-recomendado/ficha.md) | Metanome → LLM + Presidio + GLiNER2 → revisión → subconjunto → PostgreSQL Anonymizer → E3 + F1 | Hecho |
| [f02-sintesis](flujos/f02-sintesis/ficha.md) | f01 sintetizando con MOSTLY AI (+ funciones del país) en lugar de anonimizar | Hecho |
| [f02b-sintesis-corregida](flujos/f02b-sintesis-corregida/ficha.md) | f02 + corrección por las reglas de negocio declaradas | Hecho |
| [f02c-reglas-descubiertas](flujos/f02c-reglas-descubiertas/ficha.md) | f02 con reglas descubiertas (perfilado + LLM → verificar → aprobar), restricciones de MOSTLY AI y corrector genérico | Hecho |
| [f02d-reglas-condicionales](flujos/f02d-reglas-condicionales/ficha.md) | f02c + buscador de reglas condicionales aproximadas (las 7 reglas descubiertas); experimentos f02cx / f02dx sobre la misma síntesis | Hecho |
| f03 | Solo Presidio en la detección | Pendiente |
| f04 | Anonimizar antes de extraer | Pendiente |
| [f05-arx](flujos/f05-arx/ficha.md) | f01 + ARX generaliza los cuasi-identificadores (k = 5) antes de validar | Hecho |
| f06 | Arranca de un pedido en lenguaje natural (G1) | Pendiente |

Resultados de todas las corridas: [resultados.md](resultados.md).
