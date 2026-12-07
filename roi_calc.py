import copy
S = {10:(0,0,0),11:(14e6,10e6,9e6),12:(12e6,9e6,8e6),13:(20,10,5),14:(8000,8000,8000),15:(1.4e6,1e6,8e5),16:(4e6,3e6,2.5e6),
     18:(231,385,539),19:(7500,)*3,20:(1232,1848,2156),21:(12000,)*3,25:(.5,.7,.85),26:(6,4,3),27:(.12,)*3}
def calc(i, S=S, adopt_factor=1.0, err_factor=1.0, hr_factor=1.0):
    g = lambda r: S[r][i]
    amax = g(25) * adopt_factor
    ad = [0] + [min(1, t / max(1, g(26))) * amax for t in range(1, 13)]
    inv = g(11) + g(12) + g(16)
    ben_m = g(18) * hr_factor * g(19) + g(20) * err_factor * g(21)
    fl = []
    for t in range(13):
        b = ben_m * 3 * ad[t]; c = (0 if t == 0 else g(15) * 3) + g(13) * g(14) * 3 * ad[t] + (inv if t == 0 else 0)
        fl.append(b - c)
    van = sum(f / (1 + g(27)) ** (t / 4) for t, f in enumerate(fl))
    # payback en meses (interpolando dentro del trimestre)
    acum = 0; meses = None
    for t, f in enumerate(fl):
        if t > 0 and acum < 0 and acum + f >= 0 and meses is None: meses = (t - 1) * 3 + (-acum) / f * 3
        acum += f
    y1 = sum(fl[:5])  # T0..T4 (inversion + primer anio con rampa)
    reg = {"ben_horas": g(18)*hr_factor*g(19)*12*amax, "ben_err": g(20)*err_factor*g(21)*12*amax, "costo_consulta": g(13)*g(14)*12*amax, "op": g(15)*12, "inv": inv}
    reg["neto_regimen"] = reg["ben_horas"] + reg["ben_err"] - reg["costo_consulta"] - reg["op"]
    reg["equilibrio"] = g(15) / (ben_m - g(13) * g(14))
    return dict(fl=fl, van=van, meses=meses, y1=y1, **reg)
if __name__ == "__main__":
    for i, n in enumerate(("conservador", "base", "optimista")):
        r = calc(i); e = calc(i, err_factor=.7); a = calc(i, adopt_factor=.7)
        print(n, {k: round(v, 3) if v and v < 10 else (round(v) if v is not None else None) for k, v in r.items()})
        print("   errores -30%: VAN", round(e["van"]), "neto regimen", round(e["neto_regimen"]), "meses", e["meses"] and round(e["meses"], 1), "| adopcion -30%: VAN", round(a["van"]), "neto regimen", round(a["neto_regimen"]), "meses", a["meses"] and round(a["meses"], 1))
