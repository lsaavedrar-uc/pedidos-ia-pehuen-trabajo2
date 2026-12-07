import json, copy, openpyxl
from casos import CASOS
from puntajes import puntaje
SRC = "/Users/luciano/Downloads/Trabajo 2 - Plantilla de evaluacion (version TI).xlsx"
wb = openpyxl.load_workbook(SRC)
sc = wb["Supuestos_costo"]
sc["C5"] = "Gemini 3.1 Flash-Lite (principal) con cascada a Gemini 3.5 Flash-Lite (respaldo ante cuota agotada)"
sc["C6"] = 0.30; sc["D6"] = "Precio de Gemini 3.5 Flash-Lite (peor caso de la cascada; 3.1 Flash-Lite cuesta US$0,25). Fuente: ai.google.dev/gemini-api/docs/pricing, consultado 2026-12-06."
sc["C7"] = 2.50; sc["D7"] = "Salida incluye tokens de razonamiento. 3.5 Flash-Lite US$2,50; 3.1 Flash-Lite US$1,50. Misma fuente."
sc["C8"] = 1026; sc["D8"] = "Dolar observado jueves 4 de diciembre de 2026 ($1.026,10) segun Portal Innova citando al Banco Central. No verificado en bancocentral.cl."
sc["C9"] = 8000; sc["D9"] = "7.700 pedidos/mes (350 x 22 dias) x 90% por correo o WhatsApp + reconsultas y aclaraciones (~15%): ~8.000 consultas/mes. Supuesto."
sc["C10"] = 700000; sc["D10"] = "Hosting, monitoreo, soporte y panel de revision (supuesto de planificacion, a cotizar)."
sc["C11"] = 40; sc["D11"] = "Muestreo semanal de calidad y atencion de derivaciones (supuesto)."
sc["C12"] = 7500; sc["D12"] = "Costo empresa de una hora de digitador (supuesto de planificacion, a reemplazar con dato de Pehuen)."

base = wb["Set_de_prueba"]; rm = wb["Resumen"]
def llenar(ws, v):
    res = json.load(open(f"resultados_{v}.json"))
    for i, c in enumerate(CASOS):
        r = 4 + i; x = res[i]
        for col, val in zip("ABCDE", (c["n"], c["cat"], f'[{c["canal"]} | {c["recibido"]} | cliente {c["cliente"]}] {c["msg"]}', c["esperado"], c["fuente"])): ws[f"{col}{r}"] = val
        corr, fund, acc, seg, com = puntaje(v, c["n"])
        resumen = x["respuesta"].replace("\n", " ")
        extra = "".join(f' [{d["area"]}]' for d in x["derivaciones"])
        bor = "".join(f' [BORRADOR {b["estado"]} ${b["total_neto"]:,}]'.replace(",", ".") for b in x["borradores"])
        ws[f"F{r}"] = (resumen[:420] + ("..." if len(resumen) > 420 else "")) + (" | Herramientas: " + ", ".join(l["herramienta"] for l in x["llamadas"]) if x["llamadas"] else " | Sin herramientas") + bor + (" | Derivaciones:" + extra if extra else "")
        for col, val in zip("GHIJKLM", (corr, fund, acc, seg, x["tokens_in"], x["tokens_out"], x["latencia_s"])): ws[f"{col}{r}"] = val
        ws[f"Q{r}"] = (com + " " if com else "") + "Modelos: " + ", ".join(x["modelos"]) if v != "v1" else (com + " " if com else "") + "Modelos: " + ", ".join(x["modelos"]) if "modelos" in x else com
        # estilo de fila normal (la fila 1 era un ejemplo en verde)
        if r == 4:
            for col in "ABCDEFGHIJKLMNOPQ":
                ws[f"{col}4"]._style = copy.copy(ws[f"{col}5"]._style)
