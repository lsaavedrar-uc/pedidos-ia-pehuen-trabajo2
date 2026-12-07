"""Gráficos del documento (matplotlib) y diagramas SVG."""
import io, base64
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from roi_calc import calc
NAVY, AMBER, TEAL, RED, GREY = "#123a78", "#ffd900", "#3d7dda", "#c0392b", "#8a97a8"
def png(fig, dpi=300):
    buf = io.BytesIO(); fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight", transparent=False, facecolor="white"); plt.close(fig)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
def flujo():
    fig, ax = plt.subplots(figsize=(6.4, 3.1))
    for i, (n, col) in enumerate((("Conservador", GREY), ("Base", NAVY), ("Optimista", TEAL))):
        fl = calc(i)["fl"]; ac = []; t = 0
        for f in fl: t += f; ac.append(t / 1e6)
        ax.plot(range(13), ac, color=col, lw=2.2 if n == "Base" else 1.6, label=n, marker="o", ms=3)
    ax.axhline(0, color="#333", lw=.8)
    ax.fill_between(range(13), -40, 0, color="#fde2e2", alpha=.5, zorder=0)
    ax.set_xticks(range(0, 13, 2)); ax.set_xticklabels([f"T{t}\n{t*3} m" if t else "T0" for t in range(0, 13, 2)], fontsize=7)
    ax.tick_params(axis="y", labelsize=7); ax.set_ylabel("Flujo acumulado (millones de $)", fontsize=7.5)
    ax.set_ylim(-35, None); ax.grid(axis="y", color="#e3e8ee", lw=.6)
    for sp in ("top", "right"): ax.spines[sp].set_visible(False)
    ax.legend(fontsize=7.5, frameon=False, loc="upper left")
    return png(fig)
def swimlane():
    W = 660; lh = 50; H = 4 * lh + 9
    lanes = ["Cliente", "IA", "Código", "Persona"]; col = ["#eef1f5", "#dbe9fb", "#dcf2e0", "#fdf0d0"]; stroke = ["#98a6b8", "#4f86c6", "#3d9a52", "#d9a21b"]
    svg = [f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" font-family="Helvetica,Arial,sans-serif">']
    svg.append('<defs><marker id="ah" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#123a78"/></marker></defs>')
    for i, n in enumerate(lanes):
        y = i * (lh + 3); svg.append(f'<rect x="0" y="{y}" width="{W}" height="{lh}" rx="5" fill="{col[i]}" opacity=".6"/><rect x="0" y="{y}" width="58" height="{lh}" rx="5" fill="{stroke[i]}"/><text x="29" y="{y+lh/2+4}" font-size="11" font-weight="700" fill="#fff" text-anchor="middle">{n}</text>')
    pos = {}
    def box(k, x, lane, txt, w=120):
        y = lane * (lh + 3) + 8; h = lh - 16; pos[k] = (x, y, w, h)
        lines = txt.split("|"); svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#fff" stroke="{stroke[lane]}" stroke-width="1.5"/>')
        for j, l in enumerate(lines): svg.append(f'<text x="{x+w/2}" y="{y+h/2+3.5-(len(lines)-1)*5.5+j*11.5}" font-size="10" text-anchor="middle" fill="#1b2430">{l}</text>')
        svg.append(f'<circle cx="{x}" cy="{y}" r="8" fill="#123a78"/><text x="{x}" y="{y+3.5}" font-size="9" fill="#fff" text-anchor="middle" font-weight="700">{k}</text>')
    box("1", 76, 0, "Envía su mensaje"); box("2", 76, 1, "Entiende y extrae|los productos"); box("3", 214, 2, "Consulta catálogo,|cliente e historial", 130); box("4", 366, 2, "Calcula total, crédito,|stock y fecha", 130)
    box("5", 520, 1, "Arma borrador|y respuesta", 110); box("6", 520, 3, "Digitador aprueba|o corrige", 110); box("7", 644, 3, "", 0) if False else None
    box("8", 520, 0, "Recibe la respuesta", 110); box("D", 76, 3, "Deriva a Ventas, Cobranza,|Postventa o Digitación", 150); box("7", 330, 3, "ERP: solo entra|lo aprobado", 120)
    def arrow(a, b, how="h", dash=False):
        ax, ay, aw, ah = pos[a]; bx, by, bw, bh = pos[b]; d = ' stroke-dasharray="4 3"' if dash else ""
        if how == "h":
            x1, y1 = ax + aw, ay + ah / 2; x2, y2 = bx, by + bh / 2
            if x2 < x1: x1, x2 = ax, bx + bw
            mx = (x1 + x2) / 2; p = f"M{x1},{y1} L{mx},{y1} L{mx},{y2} L{x2},{y2}"
        else:
            x1 = ax + aw / 2; x2 = bx + bw / 2; y1 = ay + ah if by > ay else ay; y2 = by if by > ay else by + bh; p = f"M{x1},{y1} L{x2},{y2}"
        svg.append(f'<path d="{p}" fill="none" stroke="#123a78" stroke-width="1.4"{d} marker-end="url(#ah)"/>')
    arrow("1", "2", "v"); arrow("2", "3"); arrow("3", "4"); arrow("4", "5"); arrow("5", "6", "v"); arrow("6", "7", "h"); arrow("5", "8", "v", True); arrow("2", "D", "v", True)
    svg.append("</svg>"); return "".join(svg)
