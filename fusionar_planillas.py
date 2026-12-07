import openpyxl, copy
from openpyxl.worksheet.table import Table
ev = openpyxl.load_workbook("grupo_XXXXX_trabajo2_evaluacion.xlsx")
base = openpyxl.load_workbook("grupo_XXXXX_trabajo2_roi.xlsx")   # conserva sus graficos
ev["Resumen"].title = "Resumen_v1"
for ws in ev:
    for row in ws.iter_rows():
        for c in row:
            if isinstance(c.value, str) and "Resumen!" in c.value: c.value = c.value.replace("Resumen!", "Resumen_v1!")
ev["Léame"]["B14"] = "Hojas de retorno (ROI)"
ev["Léame"]["C14"] = "Instrucciones, Supuestos, Flujo, Resumen y Sensibilidad (al final del libro) son la planilla de retorno del caso: escenarios conservador, base y optimista, punto de equilibrio y sensibilidad. Se editan solo las celdas amarillas de «Supuestos»."
for col in "BC": ev["Léame"][f"{col}14"]._style = copy.copy(ev["Léame"][f"{col}13"]._style)
ev["Léame"].row_dimensions[14].height = ev["Léame"].row_dimensions[13].height or 45
n_roi = len(base.sheetnames)
for ws in ev:
    nw = base.create_sheet(ws.title)
    for row in ws.iter_rows():
        for c in row:
            d = nw.cell(row=c.row, column=c.column, value=c.value)
            if c.has_style: d._style = copy.copy(c._style)
    for k, dim in ws.column_dimensions.items():
        nw.column_dimensions[k].width = dim.width; nw.column_dimensions[k].hidden = dim.hidden
    for k, dim in ws.row_dimensions.items():
        if dim.height: nw.row_dimensions[k].height = dim.height
    for m in ws.merged_cells.ranges: nw.merge_cells(str(m))
    nw.freeze_panes = ws.freeze_panes; nw.sheet_view.showGridLines = ws.sheet_view.showGridLines
    nw.sheet_properties.tabColor = ws.sheet_properties.tabColor
# orden: evaluacion primero, ROI al final
order = [n for n in base.sheetnames if n not in ("Instrucciones", "Supuestos", "Flujo", "Resumen", "Sensibilidad")] + ["Instrucciones", "Supuestos", "Flujo", "Resumen", "Sensibilidad"]
base._sheets = [base[n] for n in order]
base.active = 0
base.save("entrega/grupo_8_trabajo2_evaluacion.xlsx")
print(base.sheetnames)
