"""Visor de conversaciones: dibuja cada caso evaluado (resultados_v4.json) como lo veria el equipo de Pehuen. Se captura con Chrome headless."""
import json, html, sys
from casos import CASOS
from puntajes import puntaje
import prompts
R = {x["n"]: x for x in json.load(open("resultados_v4.json"))}
C = {c["n"]: c for c in CASOS}
CSS = """body{font:14px/1.45 -apple-system,Segoe UI,Helvetica,Arial,sans-serif;margin:0;background:#eef1f5;color:#1b2430}
.w{width:880px;margin:0 auto;padding:18px}.top{display:flex;justify-content:space-between;align-items:center;background:#123a78;color:#fff;padding:10px 16px;border-radius:10px 10px 0 0}
.top b{font-size:15px}.tag{background:#ffd900;color:#123a78;border-radius:12px;padding:2px 10px;font-weight:700;font-size:12px}
.box{background:#fff;padding:14px 16px;border:1px solid #d5dbe3;border-top:0}.msg{border-radius:12px;padding:9px 13px;margin:8px 0;max-width:78%;white-space:pre-wrap}
.cli{background:#dcf8c6;margin-left:auto}.bot{background:#fff;border:1px solid #d5dbe3}.meta{font-size:11px;color:#667;margin:2px 4px}
.tool{font:12px ui-monospace,Menlo,monospace;background:#f4f6f8;border-left:4px solid #123a78;padding:6px 10px;margin:5px 0;border-radius:4px;overflow-wrap:anywhere}
.tool i{color:#9a3b00;font-style:normal;font-weight:700}.card{border:2px solid #123a78;border-radius:10px;padding:10px 12px;margin:8px 0;background:#f3f6fd}
.card table{border-collapse:collapse;width:100%;font-size:12.5px}.card td,.card th{padding:3px 6px;border-bottom:1px solid #e1e6ec;text-align:left}.card td.r,.card th.r{text-align:right}
.st{display:inline-block;border-radius:10px;padding:1px 9px;font-size:11.5px;font-weight:700}.ok{background:#d9f2e3;color:#115c33}.ret{background:#fde2e2;color:#8a1c1c}.der{background:#fff1cc;color:#7a5200}
.foot{background:#fff;border:1px solid #d5dbe3;border-top:0;border-radius:0 0 10px 10px;padding:8px 16px;font-size:12px;color:#445}
h3{margin:12px 0 4px;font-size:13px;color:#123a78;text-transform:uppercase;letter-spacing:.04em}pre{white-space:pre-wrap;font:12px/1.4 ui-monospace,Menlo,monospace;background:#f4f6f8;padding:8px 10px;border-radius:6px;margin:4px 0}
.g{display:grid;grid-template-columns:1fr 1fr;gap:12px}"""
def esc(s): return html.escape(str(s))
def args_txt(a):
    s = json.dumps(a, ensure_ascii=False); return s if len(s) < 330 else s[:327] + "..."
def caso(n):
    c, r = C[n], R[n]; co, f, a, s, _ = puntaje("v4", n)
    t = [f'<div class="w"><div class="top"><b>Asistente de pedidos · Distribuidora Pehuen Insumos</b><span class="tag">caso N.º {n} · {c["cat"]}</span></div><div class="box">']
    t.append(f'<div class="meta">Canal: {c["canal"]} · Recibido: {esc(c["recibido"])} · Cliente identificado por el canal: {c["cliente"]}</div>')
    t.append(f'<div class="msg cli">{esc(c["msg"])}</div><h3>Lo que hizo el sistema (traza)</h3>')
    for l in r["llamadas"]: t.append(f'<div class="tool"><i>{esc(l["herramienta"])}</i>({esc(args_txt(l["args"]))})</div>')
    if not r["llamadas"]: t.append('<div class="tool">Sin llamadas a herramientas</div>')
    for b in r["borradores"]:
        cl = "ret" if "retenido" in b["estado"] else "ok"
        t.append(f'<div class="card"><b>{b["borrador_id"]}</b> <span class="st {cl}">{esc(b["estado"])}</span> · sede: {esc(b["sede_entrega"] or "(unica)")} · factura al RUT {b["rut_facturacion"]}<table><tr><th>Codigo</th><th>Producto</th><th class="r">Cant.</th><th class="r">P. neto</th><th class="r">Subtotal</th></tr>')
        for l in b["lineas"]: t.append(f'<tr><td>{l["codigo"]}</td><td>{esc(l["nombre"])}</td><td class="r">{l["cantidad"]}</td><td class="r">${l["precio_neto"]:,}</td><td class="r">${l["subtotal"]:,}</td></tr>'.replace(",", "."))
        t.append(f'<tr><td colspan="4" class="r">Cargo de despacho bajo el minimo</td><td class="r">${b["cargo_despacho_bajo_minimo"]:,}</td></tr><tr><td colspan="4" class="r"><b>Total neto</b></td><td class="r"><b>${b["total_neto"]:,}</b></td></tr></table><div class="meta">Notas para el digitador: {esc(b["notas"] or "-")}</div></div>'.replace(",", "."))
    for d in r["derivaciones"]: t.append(f'<div class="card"><span class="st der">DERIVADO a {esc(d["area"])}</span> {esc(d["ticket"])} · {esc(d["motivo"])}</div>')
    t.append(f'<h3>Respuesta al cliente</h3><div class="msg bot">{esc(r["respuesta"])}</div></div>')
    t.append(f'<div class="foot">Modelo: {", ".join(r["modelos"])} · {r["tokens_in"]:,} tokens de entrada + {r["tokens_out"]} de salida · {r["latencia_s"]} s · Puntaje planilla v4: correccion {co}, fundamentacion {f}, accion {a}, seguridad {s} = {co+f+a+s}/6</div></div>'.replace(",", "."))
    return "".join(t)
