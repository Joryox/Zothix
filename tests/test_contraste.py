"""WCAG AA (4.5:1) en modo claro y oscuro, incluso sobre el vidrio translúcido."""
import re
from pathlib import Path

CSS = (Path(__file__).resolve().parents[1] / "frontend/src/styles/tokens.css").read_text()


def bloque(nombre):
    m = re.search(rf'{nombre}[^{{]*\{{(.*?)\}}', CSS, re.DOTALL)
    return dict(re.findall(r"--([\w-]+):\s*([^;]+);", m.group(1)))


def rgba(v):
    v = v.strip()
    if v.startswith("#"):
        h = v[1:]
        h = "".join(c * 2 for c in h) if len(h) == 3 else h
        return [int(h[i:i + 2], 16) for i in (0, 2, 4)] + [1.0]
    n = [float(x) for x in re.findall(r"[\d.]+", v)]
    return n[:3] + [n[3] if len(n) > 3 else 1.0]


def sobre(fg, bg):
    a = fg[3]
    return [fg[i] * a + bg[i] * (1 - a) for i in range(3)] + [1.0]


def lum(c):
    f = [(x / 255) ** 2.2 if x / 255 <= 0.03928 else ((x / 255 + 0.055) / 1.055) ** 2.4 for x in c[:3]]
    f = [(x / 255 / 12.92) if x / 255 <= 0.03928 else (((x / 255) + 0.055) / 1.055) ** 2.4 for x in c[:3]]
    return 0.2126 * f[0] + 0.7152 * f[1] + 0.0722 * f[2]


def razon(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def prueba(modo):
    t = bloque(':root, :root\\[data-theme="dark"\\]' if modo == "dark" else ':root\\[data-theme="light"\\]')
    bg = rgba(t["bg"])
    superficies = {"bg": bg, "vidrio": sobre(rgba(t["surface"]), bg), "vidrio fuerte": sobre(rgba(t["surface-strong"]), bg)}
    for nombre, fondo in superficies.items():
        for tinta in ("text", "text-muted", "accent", "ok", "warn", "bad"):
            r = razon(sobre(rgba(t[tinta]), fondo), fondo)
            assert r >= 4.5, f"{modo}: {tinta} sobre {nombre} = {r:.2f}"
    assert razon(rgba(t["accent-ink"]), rgba(t["accent"])) >= 4.5


def test_contraste_oscuro():
    prueba("dark")


def test_contraste_claro():
    prueba("light")
