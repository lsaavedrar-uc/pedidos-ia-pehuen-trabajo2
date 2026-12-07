import openpyxl, json
SRC = "/Users/luciano/Downloads/Plantilla de retorno (ROI) de una iniciativa de IA.xlsx"
wb = openpyxl.load_workbook(SRC); ws = wb["Supuestos"]
ws["B3"] = "Distribuidora Pehuen Insumos (caso ficticio, Anexo B). Cifras de volumen y error del enunciado; costos y porcentajes de mejora son supuestos de planificacion, a reemplazar con cotizaciones y la linea base real."
ws["C6"] = "Asistente de ingreso de pedidos con IA (flujo con herramientas y aprobacion del digitador)"
# columnas: D conservador, E base, F optimista
S = {  # fila: (cons, base, opt, nota)
 10: (0, 0, 0, "Sin licencias por usuario: el modelo se paga por uso (fila 13)."),
 11: (14000000, 10000000, 9000000, "Desarrollo del flujo, panel de revision y pruebas. Supuesto de planificacion."),
 12: (12000000, 9000000, 8000000, "Integracion con el ERP (catalogo, clientes, credito, borradores) y con correo y WhatsApp. Supuesto."),
 13: (20, 10, 5, "CLP por consulta. Medido en el prototipo: 2,5 CLP con el modelo mas caro de la cascada; se usa 4x en base por pedidos reales de 8 lineas, PDF y reintentos."),
 14: (8000, 8000, 8000, "7.700 pedidos/mes x 90% por correo y WhatsApp + reconsultas (~15%)."),
 15: (1400000, 1000000, 800000, "Hosting, monitoreo y soporte ($700.000/mes) + 40 h de supervision y calidad ($300.000)."),
 16: (4000000, 3000000, 2500000, "Capacitacion de 5 digitadores y acompanamiento del piloto de 6 semanas."),
 18: (231, 385, 539, "770 h/mes de digitacion (35 h x 22 dias) x 30% / 50% / 70% de reduccion de tiempo."),
 19: (7500, 7500, 7500, "Costo empresa por hora de digitador (supuesto)."),
 20: (1232, 1848, 2156, "2.464 errores/mes (4% de 61.600 lineas) con error final de 2,0% / 1,0% / 0,5%."),
 21: (12000, 12000, 12000, "Dato del enunciado: $12.000 por error (redespacho, nota de credito, atencion)."),
 22: (0, 0, 0, "No se cuenta el beneficio de despachar al dia siguiente hasta las 18:00 (sin dato). Upside no incluido."),
 23: (0.25, 0.25, 0.25, "No aplica: ingresos incrementales en 0."),
 25: (0.5, 0.7, 0.85, "Proporcion de pedidos que pasan por el asistente al terminar la rampa."),
 26: (6, 4, 3, "Trimestres para llegar a la adopcion maxima."),
 27: (0.12, 0.12, 0.12, "Tasa de descuento anual (la del ejemplo del curso)."),
}
for r, (a, b, c, n) in S.items():
    ws[f"D{r}"], ws[f"E{r}"], ws[f"F{r}"], ws[f"G{r}"] = a, b, c, n
wb.save("grupo_XXXXX_trabajo2_roi.xlsx")

# --- espejo en Python para citar cifras (misma logica que la hoja Flujo) ---
def esc(i):
    g = lambda r: S[r][i]
    ad = [0] + [min(1, t / max(1, g(26))) * g(25) for t in range(1, 13)]
    inv = g(11) + g(12) + g(16)
    flujo = []
    for t in range(13):
        ben = (g(18) * g(19) + g(20) * g(21) + g(22) * g(23)) * 3 * ad[t]
        cost = (0 if t == 0 else (g(10) + g(15)) * 3) + g(13) * g(14) * 3 * ad[t] + (inv if t == 0 else 0)
        flujo.append(ben - cost)
    return flujo, g, ad
def van(fl, tasa): return sum(f / (1 + tasa) ** (t / 4) for t, f in enumerate(fl))
for i, nom in enumerate(("conservador", "base", "optimista")):
    fl, g, ad = esc(i); acum = 0; pb = None
    for t, f in enumerate(fl):
        prev = acum; acum += f
        if t > 0 and acum >= 0 and prev < 0 and pb is None: pb = t
    full = g(18) * g(19) + g(20) * g(21)
    print(nom, "inversion", g(11) + g(12) + g(16), "VAN 3a", round(van(fl, g(27))), "payback trim", pb, "flujo neto trim T12", round(fl[12]), "beneficio mensual 100%", full,
          "neto mensual a adopcion max", round(full * g(25) - g(15) - g(13) * g(14) * g(25)), "neto 100%", round(full - g(15) - g(13) * g(14)),
          "equilibrio adopcion", round(g(15) / (full - g(13) * g(14)), 4), "beneficio total 3a", round(sum(f for f in fl)))
    # sensibilidad: -30% en beneficios
    S2 = {k: list(v) for k, v in S.items()}
    for r in (18, 20): S2[r][i] = S[r][i] * 0.7
    import copy
    keep = S; S = S2; fl2, _, _ = esc(i); S = keep
    print("   VAN con beneficios -30%:", round(van(fl2, g(27))))
