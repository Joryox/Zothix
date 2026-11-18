"""Toma capturas reales de la interfaz (Brave sin ventana) en modo claro, oscuro y celular."""
from __future__ import annotations

import subprocess
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parents[2]
SALIDA = RAIZ / "docs" / "generado" / "capturas"
BASE = "http://127.0.0.1:5173"


def navegador() -> str:
    for n in ("brave-browser", "google-chrome", "chromium"):
        r = subprocess.run(["which", n], capture_output=True, text=True).stdout.strip()
        if r:
            return r
    raise SystemExit("No hay navegador Chromium/Brave para tomar capturas")


def tomar(url: str, archivo: Path, ancho: int, alto: int) -> bool:
    cmd = [navegador(), "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
           f"--window-size={ancho},{alto}", "--virtual-time-budget=9000", f"--screenshot={archivo}", url,
           "--user-data-dir=/tmp/claude-1000/perfil-capturas"]
    subprocess.run(cmd, capture_output=True, timeout=120)
    return archivo.exists() and archivo.stat().st_size > 5000


def correr() -> list[str]:
    SALIDA.mkdir(parents=True, exist_ok=True)
    cands = httpx.get("http://127.0.0.1:8000/api/v1/candidatos?limite=5", timeout=30).json()
    cid = cands[0]["id"] if cands else 1
    paginas = {"panel": "/", "detalle": f"/candidato/{cid}", "plan": "/plan", "modelos": "/modelos"}
    hechas = []
    for clave, ruta in paginas.items():
        for modo, tema, (w, h) in (("oscuro", "oscuro", (1360, 1150)), ("claro", "claro", (1360, 1150)), ("movil", "oscuro", (390, 1500))):
            f = SALIDA / f"{clave}_{modo}.png"
            f.unlink(missing_ok=True)
            sep = "&" if "?" in ruta else "?"
            if tomar(f"{BASE}{ruta}{sep}tema={tema}", f, w, h):
                hechas.append(f.name)
    return hechas


if __name__ == "__main__":
    print(correr())
