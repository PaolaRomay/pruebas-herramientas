"""Paso 3a · Columnas sensibles: LLM local con la política del país + Presidio como confirmación (A6, «cascada»).

- LLM (A2 `a2b`): una consulta por tabla con el esquema y 5 valores por columna; política del país (A2u / A2e) para
  uy / es, la de salud (Ley 18.331 + HIPAA, A2m / A2s) para en. Temperatura 0, semilla 1.
- Presidio (A1, presidio-structured `most_common`, umbral 0): configuración española con cédula y teléfonos de UY y
  ES (A1u / A1e) o la de inglés por defecto.
- Cascada: decide el LLM; Presidio solo agrega columnas en las que reconoce un formato fuerte (documento con control,
  SSN, correo, teléfono, tarjeta, IP).
Las funciones (muestra, pregunta, políticas, motores) son las de los scripts de las pruebas, sin cambios.
Salida: detecciones.csv (sin valores) y deteccion.json.
"""
import json
import time

from . import comun

FUERTES = {"US_SSN", "EMAIL_ADDRESS", "PHONE_NUMBER", "CREDIT_CARD", "IP_ADDRESS", "UY_CEDULA", "ES_NIF", "ES_NIE"}
NORMAL = {"UY_CEDULA": "DOCUMENTO_IDENTIDAD", "ES_NIF": "DOCUMENTO_IDENTIDAD", "ES_NIE": "DOCUMENTO_IDENTIDAD"}
NO_TEXTO = {"bytea"}


def llm(ctx, esquema, params, crudo):
    a2es = comun.modulo("pruebas/espanol/A2-llm-local/a2_llm_es.py")
    a2 = a2es.a2s
    pais = ctx.perfil["pais"]
    if pais in ("uy", "es"):
        politica, entidades = a2es.POLITICAS_PAIS[f"clinica_{pais}"] + "\n" + a2es.COMUN, a2es.ENTIDADES_PAIS
    else:
        politica, entidades = a2.POLITICA, a2.ENTIDADES
    a2.ENTIDADES = entidades   # esquema_json usa la lista del módulo
    modelo = params.get("modelo", "gemma4:12b-it-qat")
    out, avisos, tiempos = {}, [], []
    with comun.motor(ctx.perfil["db"]).connect() as conn:
        for t, info in esquema["tablas"].items():
            esq, tabla = t.split(".")
            cols = [c["nombre"] for c in info["columnas"]]
            lineas = []
            for c in info["columnas"]:
                vs = [] if c["udt"] in NO_TEXTO else a2.muestra(conn, esq, tabla, c["nombre"], 5, "a2")
                lineas.append(f"- {c['nombre']} ({c['tipo']}): " + (" | ".join(vs) if vs else "(sin valores)"))
            prompt = f"{politica}\n\nTabla: {tabla}\nColumnas:\n" + "\n".join(lineas)
            t0 = time.time()
            r = a2.preguntar(modelo, prompt, a2.esquema_json(cols), {"temperature": 0, "seed": 1, "num_ctx": 8192})
            tiempos.append(time.time() - t0)
            (crudo / f"llm_{t}.json").write_text(r["message"]["content"], encoding="utf-8")
            try:
                resp = {x["columna"]: x for x in json.loads(r["message"]["content"])["columnas"]}
            except (json.JSONDecodeError, KeyError):
                resp = {}
            faltan = [c for c in cols if c not in resp]
            if faltan:
                avisos.append(f"LLM: {t} sin respuesta para {len(faltan)} columnas")
            for c in cols:
                x = resp.get(c, {})
                out[(t, c)] = (bool(x.get("sensible", False)), x.get("entidad", "") if x.get("sensible") else "")
            print(f"  [llm] {t}: {len(cols)} columnas, {tiempos[-1]:.0f} s", flush=True)
    return out, avisos, sum(tiempos)


def presidio(ctx, esquema):
    from presidio_analyzer import AnalyzerEngine
    from presidio_structured import PandasAnalysisBuilder
    a1es = comun.modulo("pruebas/espanol/A1-presidio/a1_presidio_es.py")
    es = ctx.perfil["pais"] in ("uy", "es")
    an = a1es.motor("es_config") if es else AnalyzerEngine()
    b = PandasAnalysisBuilder(analyzer=an, analyzer_score_threshold=0.0)
    out, avisos = {}, []
    t0 = time.time()
    with comun.motor(ctx.perfil["db"]).connect() as conn:
        for t, info in esquema["tablas"].items():
            esq, tabla = t.split(".")
            cols = [c["nombre"] for c in info["columnas"] if c["udt"] not in NO_TEXTO]
            df = a1es.a1s.muestra_tabla(conn, esq, tabla, cols, 100, "a1")
            try:
                mapa = b.generate_analysis(df, n=100, language="es" if es else "en",
                                           selection_strategy="most_common").entity_mapping if len(df) else {}
            except Exception as e:
                avisos.append(f"Presidio: {t}: {type(e).__name__}")
                mapa = {}
            for c in cols:
                out[(t, c)] = mapa.get(c, "")
    return out, avisos, time.time() - t0


def ejecutar(ctx, params):
    esquema = comun.leer_json(ctx.ruta("esquema.json"))
    crudo = ctx.grandes / "deteccion_crudo"
    crudo.mkdir(parents=True, exist_ok=True)
    m_llm, av1, t_llm = llm(ctx, esquema, params.get("llm", {}), crudo)
    m_pre, av2, t_pre = presidio(ctx, esquema)
    filas = []
    for t, info in esquema["tablas"].items():
        for c in info["columnas"]:
            k = (t, c["nombre"])
            ml, el = m_llm.get(k, (False, ""))
            ep = m_pre.get(k, "")
            fuerte = ep in FUERTES
            marcada = ml or fuerte
            ent = el if ml else (NORMAL.get(ep, ep) if fuerte else "")
            filas.append({"tabla": t, "columna": c["nombre"], "tipo": c["tipo"], "marcada_llm": ml, "entidad_llm": el,
                          "entidad_presidio": ep, "agregada_por_presidio": fuerte and not ml, "marcada": marcada,
                          "entidad": ent})
    comun.escribir_csv(ctx.ruta("detecciones.csv"), filas, list(filas[0]))
    res = {"columnas": len(filas), "marcadas": sum(f["marcada"] for f in filas),
           "marcadas_por_el_llm": sum(f["marcada_llm"] for f in filas),
           "agregadas_por_presidio": sum(f["agregada_por_presidio"] for f in filas),
           "segundos_llm": round(t_llm, 1), "segundos_presidio": round(t_pre, 1), "avisos": av1 + av2}
    comun.escribir_json(ctx.ruta("deteccion.json"), res)
    return res
