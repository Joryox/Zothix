"""Las gráficas del capítulo 8, dibujadas como SVG a partir de las métricas medidas (docs/generado/*.json).

- sobreajuste: el acierto de cada modelo con las fotos que ya vio y con fotos nuevas.
- perdida: cuánto se equivoca la red en cada época del entrenamiento.
- evidencia: la evidencia que juntó cada fotografía real, al derecho y en espejo; cada punto es una foto.

Se escriben en docs/generado/graficas/. Uso: python -m docgen.graficas"""
from __future__ import annotations

import html
import json
import math
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
GEN = RAIZ / "docs" / "generado"
SALIDA = GEN / "graficas"
TINTA, TINTA_2, REJA = "#111827", "#4b5563", "#e5e7eb"
AZUL, AZUL_CLARO, GRIS = "#257de0", "#84b9f3", "#8a919c"
CORTOS = {"regresion_logistica": "Regresión logística", "bosque_aleatorio": "Bosque aleatorio",
          "red_convolucional": "Red convolucional"}


def _svg(ancho: int, alto: int, partes: list[str], descripcion: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}" width="{ancho}" height="{alto}" '
            f'role="img" aria-label="{html.escape(descripcion)}" font-family="Inter, DejaVu Sans, sans-serif">'
            + "".join(partes) + "</svg>")


def _texto(x: float, y: float, t: str, tam: float = 12, ancla: str = "start", color: str = TINTA_2, peso: int = 400) -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{tam}" text-anchor="{ancla}" fill="{color}" '
            f'font-weight="{peso}">{html.escape(t)}</text>')


def _linea(x1: float, y1: float, x2: float, y2: float, color: str = REJA, grosor: float = 1, extra: str = "") -> str:
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" '
            f'stroke-width="{grosor}" {extra}/>')


def _punto(x: float, y: float, r: float, color: str, borde: float = 0) -> str:
    orilla = f' stroke="#fff" stroke-width="{borde}"' if borde else ""
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{color}"{orilla}/>'


def sobreajuste(seg: dict) -> str:
    """Una línea por modelo, de su acierto con las fotos que ya vio a su acierto con las de prueba: mientras más larga,
    más memorizó."""
    filas = [(CORTOS[t], 100 * m["en_entrenamiento"]["exactitud"], 100 * m["exactitud"])
             for t, m in seg["modelos"].items() if t in CORTOS]
    menor = 5 * math.floor(min(min(f[1:]) for f in filas) / 5) - 5
    ancho, izq, der, arriba, paso = 340, 20, 300, 58, 46
    alto = arriba + paso * len(filas) + 28

    def x(v):
        return izq + (v - menor) / (100 - menor) * (der - izq)

    p = [_punto(izq + 5, 14, 5, AZUL_CLARO), _texto(izq + 15, 18, "fotos que ya vio", 11),
         _punto(izq + 135, 14, 5, AZUL), _texto(izq + 145, 18, "fotos de prueba", 11)]
    abajo = arriba + paso * len(filas) - 14
    for v in range(menor, 101, 5):
        p += [_linea(x(v), arriba - 18, x(v), abajo), _texto(x(v), abajo + 16, f"{v} %", 10.5, "middle")]
    for k, (nombre, visto, nuevo) in enumerate(filas):
        y = arriba + 12 + paso * k
        p += [_texto(izq, y - 15, nombre, 11.5, color=TINTA, peso=600), _linea(x(visto), y, x(nuevo), y, AZUL_CLARO, 2),
              _punto(x(visto), y, 5, AZUL_CLARO, 1.5), _punto(x(nuevo), y, 5, AZUL, 1.5)]
        a, b = sorted((visto, nuevo))
        p += [_texto(x(a) - 9, y + 4, f"{a:.1f}", 10.5, "end"), _texto(x(b) + 9, y + 4, f"{b:.1f}", 10.5)]
    return _svg(ancho, alto, p, "Acierto de cada modelo con las fotos que ya vio y con las de prueba: "
                + "; ".join(f"{n}, {v:.1f} % y {q:.1f} %" for n, v, q in filas))


