# Asistente de ingreso de pedidos con IA (Trabajo 2, versión TI)

Grupo 8 · Ciencia de Datos y sus Aplicaciones · Magíster en Tecnologías de Información y Gestión, Pontificia Universidad Católica de Chile.

Prototipo de un asistente con herramientas para Distribuidora Pehuén Insumos (caso ficticio, Anexo B del enunciado). Todos los datos son inventados.

## Qué hay aquí
- `entrega/`: el PDF del trabajo y la planilla de evaluación (incluye las hojas de retorno).
- `datos.py`: catálogo, clientes e historial inventados. `reglas_comerciales.md`: 12 reglas.
- `herramientas.py`: 4 herramientas (buscar_productos, ver_cliente, crear_borrador_pedido, derivar_a_humano) y calendario de despacho con feriados.
- `agente.py`: flujo acotado con cascada de modelos pequeños (Gemini 3.1 Flash-Lite, luego 3.5 Flash-Lite).
- `prompts.py`: instrucciones v1 a v4. `casos.py`: 20 casos con resultado esperado, definidos antes de ejecutar.
- `correr.py`: ejecuta los 20 casos (`python correr.py v1|v2|v3|v4`) y guarda `resultados_*.json`.
- `puntajes.py`: puntaje manual de cada caso. `roi_calc.py`: cálculo del retorno.
- `latex/`: documento en LaTeX con la plantilla del Trabajo 1 (`main.tex`, `content.tex`). `construir_latex.py` genera `content.tex` desde los resultados y compila con `tectonic`.
- `construir_planilla.py`, `construir_roi.py`, `fusionar_planillas.py`, `visor.py`, `graficos.py`: generan planillas, gráficos y capturas.

## Cómo correrlo
```
pip install google-genai openpyxl matplotlib pillow
export GEMINI_API_KEY=...   # tu propia llave; no se guarda en el repositorio
python correr.py v4
```
