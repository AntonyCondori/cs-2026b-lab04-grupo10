"""Genera las figuras del Lab 12 a partir de las evidencias reales (docs/lab12/evidencias/).

- capturas/compuertas_hu10.png: matriz de compuertas de v0, v1 y la versión final (figura del README).
- capturas/*.png: salidas de terminal renderizadas sin modificar su texto.

Uso: python docs/lab12/generar_figuras.py   (requiere Pillow)
"""
from __future__ import annotations

import json
import pathlib

from PIL import Image, ImageDraw, ImageFont

BASE = pathlib.Path(__file__).resolve().parent
EVIDENCIAS = BASE / "evidencias"
CAPTURAS = BASE / "capturas"

FONDO, TEXTO, VERDE, ROJO, CIAN, GRIS = "#1e1e1e", "#d4d4d4", "#4ec9b0", "#f48771", "#4fc1ff", "#808080"
FUENTES = ("C:/Windows/Fonts/consola.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
           "/System/Library/Fonts/Menlo.ttc")


def fuente(tamano: int, negrita: bool = False) -> ImageFont.FreeTypeFont:
    candidatas = (("C:/Windows/Fonts/consolab.ttf",) if negrita else ()) + FUENTES
    for ruta in candidatas:
        if pathlib.Path(ruta).exists():
            return ImageFont.truetype(ruta, tamano)
    return ImageFont.load_default(tamano)


def color_linea(linea: str) -> str:
    if linea.startswith("$"):
        return CIAN
    if "[FALLA]" in linea or "FAILED" in linea or "Error" in linea or " failed" in linea or "ERROR" in linea:
        return ROJO
    if "[PASA]" in linea or ("passed" in linea and "failed" not in linea) or "KEPT" in linea:
        return VERDE
    return TEXTO


def terminal(origen: pathlib.Path, destino: pathlib.Path, ancho_max: int = 118) -> None:
    lineas = [ln[:ancho_max] for ln in origen.read_text(encoding="utf-8").rstrip().splitlines()]
    f = fuente(16)
    alto_linea, margen = 22, 18
    ancho = max(f.getlength(ln) for ln in lineas) + 2 * margen
    img = Image.new("RGB", (int(max(ancho, 500)), alto_linea * len(lineas) + 2 * margen), FONDO)
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(lineas):
        d.text((margen, margen + i * alto_linea), ln, font=f, fill=color_linea(ln))
    img.save(destino)


def matriz_compuertas(destino: pathlib.Path) -> None:
    versiones = [
        ("v0 · prompt vago", "compuertas_puntos_mes_v0.json"),
        ("v1 · v0 + adaptador", "compuertas_puntos_mes_v1.json"),
        ("Final · spec + TDD", "compuertas_puntos_mes.json"),
    ]
    datos = [json.loads((EVIDENCIAS / archivo).read_text(encoding="utf-8")) for _, archivo in versiones]
    nombres = [c["compuerta"] for c in datos[0]["compuertas"]]
    col0, colw, filah, cab, margen = 250, 290, 46, 92, 20
    ancho = margen * 2 + col0 + colw * len(versiones)
    img = Image.new("RGB", (ancho, cab + filah * (len(nombres) + 1) + margen + 30), "white")
    d = ImageDraw.Draw(img)
    titulo, normal, chica = fuente(20, True), fuente(15), fuente(13)
    d.text((margen, 14), "HU-10 · Compuertas de calidad en las tres versiones", font=titulo, fill="#222222")
    for j, (etiqueta, _) in enumerate(versiones):
        x = margen + col0 + j * colw
        d.text((x + 10, 54), etiqueta, font=fuente(16, True), fill="#222222")
    for i, nombre in enumerate(nombres):
        y = cab + i * filah
        d.text((margen, y + 13), nombre, font=normal, fill="#222222")
        for j, dato in enumerate(datos):
            c = dato["compuertas"][i]
            x = margen + col0 + j * colw
            fill = "#d9f2e6" if c["aprobada"] else "#fbe0dc"
            borde = "#2e8b57" if c["aprobada"] else "#c0392b"
            d.rectangle([x + 4, y + 4, x + colw - 4, y + filah - 4], fill=fill, outline=borde)
            marca = "PASA" if c["aprobada"] else "FALLA"
            d.text((x + 12, y + 8), marca, font=fuente(14, True), fill=borde)
            d.text((x + 12, y + 25), c["detalle"][:38], font=chica, fill="#333333")
    y = cab + len(nombres) * filah
    d.text((margen, y + 13), "Resultado", font=fuente(15, True), fill="#222222")
    for j, dato in enumerate(datos):
        x = margen + col0 + j * colw
        d.text((x + 12, y + 13), f"{dato['aprobadas']}/{dato['total']} compuertas aprobadas",
               font=fuente(15, True), fill="#2e8b57" if dato["aprobadas"] == dato["total"] else "#c0392b")
    fuente_txt = "Fuente: python calidad/verificar.py <modulo> --pruebas tests/test_puntos_mes.py"
    d.text((margen, y + filah + 6), fuente_txt, font=chica, fill=GRIS)
    img.save(destino)


CAPTURAS_TERMINAL = {
    "e1_compuertas_linea_base.txt": "01_e1_compuertas_linea_base.png",
    "e1_ruff_bandit_repo.txt": "02_e1_ruff_bandit_repo.png",
    "e3_t1_rojo.txt": "03_e3_t1_pruebas_en_rojo.png",
    "e3_t2.txt": "04_e3_t2_validacion.png",
    "e3_t3.txt": "05_e3_t3_calculo.png",
    "e3_t4_verde.txt": "06_e3_t4_verde_compuertas.png",
    "e4_correccion_rojo.txt": "07_e4_correccion_rojo.png",
    "e4_correccion_verde.txt": "08_e4_correccion_verde.png",
    "e5_compuertas_tres_versiones.txt": "09_e5_compuertas_tres_versiones.png",
    "e5_pruebas_v1.txt": "10_e5_pruebas_borrador_v1.png",
}


def main() -> None:
    CAPTURAS.mkdir(exist_ok=True)
    for origen, destino in CAPTURAS_TERMINAL.items():
        if (EVIDENCIAS / origen).exists():
            terminal(EVIDENCIAS / origen, CAPTURAS / destino)
    regresion = CAPTURAS / "_regresion.txt"
    regresion.write_text(
        "$ python -m pytest -q\n" + (EVIDENCIAS / "suite_completa.txt").read_text(encoding="utf-8")
        + "$ lint-imports\n" + (EVIDENCIAS / "import_linter.txt").read_text(encoding="utf-8")
        + "$ radon cc -s src/solicitudes/puntos_mes.py borrador_ia/puntos_mes_v0.py\n"
        + (EVIDENCIAS / "radon_puntos_mes.txt").read_text(encoding="utf-8"), encoding="utf-8")
    terminal(regresion, CAPTURAS / "11_regresion_arquitectura_radon.png")
    regresion.unlink()
    matriz_compuertas(CAPTURAS / "compuertas_hu10.png")
    print("\n".join(sorted(p.name for p in CAPTURAS.glob("*.png"))))


if __name__ == "__main__":
    main()