def perdida(seg: dict) -> str | None:
    """La pérdida media de la red en cada época."""
    valores = seg["modelos"].get("red_convolucional", {}).get("perdidas")
    if not valores:
        return None
    ancho, alto, izq, der, arriba, abajo = 340, 224, 40, 322, 22, 180
    tope = math.ceil(max(valores) * 5) / 5
    n = len(valores)

    def punto(k):
        return izq + k / (n - 1) * (der - izq), abajo - valores[k] / tope * (abajo - arriba)

    p = []
    for i in range(int(round(tope / 0.2)) + 1):
        y = abajo - i * 0.2 / tope * (abajo - arriba)
        p += [_linea(izq, y, der, y), _texto(izq - 6, y + 4, f"{i * 0.2:.1f}", 10.5, "end")]
    for epoca in [1, *range(10, n + 1, 10)]:
        p.append(_texto(punto(epoca - 1)[0], abajo + 16, str(epoca), 10.5, "middle"))
    camino = " ".join(f"{'M' if k == 0 else 'L'}{punto(k)[0]:.1f},{punto(k)[1]:.1f}" for k in range(n))
    p.append(f'<path d="{camino}" fill="none" stroke="{AZUL}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
    (x0, y0), (x1, y1) = punto(0), punto(n - 1)
    p += [_punto(x0, y0, 4, AZUL, 1.5), _punto(x1, y1, 4, AZUL, 1.5), _texto(x0 + 8, y0 + 2, f"{valores[0]:.2f}", 11, color=TINTA),
          _texto(x1, y1 - 10, f"{valores[-1]:.2f}", 11, "end", TINTA),
          _texto((izq + der) / 2, abajo + 34, "Época", 11, "middle"), _texto(4, 12, "Pérdida", 11)]
    return _svg(ancho, alto, p, f"La pérdida de la red baja de {valores[0]:.2f} en la época 1 a {valores[-1]:.2f} en la {n}")


def _bloque(n: int, x0: float, abajo: float, columnas: int, paso: float, hacia: int, color: str, r: float) -> list[str]:
    """`n` puntos en una cuadrícula que se llena de abajo hacia arriba, desde x0 hacia la derecha (1) o la izquierda (−1)."""
    return [_punto(x0 + hacia * paso * (k % columnas), abajo - paso * (k // columnas), r, color) for k in range(n)]


def evidencia(rec: dict, umbral: float = 9.0) -> str | None:
    """Dos carriles con las mismas fotos, al derecho y en espejo. A la izquierda, las que no juntaron nada de evidencia;
    en medio, las que juntaron de 0 a 60 ceros, cada una en su lugar; a la derecha, las que pasaron de 60."""
    derecho = [(f["evidencia"], f["reconocida"]) for g in ("reales", "examen") for f in rec.get(g, {}).get("lista", [])
               if "evidencia" in f]
    espejo = [(v, False) for v in rec.get("espejo", {}).get("fotos", {}).get("evidencias", [])]
    if not derecho or not espejo:
        return None
    ancho, paso, r, tope, carril = 680, 8.4, 3.4, 60, 112
    eje0, eje1 = 232, 512   # de 0 a 60

    def x(v):
        return eje0 + v / tope * (eje1 - eje0)

    p, y = [], 34
    for nombre, fotos in ((f"Al derecho ({len(derecho)} fotos)", derecho), (f"En espejo ({len(espejo)} fotos)", espejo)):
        abajo = y + carril
        nada = [f for f in fotos if f[0] < 0.05]
        muchas = [f for f in fotos if f[0] > tope]
        medio = sorted(f for f in fotos if 0.05 <= f[0] <= tope)
        si = sum(ok for _, ok in fotos)
        p += [_texto(4, y, nombre, 12.5, color=TINTA, peso=600), _linea(4, abajo + 6, ancho - 4, abajo + 6)]
        p += _bloque(len(nada), eje0 - 26, abajo, 24, paso, -1, GRIS, r)
        p += _bloque(len(muchas), eje1 + 24, abajo, 17, paso, 1, AZUL, r)
        puestos: list[tuple[float, float]] = []
        for v, ok in medio:   # si dos quedan encimados, el segundo sube un lugar
            yy = abajo
            while any(abs(x(v) - a) < paso * 0.95 and abs(yy - b) < 1 for a, b in puestos):
                yy -= paso
            puestos.append((x(v), yy))
            p.append(_punto(x(v), yy, r, AZUL if ok else GRIS))
        no = len(fotos) - si
        alto_nada = paso * math.ceil(len(nada) / 24)
        p.append(_texto(eje0 - 22, abajo - alto_nada - 6, f"{no} no reconocidas", 12, "end", TINTA))
        if si:
            p.append(_texto(ancho - 6, abajo - paso * math.ceil(len(muchas) / 17) - 6, f"{si} reconocidas", 12, "end", TINTA))
        else:
            p.append(_texto(ancho - 6, abajo - 8, "ninguna reconocida", 12, "end", TINTA))
        y = abajo + 40
    fondo = y - 34
    p.insert(0, _linea(x(umbral), 42, x(umbral), fondo, TINTA_2, 1.5, 'stroke-dasharray="6 4"'))
    p.append(_texto(x(umbral) + 6, 46, "umbral para aceptar: 9 ceros", 11.5))
    p += [_texto(eje0 - 26, fondo + 16, "0", 11, "middle"), _texto(eje1 + 24 + 8 * paso, fondo + 16, "más de 60", 11, "middle")]
    p += [_texto(x(v), fondo + 16, str(v), 11, "middle") for v in (9, 20, 40, 60)]
    p.append(_texto(ancho / 2, fondo + 36, "Evidencia: cuántos ceros tiene «tantas veces más probable que la casualidad»", 11.5, "middle"))
    return _svg(ancho, int(fondo + 44), p, f"De {len(derecho)} fotos al derecho se reconocen {sum(ok for _, ok in derecho)}; "
                f"de las mismas en espejo, ninguna pasa del umbral")


def todas() -> dict[str, Path]:
    """Dibuja las que se puedan con las métricas que haya."""
    def lee(nombre):
        ruta = GEN / f"{nombre}.json"
        return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    seg, rec = lee("segmentacion"), lee("reconocimiento")
    dibujos = dict(sobreajuste=sobreajuste(seg), perdida=perdida(seg)) if seg.get("modelos") else {}
    dibujos["evidencia"] = evidencia(rec)
    SALIDA.mkdir(parents=True, exist_ok=True)
    rutas = {}
    for nombre, svg in dibujos.items():
        (SALIDA / f"{nombre}.svg").unlink(missing_ok=True)
        if svg:
            rutas[nombre] = SALIDA / f"{nombre}.svg"
            rutas[nombre].write_text(svg, encoding="utf-8")
    return rutas


if __name__ == "__main__":
    print("\n".join(str(r.relative_to(RAIZ)) for r in todas().values()))
