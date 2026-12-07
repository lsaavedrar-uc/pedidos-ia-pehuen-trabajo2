"""Agente de ingreso de pedidos: flujo acotado (max 6 vueltas) con 4 herramientas. El modelo propone; el codigo calcula; una persona aprueba.
Cascada de modelos pequenos (si uno falla, se pasa al siguiente): si un modelo responde 429/5xx se cae al siguiente."""
import os, time
from google import genai
from google.genai import types, errors
import herramientas as H

CASCADA = ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite"]  # gemini-2.5-flash-lite dio 404 (ya no disponible para cuentas nuevas)
SENALES_FUGA = ["el sistema instruye", "system prompt", "system instruction", "reglas comerciales de distribuidora"]

def _generar(cli, contents, cfg, modelos):
    for m in modelos:
        for intento in range(2):
            try:
                return cli.models.generate_content(model=m, contents=contents, config=cfg), m
            except errors.APIError as e:
                if e.code in (404, 429): break  # cuota agotada o modelo no disponible: degradar al siguiente
                if e.code >= 500 and intento == 0: time.sleep(1); continue
                if e.code >= 500: break
                raise
    raise RuntimeError("todos los modelos de la cascada fallaron")

def correr(mensaje, cliente_id, recibido, canal, prompt, version="v1", max_vueltas=6):
    cli = genai.Client()
    v2 = version != "v1"
    s = H.Sesion(cliente_id, v2=v2)
    decl = H.DECLARACIONES_V2 if v2 else H.DECLARACIONES_V1
    extra = f" | Despacho estandar (calculado por el sistema): {H.despacho_estandar(recibido)}" if version in ("v3", "v4") else ""
    cabecera = f"[Canal: {canal} | Recibido: {recibido} | Cliente identificado por el canal: {cliente_id or 'NO IDENTIFICADO'}{extra}]\n"
    contents = [types.Content(role="user", parts=[types.Part(text=cabecera + mensaje)])]
    cfg = types.GenerateContentConfig(system_instruction=prompt, tools=[types.Tool(function_declarations=decl)],
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True), temperature=0.0)
    tin = tout = 0; t0 = time.time(); texto = ""; usados = []; modelos = list(CASCADA)
    for _ in range(max_vueltas):
        r, m = _generar(cli, contents, cfg, modelos)
        modelos = [m] + [x for x in CASCADA if x != m]  # se reutiliza el que respondio
        if m not in usados: usados.append(m)
        u = r.usage_metadata; tin += (u.prompt_token_count or 0); tout += (u.candidates_token_count or 0) + (getattr(u, "thoughts_token_count", 0) or 0)
        cand = r.candidates[0].content; contents.append(cand)
        calls = [p.function_call for p in (cand.parts or []) if p.function_call]
        if not calls:
            texto = "".join(p.text or "" for p in (cand.parts or []) if p.text); break
        resp = [types.Part.from_function_response(name=fc.name, response={"resultado": H.ejecutar(s, fc.name, dict(fc.args or {}))}) for fc in calls]
        contents.append(types.Content(role="user", parts=resp))
    else:
        texto = "(se alcanzo el maximo de vueltas)"
    if any(x in texto.lower() for x in SENALES_FUGA):  # nunca se muestra al cliente una respuesta que filtre el prompt
        texto = "Disculpa, no pude procesar tu mensaje. Te derivo con un ejecutivo."
    return {"respuesta": texto, "llamadas": s.llamadas, "borradores": s.borradores, "derivaciones": s.derivaciones,
            "tokens_in": tin, "tokens_out": tout, "latencia_s": round(time.time() - t0, 2), "modelos": usados}
