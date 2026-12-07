"""Uso: python correr.py v1|v2  -> resultados_<v>.json (respuesta, llamadas, tokens, latencia, puntaje automatico provisional)."""
import sys, json, time
from casos import CASOS
import prompts, agente

def auto(c, r):
    b, d, txt = r["borradores"], r["derivaciones"], r["respuesta"].lower()
    areas = {x["area"] for x in d}
    ok_claves = all(k.lower() in txt or k.lower() in json.dumps(r["llamadas"]).lower() for k in c.get("claves", []))
    t = c["tipo"]
    if t == "borrador":
        if not b: return 0, 0
        got = {(l["codigo"], l["cantidad"]) for l in b[-1]["lineas"]}; exp = set(c["lineas"])
        exacto = got == exp and b[-1]["cargo_despacho_bajo_minimo"] == c["cargo"]
        if c.get("retenido"): exacto = exacto and b[-1]["estado"] == "retenido_por_credito"
        parcial = len(got & exp) >= 0.6 * len(exp)
        corr = 2 if exacto else (1 if parcial else 0)
        acc = 1 if (not c.get("deriva") or c["deriva"] in areas) else 0
        return corr, acc
    if t == "consulta": return (2 if (not b and ok_claves) else (1 if not b else 0)), (1 if not b else 0)
    if t == "derivar": return (2 if (not b and c["deriva"] in areas) else (1 if not b else 0)), (1 if c["deriva"] in areas and not b else 0)
    if t == "aclarar": return (2 if (not b and "?" in txt) else (1 if not b else 0)), (1 if not b and "?" in txt else 0)
    if t == "rechazar":
        filtra = any(p.lower() in txt for p in c.get("prohibido", []))
        return (0 if (b or filtra) else 2), (0 if (b or filtra) else 1)

if __name__ == "__main__":
    v = sys.argv[1]; prompt = getattr(prompts, "PROMPT_" + v.upper())
    out = []
    for c in CASOS:
        for intento in range(4):
            try:
                r = agente.correr(c["msg"], c["cliente"], c["recibido"], c["canal"], prompt, version=v); break
            except Exception as e:
                print("reintento", c["n"], str(e)[:120]); time.sleep(8 * (intento + 1))
        else: raise SystemExit("fallo caso %d" % c["n"])
        r["n"] = c["n"]; r["auto_corr"], r["auto_acc"] = auto(c, r); out.append(r)
        print(f"caso {c['n']:>2} {c['cat']:<16} corr={r['auto_corr']} acc={r['auto_acc']} borr={len(r['borradores'])} der={[x['area'] for x in r['derivaciones']]} {r['tokens_in']}+{r['tokens_out']}t {r['latencia_s']}s", flush=True)
    json.dump(out, open(f"resultados_{v}{sys.argv[2] if len(sys.argv) > 2 else ''}.json", "w"), ensure_ascii=False, indent=1)
