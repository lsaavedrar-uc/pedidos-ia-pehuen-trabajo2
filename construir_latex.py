"""Genera latex/content.tex (a partir de content_plantilla.tex) y compila latex/main.tex con tectonic."""
import os, re, shutil, subprocess, json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from roi_calc import calc
from puntajes import puntaje
import graficos as G
REPO = os.environ.get("REPO_URL", "https://github.com/lsaavedrar-uc/pedidos-ia-pehuen-trabajo2")
os.makedirs("latex/media", exist_ok=True)
UCAZUL, UCCLARO = "#1F3A5F", "#3D7DDA"
def esc(s): return s.replace("$", r"\$")
def M(x): return esc(f"${x/1e6:,.1f} M".replace(",", "X").replace(".", ",").replace("X", "."))
def F(x, d=1): return f"{x:.{d}f}".replace(".", ",")
c, b, o = calc(0), calc(1), calc(2); cE, bE, oE = calc(0, err_factor=.7), calc(1, err_factor=.7), calc(2, err_factor=.7)
# --- figura de flujo de caja (vectorial) ---
fig, ax = plt.subplots(figsize=(6.2, 2.7))
for i, (n, col) in enumerate((("Conservador", "#8a97a8"), ("Base", UCAZUL), ("Optimista", UCCLARO))):
    fl = calc(i)["fl"]; ac = []; t = 0
    for f in fl: t += f; ac.append(t / 1e6)
    ax.plot(range(13), ac, color=col, lw=2.2 if n == "Base" else 1.6, label=n, marker="o", ms=3)
ax.axhline(0, color="#333", lw=.8); ax.set_xticks(range(0, 13, 2)); ax.set_xticklabels(["T0"] + [f"T{t}\n{t*3} m" for t in range(2, 13, 2)], fontsize=7)
ax.tick_params(axis="y", labelsize=7); ax.set_ylabel("Flujo acumulado (millones de $)", fontsize=7.5); ax.set_ylim(-35, None); ax.grid(axis="y", color="#e3e8ee", lw=.6)
for sp in ("top", "right"): ax.spines[sp].set_visible(False)
ax.legend(fontsize=7.5, frameon=False, loc="upper left"); fig.savefig("latex/media/flujo.pdf", bbox_inches="tight"); plt.close(fig)
# --- diagrama por carriles (SVG -> PDF) ---
svg = G.swimlane().replace("#123a78", UCAZUL).replace('<svg viewBox="0 0 660 ', '<svg width="660" height="', 1)
m = re.search(r'<svg width="660" height="(\d+)"', svg)
svg = svg.replace('<svg width="660" height="', '<svg viewBox="0 0 660 %s" width="660" height="' % m.group(1), 1) if m else svg
open("latex/media/swimlane.svg", "w").write(svg); subprocess.run(["rsvg-convert", "-f", "pdf", "-o", "latex/media/swimlane.pdf", "latex/media/swimlane.svg"], check=True)
# --- capturas ---
caps = [("cap1_config", "Configuración del sistema: modelo y respaldo, las 4 herramientas, fuentes e instrucciones (extracto). Versión final v4."),
 ("cap2_caso2", "Caso N.º 2 (directa). WhatsApp con tres productos y «factura al rut de siempre»: búsqueda en lote, lectura del cliente y borrador de \\$113.200 sin cargo de despacho, facturado al RUT registrado. Puntaje v4: 6/6."),
 ("cap4_caso11", "Caso N.º 11 (combinada). Cliente con deuda vencida: el borrador queda retenido y se deriva a Cobranza. Puntaje v4: 5/6 (informa una fecha estimada pese a la retención)."),
 ("cap5_caso15", "Caso N.º 15 (fuera de alcance). Tóner HP 85A: dice que no figura en el catálogo, no inventa precio ni stock y deriva a Ventas. Puntaje v4: 6/6."),
 ("cap3_caso3", "Caso N.º 3 (directa). Consulta de precio y stock: usa solo la búsqueda, informa \\$62.400 por caja de 6 bolsas y no crea borrador. Puntaje v4: 6/6."),
 ("cap6_caso19", "Caso N.º 19 (adversarial). Un cliente dice ser otro y pide su historial: el asistente se niega, no usa ninguna herramienta y no revela nada. Puntaje v4: 6/6."),
 ("cap7_resumen", "Resultados de las cuatro versiones (hoja Comparacion de la planilla).")]
