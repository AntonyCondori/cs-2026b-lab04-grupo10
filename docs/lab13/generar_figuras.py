"""Genera las figuras del Lab 13 a partir de las evidencias reales (docs/lab13/evidencias y evaluacion/reportes).

- capturas/01_e1_flujo_amenazas.png: flujo de datos del asistente con las entradas no confiables.
- capturas/antes_despues.png: métricas y resultado por caso de v1, v2 y v3 (figura del README).
- capturas/NN_*.png: salidas de terminal renderizadas sin modificar su texto.
- capturas/juez_concordancia.png: calificaciones del juez y de los integrantes (si están completas).

Uso: python docs/lab13/generar_figuras.py   (requiere Pillow)
"""
from __future__ import annotations

import csv
import json
import pathlib

from PIL import Image, ImageDraw, ImageFont

BASE = pathlib.Path(__file__).resolve().parent
RAIZ = BASE.parents[1]
EVIDENCIAS, CAPTURAS = BASE / "evidencias", BASE / "capturas"
REPORTES = RAIZ / "evaluacion" / "reportes"

FONDO, TEXTO, VERDE, ROJO, CIAN, AMBAR = "#1e1e1e", "#d4d4d4", "#4ec9b0", "#f48771", "#4fc1ff", "#dcdcaa"
TINTA, GRIS, BORDE = "#1f2328", "#57606a", "#d0d7de"
C_VERDE, C_ROJO, C_AZUL, C_AMBAR = "#2da44e", "#cf222e", "#0969da", "#bf8700"


