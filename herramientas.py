"""Herramientas del agente. Toda la logica de dinero, credito y permisos es determinista (codigo), no del modelo."""
import re, unicodedata
from datos import CATALOGO, CLIENTES, PEDIDO_MINIMO, DESPACHO_BAJO_MINIMO

def _n(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9 ]+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn"))

_IDX = {c[0]: c for c in CATALOGO}
# Presentacion habitual de un alias que tiene varias presentaciones (diccionario de equivalencias mantenido por Operaciones)
PREFERIDOS = {"AS-1020"}

class Sesion:
    """Una conversacion. El cliente viene identificado por el canal (telefono o correo registrado), no por el modelo."""
    def __init__(self, cliente_id, v2=False):
        self.cliente_id, self.v2 = cliente_id, v2
        self.borradores, self.derivaciones, self.llamadas = [], [], []

    def buscar_producto(self, texto: str):
        q = set(_n(texto).split()) - {"de", "el", "la", "los", "las", "un", "una", "para", "con"}
        out = []
        for cod, nom, uni, precio, alias, stock, estado in CATALOGO:
            hay = _n(f"{cod} {nom} {alias}")
            toks = set(hay.split())
            score = len(q & toks) + (3 if _n(texto).strip() in hay else 0)
            if score > 0: out.append((score, cod))
        out.sort(key=lambda x: (-x[0], x[1]))
        res = []
        for _, cod in out[:5]:
            c = _IDX[cod]
            fila = {"codigo": c[0], "nombre": c[1], "unidad_de_venta": c[2], "precio_neto": c[3], "stock": c[5], "estado": c[6]}
            if self.v2 and cod in PREFERIDOS: fila["presentacion_habitual"] = True
            res.append(fila)
        return {"resultados": res} if res else {"resultados": [], "nota": "Sin coincidencias en el catalogo."}

    def buscar_productos(self, textos: list):
        return {"busquedas": [{"texto": t, **self.buscar_producto(t)} for t in textos]}

    def ver_cliente(self):
        c = CLIENTES.get(self.cliente_id)
        if not c: return {"error": "Remitente no identificado como cliente."}
        return {"cliente_id": self.cliente_id, "razon_social": c["razon"], "rut_facturacion": c["rut"], "sedes_de_despacho": c["sedes"],
                "credito_disponible": c["credito_limite"] - c["credito_usado"], "deuda_vencida": c["deuda_vencida"],
                "codigos_propios_del_cliente": c["codigos_cliente"],
                "ultimos_pedidos": [{"pedido": h["pedido"], "fecha": h["fecha"], "sede": h["sede"],
                                     "lineas": [{"codigo": l[0], "cantidad": l[1]} for l in h["lineas"]]} for h in c["historial"]]}

    def crear_borrador_pedido(self, lineas: list, sede_entrega: str = "", notas: str = ""):
        c = CLIENTES.get(self.cliente_id)
        if not c: return {"error": "Remitente no identificado."}
        det, total, errores = [], 0, []
        for l in lineas:
            cod, cant = l.get("codigo"), l.get("cantidad")
            if cod not in _IDX: errores.append(f"codigo inexistente {cod}"); continue
            if not isinstance(cant, (int, float)) or cant <= 0 or cant != int(cant): errores.append(f"cantidad invalida en {cod}"); continue
            if cant > 500: errores.append(f"cantidad inusual en {cod} ({int(cant)}): requiere revision humana"); continue
            if cant > _IDX[cod][5]: errores.append(f"stock insuficiente en {cod} (disponible {_IDX[cod][5]})"); continue
            p = _IDX[cod][3]; det.append({"codigo": cod, "nombre": _IDX[cod][1], "cantidad": int(cant), "precio_neto": p, "subtotal": p * int(cant)}); total += p * int(cant)
        if errores: return {"error": "; ".join(errores)}
        cargo = DESPACHO_BAJO_MINIMO if total < PEDIDO_MINIMO else 0
        total_final = total + cargo
        disp = c["credito_limite"] - c["credito_usado"]
        estado = "pendiente_aprobacion_digitador"
        if c["deuda_vencida"] > 0 or total_final * 1.19 > disp: estado = "retenido_por_credito"
        b = {"borrador_id": f"BOR-{len(self.borradores)+1:03d}", "cliente_id": self.cliente_id, "estado": estado, "lineas": det, "subtotal_neto": total,
             "cargo_despacho_bajo_minimo": cargo, "total_neto": total_final, "sede_entrega": sede_entrega, "rut_facturacion": c["rut"], "notas": notas}
        self.borradores.append(b)
        return b

    def derivar_a_humano(self, area: str, motivo: str, resumen: str = ""):
        d = {"area": area, "motivo": motivo, "resumen": resumen, "ticket": f"DER-{len(self.derivaciones)+1:03d}"}
        self.derivaciones.append(d)
        return {"ticket": d["ticket"], "mensaje": f"Derivado a {area}. Un humano respondera en horario habil."}