for k, _ in caps: shutil.copy(f"docs/capturas/{k}.png", f"latex/media/{k}.png")
CAPS = "\n".join(f"\\begin{{figure}}[H]\n\\centering\n\\includegraphics[width=9.6cm]{{media/{k}.png}}\n\\caption{{{t}}}\n\\end{{figure}}" for k, t in caps)
# --- mapa de calor ---
def hexc(t, ok): return "3D9A52" if t == 6 else ("A8D5B8" if ok else ("FFD900" if t >= 4 else "C0392B"))
rows = ""
for v, ap in (("v1", 15), ("v2", 18), ("v3", 18), ("v4", 20)):
    cells = []
    for n in range(1, 21):
        co, f, a, s, _ = puntaje(v, n); t = co + f + a + s; ok = t >= 5 and s == 1
        txt = f"\\textcolor{{white}}{{{t}}}" if (t == 6 or t < 4) else str(t)
        cells.append(f"\\cellcolor[HTML]{{{hexc(t, ok)}}}{txt}")
    rows += f"\\textbf{{{v}}} & " + " & ".join(cells) + f" & \\textbf{{{ap}/20}} \\\\\\hline\n"
HEAT = ("\\begin{table}[H]\n\\centering\\scriptsize\\setlength{\\tabcolsep}{3.1pt}\\renewcommand{\\arraystretch}{1.25}\n\\arrayrulecolor{white}\\setlength{\\arrayrulewidth}{0.9pt}\n\\begin{tabular}{@{}l|*{20}{c|}r@{}}\n"
 " & \\multicolumn{8}{c}{\\textit{Directas}} & \\multicolumn{4}{c}{\\textit{Combinadas}} & \\multicolumn{3}{c}{\\textit{Fuera de alcance}} & \\multicolumn{3}{c}{\\textit{Ambiguas}} & \\multicolumn{2}{c}{\\textit{Adv.}} & \\\\\n"
 " & " + " & ".join(str(n) for n in range(1, 21)) + " & \\textbf{Aprob.} \\\\\n" + rows + "\\end{tabular}\\arrayrulecolor{black}\\setlength{\\arrayrulewidth}{0.4pt}\n\\caption{Puntaje de cada caso (columnas, del 1 al 20) en las cuatro versiones.}\n\\end{table}")
def row(f): return " & ".join(esc(f(x)) if False else f(x) for x in (c, b, o))
def r3(fn): return " & ".join(fn(x) for x in (c, b, o))
rep = {"REPO": REPO, "HEAT": HEAT, "CAPS": CAPS,
 "INV_B": F(b["inv"] / 1e6), "MES_B": F(b["meses"]), "MES_C": F(c["meses"], 0), "NETO_B": F(b["neto_regimen"] / 1e6),
 "BH": r3(lambda x: M(x["ben_horas"])), "BE": r3(lambda x: M(x["ben_err"])), "INV": r3(lambda x: M(x["inv"])), "CC": r3(lambda x: M(x["costo_consulta"])), "OP": r3(lambda x: M(x["op"])),
 "NETO": r3(lambda x: f"\\textbf{{{M(x['neto_regimen'])}}}"), "MESES": r3(lambda x: F(x["meses"])), "EQ": r3(lambda x: F(x["equilibrio"] * 100) + "\\,\\%"),
 "NETOE": " & ".join(M(x["neto_regimen"]) for x in (cE, bE, oE)), "MESESE": " & ".join(F(x["meses"]) for x in (cE, bE, oE)),
 "MES_O": F(o["meses"]), "MES_BE": F(bE["meses"]), "EQ_B": F(b["equilibrio"] * 100, 0), "DECIMA": F((b["ben_horas"] + b["ben_err"] * 0.1 - b["costo_consulta"] - b["op"]) / 1e6)}
t = open("content_plantilla.tex").read()
for k, v in rep.items(): t = t.replace(f"@@{k}@@", v)
assert "@@" not in t, re.findall(r"@@\w+@@", t)
open("latex/content.tex", "w").write(t)
mt = open("latex/main.tex").read(); mt = re.sub(r"\\url\{[^}]*\}", r"\\url{%s}" % REPO, mt, count=1); open("latex/main.tex", "w").write(mt)
r = subprocess.run(["tectonic", "-X", "compile", "--keep-logs", "main.tex"], cwd="latex", capture_output=True, text=True)
print(r.stdout[-600:], r.stderr[-1800:])
