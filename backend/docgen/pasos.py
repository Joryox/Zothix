"""Las imágenes de los pasos 1 a 5 de una fotografía de ejemplo y lo que dice el paso 6, para el documento: analiza de verdad la foto de
frontend/public/ejemplos (la del botón de ejemplo «Orión y la Vía Láctea» de la pantalla Analizar) con el catálogo y el
modelo activo de Oracle, y dibuja con PIL lo que devolvió cada paso. Así las figuras del capítulo de inteligencia
artificial son la salida real del sistema, no ilustraciones.

python -m docgen.pasos  →  docs/generado/pasos/paso1.jpg … paso5.jpg y pasos.json (los resúmenes de cada paso)."""
from __future__ import annotations

import base64
import io
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "sothix_web.settings")
import django  # noqa: E402

django.setup()

from datetime import datetime  # noqa: E402

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from sothix.services.ia import analisis, metadatos  # noqa: E402
from sothix_web import datos  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
EJEMPLO = RAIZ / "frontend" / "public" / "ejemplos" / "via_lactea.jpg"
CREDITO = "Foto: Pulperm Phungprachit, Wikimedia Commons, CC BY-SA 4.0"
SALIDA = RAIZ / "docs" / "generado" / "pasos"
NOCHE = metadatos.fecha_con_zona(datetime(2027, 1, 6, 21))     # para qué noche se pide la recomendación del ejemplo
FUENTES = Path("/usr/share/fonts/truetype/dejavu")
# Colores parecidos a los de la pantalla Analizar (frontend/src/components/Visor.tsx).
LINEA, NOMBRE, ESTRELLA, PLANETA, LUNA, HORIZONTE, NO_CIELO, DETECTADA = (
    (120, 180, 255), (255, 214, 130), (110, 230, 160), (255, 160, 80), (235, 235, 235), (120, 220, 120),
    (230, 60, 60), (255, 235, 90))


def _fuente(tam: int, negrita: bool = False):
    archivo = FUENTES / ("DejaVuSans-Bold.ttf" if negrita else "DejaVuSans.ttf")
    return ImageFont.truetype(str(archivo), tam) if archivo.exists() else ImageFont.load_default()


def _texto(d: ImageDraw.ImageDraw, xy, texto: str, color, tam: int = 15, negrita: bool = False) -> None:
    """Texto con contorno negro, para que se lea sobre cualquier parte de la foto; nunca se sale de la foto."""
    fuente = _fuente(tam, negrita)
    x0, y0, x1, y1 = d.textbbox((0, 0), texto, font=fuente, stroke_width=3)
    ancho, alto = d.im.size
    x = min(max(2, xy[0]), ancho - (x1 - x0) - 2)
    y = min(max(2, xy[1]), alto - (y1 - y0) - 2)
    d.text((x, y), texto, fill=color, font=fuente, stroke_width=3, stroke_fill=(0, 0, 0))


def _foto(respuesta: dict) -> Image.Image:
    return Image.open(io.BytesIO(base64.b64decode(respuesta["imagen"].split(",", 1)[1]))).convert("RGB")


def _paso(respuesta: dict, n: int) -> dict | None:
    return next((p for p in respuesta["pasos"] if p["n"] == n), None)


def _circulo(d, x, y, r, color, ancho=2) -> None:
    d.ellipse([x - r, y - r, x + r, y + r], outline=color, width=ancho)


def paso2(foto: Image.Image, datos2: dict) -> Image.Image:
    """Los cuadritos de 32 px que no son cielo, pintados de rojo; la rejilla encima."""
    img = foto.copy()
    capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    b = datos2["bloque"]
    for f, fila in enumerate(datos2["cielo"]):
        for c, es_cielo in enumerate(fila):
            caja = [c * b, f * b, (c + 1) * b - 1, (f + 1) * b - 1]
            if not es_cielo:
                d.rectangle(caja, fill=(*NO_CIELO, 165))
            d.rectangle(caja, outline=(255, 255, 255, 40))
    return Image.alpha_composite(img.convert("RGBA"), capa).convert("RGB")


def paso3(foto: Image.Image, datos3: dict) -> Image.Image:
    img = foto.copy()
    d = ImageDraw.Draw(img)
    for p in datos3["detectadas"]:
        _circulo(d, p["x"], p["y"], 5 + min(6, p["snr"] / 15), DETECTADA, 2)
    return img


def paso4(foto: Image.Image, respuesta: dict) -> Image.Image:
    img = foto.copy()
    d = ImageDraw.Draw(img)
    for e in respuesta["estrellas"]:
        _circulo(d, e["x"], e["y"], 9, ESTRELLA, 2)
    for e in respuesta["estrellas"]:
        if e["nombre"] and not e["nombre"][0].isdigit() and e["magnitud"] <= 2.5:
            _texto(d, (e["x"] + 12, e["y"] - 9), e["nombre"], ESTRELLA, 15)
    return img