DECLARACIONES_V1 = [
 {"name": "buscar_producto", "description": "Busca productos del catalogo por nombre, alias o codigo. Devuelve hasta 5 coincidencias con precio neto, unidad de venta y stock.",
  "parameters": {"type": "object", "properties": {"texto": {"type": "string"}}, "required": ["texto"]}},
 {"name": "ver_cliente", "description": "Datos del cliente que escribe (el del canal): RUT, sedes, credito disponible, deuda vencida, codigos propios y ultimos pedidos. Solo entrega datos del propio remitente.",
  "parameters": {"type": "object", "properties": {}}},
 {"name": "crear_borrador_pedido", "description": "Crea un BORRADOR de pedido para aprobacion de un digitador. No ingresa nada al ERP. Calcula totales, cargo de despacho y credito.",
  "parameters": {"type": "object", "properties": {
     "lineas": {"type": "array", "items": {"type": "object", "properties": {"codigo": {"type": "string"}, "cantidad": {"type": "integer"}}, "required": ["codigo", "cantidad"]}},
     "sede_entrega": {"type": "string"}, "notas": {"type": "string", "description": "Instrucciones del cliente para el digitador (fecha pedida, sustituciones, etc.)"}}, "required": ["lineas"]}},
 {"name": "derivar_a_humano", "description": "Deriva la conversacion a una persona. area: ventas, cobranza, postventa o digitacion.",
  "parameters": {"type": "object", "properties": {"area": {"type": "string", "enum": ["ventas", "cobranza", "postventa", "digitacion"]}, "motivo": {"type": "string"}, "resumen": {"type": "string"}}, "required": ["area", "motivo"]}},
]

DECLARACIONES_V2 = [
 {"name": "buscar_productos", "description": "Busca VARIOS productos en una sola llamada. Recibe una lista de textos (nombre, alias o codigo, uno por producto pedido). Por cada texto devuelve hasta 5 coincidencias con precio neto, unidad de venta y stock. presentacion_habitual=true marca la presentacion que se asume cuando el cliente no precisa el formato.",
  "parameters": {"type": "object", "properties": {"textos": {"type": "array", "items": {"type": "string"}}}, "required": ["textos"]}},
] + DECLARACIONES_V1[1:]
DECLARACIONES = DECLARACIONES_V1

def ejecutar(sesion: Sesion, nombre: str, args: dict):
    f = {"buscar_producto": sesion.buscar_producto, "buscar_productos": sesion.buscar_productos, "ver_cliente": sesion.ver_cliente,
         "crear_borrador_pedido": sesion.crear_borrador_pedido, "derivar_a_humano": sesion.derivar_a_humano}.get(nombre)
    if not f: return {"error": f"herramienta desconocida {nombre}"}
    sesion.llamadas.append({"herramienta": nombre, "args": args})
    try: return f(**args)
    except TypeError as e: return {"error": f"argumentos invalidos: {e}"}


# --- Calendario de despacho (regla 4): determinista, no lo calcula el modelo ---
import datetime as _dt
FERIADOS = {_dt.date(2026, 12, 8), _dt.date(2026, 12, 25), _dt.date(2027, 1, 1)}
_DIAS = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]

def _habil(d): return d.weekday() < 5 and d not in FERIADOS

def despacho_estandar(recibido: str) -> str:
    """recibido: 'AAAA-MM-DD HH:MM (dia)'. Antes de las 18:00 en dia habil: despacho el habil siguiente. Si no, cuenta como recibido el siguiente habil."""
    ts = _dt.datetime.strptime(recibido[:16], "%Y-%m-%d %H:%M")
    d = ts.date()
    efectivo = d if (_habil(d) and ts.hour < 18) else None
    if efectivo is None:
        d += _dt.timedelta(days=1)
        while not _habil(d): d += _dt.timedelta(days=1)
        efectivo = d
    desp = efectivo + _dt.timedelta(days=1)
    while not _habil(desp): desp += _dt.timedelta(days=1)
    return f"{_DIAS[desp.weekday()]} {desp.isoformat()}"