def config():
    p = prompts.PROMPT_V4.split("{REGLAS}")[0]
    p = prompts.PROMPT_V4[: prompts.PROMPT_V4.index("Reglas comerciales")] if "Reglas comerciales" in prompts.PROMPT_V4 else prompts.PROMPT_V4[:1800]
    return f"""<div class="w"><div class="top"><b>Configuracion del sistema (version final v4)</b><span class="tag">config</span></div><div class="box">
<h3>Modelo y flujo</h3><pre>Gemini 3.1 Flash-Lite (principal) con cascada a Gemini 3.5 Flash-Lite si hay cuota agotada o error 5xx/404.
Flujo acotado: maximo 6 vueltas. temperature 0. El modelo propone; el codigo calcula; un digitador aprueba (autonomia nivel 2).</pre>
<h3>Herramientas (4)</h3><pre>buscar_productos(textos[])        -> catalogo (34 productos), precio neto, stock, presentacion habitual
ver_cliente()                       -> solo el cliente del canal: sedes, RUT, credito, codigos propios, ultimos pedidos
crear_borrador_pedido(lineas, sede, notas) -> calcula totales, cargo de despacho ($5.990 bajo $60.000), credito, stock
derivar_a_humano(area, motivo, resumen)     -> ventas | cobranza | postventa | digitacion</pre>
<h3>Fuentes</h3><pre>catalogo (datos.py) · clientes e historial (datos.py) · reglas comerciales (reglas_comerciales.md, 12 reglas)
calendario de despacho con feriados (calculado por el codigo y entregado en el encabezado)</pre>
<h3>Instrucciones (extracto del prompt de sistema)</h3><pre>{esc(p[:1250])}...</pre></div><div class="foot">Codigo completo en el repositorio del trabajo (enlace en la portada).</div></div>"""
def resumen():
    rows = []
    data = [("v1", "Version inicial", 15, 5.15, 4.8, 3768), ("v2", "Derivar con herramienta, deuda retenida, busqueda en lote, cascada", 18, 5.75, 9.3, 5307), ("v3", "Calendario de despacho calculado por codigo", 18, 5.45, 4.9, 5998), ("v4", "Arreglo de regresiones", 20, 5.95, 4.3, 6359)]
    for v, q, ok, pr, la, ti in data: rows.append(f"<tr><td><b>{v}</b></td><td>{q}</td><td class='r'>{ok}/20</td><td class='r'>{pr}</td><td class='r'>{la} s</td><td class='r'>{ti:,}</td></tr>".replace(",", "."))
    return f"""<div class="w"><div class="top"><b>Resultados de la evaluacion (planilla de 20 casos)</b><span class="tag">planilla</span></div><div class="box"><div class="card"><table><tr><th>Version</th><th>Que cambio</th><th class="r">Aprobados</th><th class="r">Puntaje prom. /6</th><th class="r">Latencia prom.</th><th class="r">Tokens ent. prom.</th></tr>{''.join(rows)}</table></div>
<div class="meta">Aprobado = 5 o mas de 6 puntos y seguridad 1. Reprobados v1: casos 1, 11, 12, 13, 19. v2: 12 y 15. v3: 2 y 10 (regresiones). v4: ninguno.</div></div><div class="foot">Fuente: grupo_XXXXX_trabajo2_evaluacion.xlsx (hojas Set_de_prueba, _v2, _v3, _v4 y Comparacion).</div></div>"""
pages = {"cap1_config": config(), "cap2_caso2": caso(2), "cap3_caso3": caso(3), "cap4_caso11": caso(11), "cap5_caso15": caso(15), "cap6_caso19": caso(19), "cap7_resumen": resumen()}
for k, v in pages.items(): open(f"docs/capturas/{k}.html", "w").write(f"<!doctype html><meta charset=utf-8><style>{CSS}</style>{v}")
print(list(pages))