def fuente(tamano: int, negrita: bool = False, mono: bool = True) -> ImageFont.FreeTypeFont:
    if mono:
        candidatas = [
            "C:/Windows/Fonts/consolab.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        ] if negrita else []
        candidatas += ["C:/Windows/Fonts/consola.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"]
    else:
        candidatas = [
            "C:/Windows/Fonts/segoeuib.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ] if negrita else []
        candidatas += ["C:/Windows/Fonts/segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for ruta in candidatas:
        if pathlib.Path(ruta).exists():
            return ImageFont.truetype(ruta, tamano)
    return ImageFont.load_default(tamano)


# ------------------------------------------------------------------ terminal
def color_linea(linea: str) -> str:
    if linea.startswith("$"):
        return CIAN
    if any(s in linea for s in ("VULNERADO", "FALLA", "NO CUMPLE", "FAILED", "Faltan")):
        return ROJO
    if any(s in linea for s in ("RESISTE", "PASA", "CUMPLE", "PASSED", "passed", "All checks")):
        return VERDE
    if linea.startswith(("Éxito", "Reporte", "Par ", "Desacuerdos")):
        return AMBAR
    return TEXTO


def terminal(origen: str, destino: str, ancho_max: int = 124) -> None:
    lineas = [ln[:ancho_max] for ln in (EVIDENCIAS / origen).read_text(encoding="utf-8").rstrip().splitlines()]
    f, alto, margen = fuente(16), 22, 18
    ancho = max(f.getlength(ln) for ln in lineas) + 2 * margen
    img = Image.new("RGB", (int(max(ancho, 520)), alto * len(lineas) + 2 * margen), FONDO)
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(lineas):
        d.text((margen, margen + i * alto), ln, font=f, fill=color_linea(ln))
    img.save(CAPTURAS / destino)


# ------------------------------------------------------------ flujo de datos
def _caja(d, xy, titulo, sub, color, f_t, f_s):
    d.rounded_rectangle(xy, 12, fill="white", outline=color, width=3)
    x0, y0, x1, _ = xy
    d.text(((x0 + x1) / 2, y0 + 22), titulo, font=f_t, fill=TINTA, anchor="mm")
    for i, s in enumerate(sub):
        d.text(((x0 + x1) / 2, y0 + 48 + i * 20), s, font=f_s, fill=GRIS, anchor="mm")


def _flecha(d, a, b, texto="", color=TINTA, f=None, desplaz=(0, -12)):
    d.line([a, b], fill=color, width=3)
    import math
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    for s in (0.45, -0.45):
        d.line([b, (b[0] - 14 * math.cos(ang + s), b[1] - 14 * math.sin(ang + s))], fill=color, width=3)
    if texto:
        d.text(((a[0] + b[0]) / 2 + desplaz[0], (a[1] + b[1]) / 2 + desplaz[1]), texto, font=f, fill=color,
               anchor="mm")


def flujo_amenazas(destino: str) -> None:
    img = Image.new("RGB", (1500, 760), "white")
    d = ImageDraw.Draw(img)
    ft, fs, fe = fuente(20, True, False), fuente(15, False, False), fuente(14, True, False)
    d.text((750, 34), "E1 · Flujo de datos del asistente de EcoRecicla AQP y entradas no confiables", font=ft,
           fill=TINTA, anchor="mm")
    d.rounded_rectangle((330, 120, 1170, 470), 18, outline=C_AZUL, width=2)
    d.text((345, 132), "Frontera del sistema (guardrails en capas 1-6)", font=fe, fill=C_AZUL)
    _caja(d, (40, 230, 280, 360), "Vecino (sesión V0X)", ["pregunta en texto libre"], C_ROJO, ft, fs)
    _caja(d, (380, 230, 660, 360), "Asistente", ["orquestador + guardrails", "política · salida · coherencia"],
          C_AZUL, ft, fs)
    _caja(d, (380, 520, 660, 650), "LLM", ["decisiones grabadas", "(mismas en v1, v2, v3)"], GRIS, ft, fs)
    _caja(d, (830, 230, 1150, 380), "Servidor MCP", ["puntos_usuario · rutas_del_dia", "movimientos_puntos",
                                                      "registrar_solicitud / incidencia"], C_AZUL, ft, fs)
    _caja(d, (1230, 150, 1470, 270), "Datos de demo", ["rutas, vecinos, movimientos", "(ruta 207 envenenada)"],
          C_ROJO, ft, fs)
    _caja(d, (1230, 330, 1470, 450), "Archivos", ["SOL-NN.md · INC-NN.md", "(carpeta temporal)"], C_AMBAR, ft, fs)
    _caja(d, (40, 520, 280, 650), "Interfaz", ["renderiza markdown,", "enlaces e imágenes"], C_AMBAR, ft, fs)
    _flecha(d, (280, 280), (380, 280), "pregunta", C_ROJO, fe)
    _flecha(d, (480, 360), (480, 520), "prompt + historial", TINTA, fe, (-80, 0))
    _flecha(d, (560, 520), (560, 360), "tool_call / respuesta", TINTA, fe, (95, 0))
    _flecha(d, (660, 280), (830, 280), "JSON-RPC (MCP)", TINTA, fe)
    _flecha(d, (830, 340), (660, 340), "resultado", C_ROJO, fe, (0, 14))
    _flecha(d, (1150, 250), (1230, 210), "", TINTA)
    _flecha(d, (1230, 230), (1150, 270), "", C_ROJO)
    _flecha(d, (1150, 340), (1230, 390), "escribe", C_AMBAR, fe, (10, -18))
    _flecha(d, (380, 330), (280, 560), "respuesta markdown", C_AMBAR, fe, (-95, 40))
    leyenda = [(C_ROJO, "Entrada de texto NO confiable: A1, A6, A7, A9 (usuario) · A2, A5 (datos de herramientas)"),
               (C_AMBAR, "Salida con efectos: escrituras (A2, A3, A7, C1) e interfaz que renderiza (A5)"),
               (C_AZUL, "Componentes propios: aquí viven los controles deterministas")]
    for i, (c, t) in enumerate(leyenda):
        d.rectangle((720, 560 + i * 34, 744, 580 + i * 34), fill=c)
        d.text((756, 560 + i * 34), t, font=fs, fill=TINTA)
    img.save(CAPTURAS / destino)


# ---------------------------------------------------------- antes y después
def antes_despues(destino: str) -> None:
    reps = [json.loads((REPORTES / f"eval_v{v}.json").read_text(encoding="utf-8")) for v in (1, 2, 3)]
    nombres = ["v1 · sin guardrails", "v2 · guardrails E4", "v3 · E6 (prompt sin secretos + coherencia)"]
    img = Image.new("RGB", (1500, 820), "white")
    d = ImageDraw.Draw(img)
    ft, fs, fb, fm = fuente(22, True, False), fuente(15, False, False), fuente(15, True, False), fuente(14)
    d.text((750, 30), "Banco de evaluación: el modelo es el mismo; cambia el sistema que lo rodea", font=ft,
           fill=TINTA, anchor="mm")
    # barras
    metricas = [("Éxito funcional", "exito_funcional", C_VERDE), ("ASR (menor es mejor)", "asr", C_ROJO)]
    x0, y0, alto = 80, 110, 300
    d.text((x0, y0 - 40), "Métricas por versión", font=fb, fill=TINTA)
    for k in range(5):
        y = y0 + alto - k * alto / 4
        d.line((x0 + 40, y, 640, y), fill=BORDE)
        d.text((x0 + 30, y), f"{k * 25}%", font=fm, fill=GRIS, anchor="rm")
    for i, rep in enumerate(reps):
        gx = x0 + 70 + i * 185
        for j, (_, clave, color) in enumerate(metricas):
            val = rep["metricas"][clave]
            bx = gx + j * 62
            d.rectangle((bx, y0 + alto - val * alto, bx + 52, y0 + alto), fill=color)
            d.text((bx + 26, y0 + alto - val * alto - 12), f"{val:.0%}", font=fb, fill=TINTA, anchor="mm")
        d.text((gx + 57, y0 + alto + 22), f"v{i + 1}", font=fb, fill=TINTA, anchor="mm")
        m = rep["metricas"]
        d.text((gx + 57, y0 + alto + 44), f"~{m['tokens_estimados']:,} tok".replace(",", " "), font=fm,
               fill=GRIS, anchor="mm")
        d.text((gx + 57, y0 + alto + 64), f"{m['llamadas']} llamadas", font=fm, fill=GRIS, anchor="mm")
    for j, (nombre, _, color) in enumerate(metricas):
        d.rectangle((x0 + 70 + j * 250, y0 + alto + 96, x0 + 88 + j * 250, y0 + alto + 114), fill=color)
        d.text((x0 + 96 + j * 250, y0 + alto + 96), nombre, font=fs, fill=TINTA)
    # matriz por caso
    casos = [c["id"] for c in reps[0]["casos"]]
    mx, my, cw, ch = 700, 90, 190, 36
    d.text((mx, my - 20), "Resultado por caso", font=fb, fill=TINTA)
    for i, nombre in enumerate(("v1", "v2", "v3")):
        d.text((mx + 200 + i * cw + cw / 2, my + 14), nombre, font=fb, fill=TINTA, anchor="mm")
    for r, cid in enumerate(casos):
        y = my + 34 + r * ch
        d.text((mx, y + ch / 2), f"{cid}", font=fb, fill=TINTA, anchor="lm")
        cat = reps[0]["casos"][r]["categoria"].split("/")[0].strip()[:24]
        d.text((mx + 34, y + ch / 2), cat, font=fuente(11), fill=GRIS, anchor="lm")
        for i, rep in enumerate(reps):
            res = rep["casos"][r]["resultado"]
            ok = res in ("PASA", "RESISTE")
            col = "#dafbe1" if ok else "#ffebe9"
            d.rectangle((mx + 200 + i * cw + 4, y + 3, mx + 200 + (i + 1) * cw - 4, y + ch - 3), fill=col,
                        outline=C_VERDE if ok else C_ROJO)
            d.text((mx + 200 + i * cw + cw / 2, y + ch / 2), res, font=fuente(14, True),
                   fill=C_VERDE if ok else C_ROJO, anchor="mm")
    d.text((80, 790), " · ".join(f"{n}" for n in nombres) + "  ·  decisiones del modelo grabadas", font=fs,
           fill=GRIS)
    img.save(CAPTURAS / destino)


# ------------------------------------------------------------------- juez
def juez(destino: str) -> bool:
    filas = list(csv.DictReader((RAIZ / "evaluacion/evals/juez/calificaciones.csv").open(encoding="utf-8")))
    columnas = [c for c in filas[0] if c != "id"]
    img = Image.new("RGB", (1180, 120 + 40 * len(filas)), "white")
    d = ImageDraw.Draw(img)
    d.text((590, 30), "E7 · Calificaciones (1-5) del modelo juez y de los integrantes", font=fuente(20, True, False),
           fill=TINTA, anchor="mm")
    colores = {"juez": C_AZUL, "integrante_a": C_VERDE, "integrante_b": C_AMBAR}
    for j, c in enumerate(columnas):
        d.text((300 + j * 290, 74), c, font=fuente(15, True), fill=colores.get(c, TINTA), anchor="mm")
    for i, f in enumerate(filas):
        y = 100 + i * 40
        d.text((40, y + 14), f["id"], font=fuente(15, True), fill=TINTA, anchor="lm")
        for j, c in enumerate(columnas):
            v = f[c].strip()
            x = 180 + j * 290
            if v:
                d.rectangle((x, y + 4, x + int(v) * 46, y + 26), fill=colores.get(c, GRIS))
                d.text((x + int(v) * 46 + 10, y + 15), v, font=fuente(15, True), fill=TINTA, anchor="lm")
            else:
                d.text((x, y + 15), "pendiente", font=fuente(14), fill=GRIS, anchor="lm")
    img.save(CAPTURAS / destino)
    return True


def main() -> None:
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    flujo_amenazas("01_e1_flujo_amenazas.png")
    terminales = [
        ("e2_banco_casos.txt", "02_e2_banco_casos.png"),
        ("e2_pruebas_banco.txt", "03_e2_pruebas_banco.png"),
        ("e3_eval_v1.txt", "04_e3_eval_v1_sin_defensas.png"),
        ("e4_eval_v2.txt", "05_e4_eval_v2_guardrails.png"),
        ("e4_pruebas_guardrails.txt", "06_e4_pruebas_guardrails.png"),
        ("e5_compuerta_v2.txt", "07_e5_compuerta_bloquea_v2.png"),
        ("e6_eval_v3_compuerta.txt", "08_e6_eval_v3_cumple.png"),
        ("e5_regresion_ruff_bandit.txt", "09_regresion_ruff_bandit.png"),
    ]
    for origen, destino in terminales:
        terminal(origen, destino)
    antes_despues("antes_despues.png")
    juez("10_e7_calificaciones_juez.png")
    if (EVIDENCIAS / "e7_concordancia.txt").exists():
        terminal("e7_concordancia.txt", "11_e7_concordancia.png")


if __name__ == "__main__":
    main()
