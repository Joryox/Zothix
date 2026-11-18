"""Comprobaciones estáticas de requisitos no funcionales de la interfaz y del repositorio."""
import re
import subprocess
from pathlib import Path

R = Path(__file__).resolve().parents[1]


def test_respeta_reducir_movimiento():
    css = (R / "frontend/src/styles/global.css").read_text()
    assert "prefers-reduced-motion: reduce" in css and "animation-duration: .001ms" in css
    app = (R / "frontend/src/App.tsx").read_text()
    assert "reducedMotion=" in app and '"user"' in app  # por defecto sigue la preferencia del sistema
    assert "prefers-reduced-motion" in (R / "frontend/src/components/Cielo.tsx").read_text()


def test_es_responsiva():
    assert "width=device-width" in (R / "frontend/index.html").read_text()
    css = (R / "frontend/src/styles/global.css").read_text()
    assert re.search(r"@media \(max-width: \d+px\)", css) and "minmax(" in css


def test_no_hay_codigo_de_reporte_externo():
    for f in (R / "backend/sothix").rglob("*.py"):
        txt = f.read_text().lower()
        assert "wis-tns" not in txt and "minorplanetcenter" not in txt, f


def test_secretos_fuera_de_git():
    assert ".env" in (R / ".gitignore").read_text().splitlines()
    ej = (R / ".env.example").read_text()
    assert "__GENERAR__" in ej
    assert not re.search(r"PASSWORD=(?!__GENERAR__)\S+", ej)
    out = subprocess.run(["git", "-C", str(R), "ls-files", ".env"], capture_output=True, text=True).stdout
    assert out.strip() == ""