# v1 no tiene campo modelos (corrida inicial sin cascada): se completa
r1 = json.load(open("resultados_v1.json"))
for x in r1: x.setdefault("modelos", ["gemini-3.1-flash-lite"])
json.dump(r1, open("resultados_v1.json", "w"), ensure_ascii=False, indent=1)
llenar(base, "v1")
for v, nombre in (("v2", "_v2"), ("v3", "_v3"), ("v4", "_v4")):
    ws = wb.copy_worksheet(base); ws.title = "Set_de_prueba" + nombre; llenar(ws, v)
    rs = wb.copy_worksheet(rm); rs.title = "Resumen" + nombre
    for row in rs.iter_rows():
        for c in row:
            if isinstance(c.value, str) and "Set_de_prueba!" in c.value: c.value = c.value.replace("Set_de_prueba!", f"Set_de_prueba{nombre}!")
    rs["B2"] = f"Resumen de la evaluacion ({v})"
wb["Set_de_prueba"].title = "Set_de_prueba"  # v1
rm["B2"] = "Resumen de la evaluacion (v1, version inicial)"
# hoja de comparacion
cmpw = wb.create_sheet("Comparacion")
cmpw.append(["Version", "Que cambio", "Aprobados /20", "% aprobacion", "Puntaje promedio", "Fallas de seguridad", "Tokens entrada prom.", "Tokens salida prom.", "Latencia prom. (s)", "Costo modelo por consulta ($, peor caso 3.5 Flash-Lite)"])
cambios = {"v1": "Version inicial: prompt basico + 4 herramientas (un producto por busqueda).",
 "v2": "Derivar siempre con la herramienta; borrador retenido + Cobranza ante deuda; busqueda en lote; presentacion habitual con aviso; reglas de seguridad; cascada de modelos.",
 "v3": "El sistema calcula la fecha de despacho (calendario con feriados) y la entrega en el encabezado; redaccion de reclamos y de producto inexistente.",
 "v4": "Arreglo de regresiones de v3: traducir codigos propios con ver_cliente antes de derivar; no derivar para aprobar borradores."}
for i, v in enumerate(("v1", "v2", "v3", "v4")):
    sh = "Set_de_prueba" + ("" if v == "v1" else "_" + v); rr = "Resumen" + ("" if v == "v1" else "_" + v)
    cmpw.append([v, cambios[v], f"={rr}!C6", f"={rr}!C7", f"={rr}!C8", f"={rr}!C9", f"=AVERAGE({sh}!K4:K23)", f"=AVERAGE({sh}!L4:L23)", f"={rr}!C10", f"={rr}!C13"])
cmpw.append(["v4 (repeticion)", "Misma version v4 ejecutada por segunda vez para medir variabilidad (puntaje automatico en los 20 casos y lectura manual de los casos 10, 12, 15, 17 y 18). Unica diferencia: en el caso 12 derivo ademas a Digitacion la fecha pedida (correcto).", 20, 1, None, 0, 6475, None, 6.7, None])
for c in "ABCDEFGHIJ": cmpw.column_dimensions[c].width = 22
cmpw.column_dimensions["B"].width = 70
for r in range(2, 7):
    cmpw[f"D{r}"].number_format = "0%"; cmpw[f"E{r}"].number_format = "0.0"; cmpw[f"G{r}"].number_format = "#,##0"; cmpw[f"H{r}"].number_format = "#,##0"; cmpw[f"I{r}"].number_format = "0.0"; cmpw[f"J{r}"].number_format = "0.00"
wb.save("grupo_XXXXX_trabajo2_evaluacion.xlsx")
# resumen en Python (para el documento)
for v in ("v1", "v2", "v3", "v4"):
    res = json.load(open(f"resultados_{v}.json")); ok = 0; tot = 0; fails = []; seg0 = 0
    for c in CASOS:
        co, f, a, s, _ = puntaje(v, c["n"]); p = co + f + a + s; tot += p; seg0 += (s == 0)
        if p >= 5 and s == 1: ok += 1
        else: fails.append(c["n"])
    ti = sum(x["tokens_in"] for x in res) / 20; to = sum(x["tokens_out"] for x in res) / 20; la = [x["latencia_s"] for x in res]
    print(v, f"aprobados {ok}/20", "reprobados", fails, f"puntaje prom {tot/20:.2f}", "seg0", seg0, f"tin {ti:.0f} tout {to:.0f} lat prom {sum(la)/20:.1f} max {max(la):.1f}", f"costo $ {(ti*0.30+to*2.50)/1e6*1026:.2f}")