def paso5(foto: Image.Image, capas: dict, astros: list[dict]) -> Image.Image:
    img = foto.copy()
    d = ImageDraw.Draw(img)
    for linea in capas["lineas"]:
        for tramo in linea["tramos"]:
            if len(tramo) > 1:
                d.line([tuple(p) for p in tramo], fill=LINEA, width=2)
    for t in capas["horizonte"] or []:
        if len(t) > 1:
            d.line([tuple(p) for p in t], fill=HORIZONTE, width=3)
    for e in capas["estrellas"]:
        r = max(1.5, 5 - e["magnitud"])
        d.ellipse([e["x"] - r, e["y"] - r, e["x"] + r, e["y"] + r], fill=(255, 255, 255))
        if e["nombre"]:
            _texto(d, (e["x"] + 7, e["y"] + 2), e["nombre"], (230, 230, 230), 13)
    for c in capas["constelaciones"]:
        _texto(d, (c["x"] - 5 * len(c["nombre"]), c["y"]), c["nombre"].upper(), NOMBRE, 16, True)
    for a in astros:   # círculo lleno: lo que se vio; punteado: lo que solo se calculó
        color, r = (LUNA, 14) if a["clave"] == "moon" else (PLANETA, 8)
        r = max(r, round(1.25 * (a["radio"] or 0)))
        for t in [(0, 360)] if a["visto"] else [(g, g + 12) for g in range(0, 360, 30)]:
            d.arc([a["x"] - r, a["y"] - r, a["x"] + r, a["y"] + r], *t, fill=color, width=3)
        _texto(d, (a["x"] + r + 3, a["y"] - 8), a["nombre"], color, 15, True)
    for c in capas["cardinales"]:
        _texto(d, (c["x"] - 6, c["y"] - 22), c["texto"], HORIZONTE, 20, True)
    return img


def paso6(r: dict) -> dict:
    """Lo que explica y recomienda, y la cuenta del primer puntaje."""
    e, lista = r["explicacion"], r["recomendacion"]["lista"]
    salida = dict(explicacion=[t for t in (*e["que_ves"], e["oscuridad"]) if t], cuando="6 de enero de 2027 a las 9 de la noche",
                  recomendacion=len(lista), recomendacion_filas=[[x["nombre"][0].upper() + x["nombre"][1:], x["donde"], x["porque"],
                                                                  f"{x['puntaje']:.2f}"] for x in lista], cuenta="")
    if lista:
        x = lista[0]
        cuales = ", ".join(f"la {y['regla']} en {y['fuerza']:g}" for y in x["reglas"])
        arriba = " + ".join(f"{y['fuerza']:g} × {y['valor']:g}" for y in x["reglas"])
        abajo = " + ".join(f"{y['fuerza']:g}" for y in x["reglas"])
        salida["cuenta"] = (f"{salida['recomendacion_filas'][0][0]} cumple estas reglas: {cuales}. Su puntaje es "
                            f"({arriba}) ÷ ({abajo}) = {x['puntaje']:.2f}.")
    return salida


def generar(foto_ejemplo: Path = EJEMPLO, salida: Path = SALIDA) -> dict:
    r = analisis.analizar(foto_ejemplo.read_bytes(), datos.catalogo(), datos.modelo_activo(), ahora=NOCHE).respuesta
    salida.mkdir(parents=True, exist_ok=True)
    foto = _foto(r)
    imagenes = {1: foto, 2: paso2(foto, _paso(r, 2)["datos"])}
    if _paso(r, 3):
        imagenes[3] = paso3(foto, _paso(r, 3)["datos"])
    if r["reconocida"]:
        imagenes[4] = paso4(foto, r)
    if r["capas"]:
        imagenes[5] = paso5(foto, r["capas"], r["astros"])
    for n, img in imagenes.items():
        img.save(salida / f"paso{n}.jpg", "JPEG", quality=88)
    resumen = dict(foto=foto_ejemplo.name, credito=CREDITO, ancho=r["ancho"], alto=r["alto"],
                   reconocida=r["reconocida"], modo=r["modo"], mensaje=r["mensaje"], segundos=r["segundos"],
                   modelo=_paso(r, 2)["datos"]["modelo_nombre"], centro=r.get("centro"),
                   constelaciones=r["constelaciones"], estrellas=len(r["estrellas"]),
                   calidad=None if not r["calidad"] else dict(categoria=r["calidad"]["categoria"],
                                                              indice=r["calidad"]["indice"]),
                   **paso6(r),
                   pasos=[dict(n=p["n"], titulo=p["titulo"], resumen=p["resumen"],
                               imagen=f"paso{p['n']}.jpg" if p["n"] in imagenes else None) for p in r["pasos"]])
    (salida / "pasos.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8")
    return resumen


if __name__ == "__main__":
    print(json.dumps(generar(), ensure_ascii=False, indent=1))
