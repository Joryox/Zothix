"""Toma capturas reales de la interfaz (Brave sin ventana) en modo claro, oscuro y celular."""
from __future__ import annotations

import subprocess
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parents[2]
SALIDA = RAIZ / "docs" / "generado" / "capturas"
BASE = "http://127.0.0.1:5173"


def tomar(url: str, archivo: Path, ancho: int, alto: int) -> bool:
    """Firefox sin ventana. El modo ?captura=1 retiene la carga ~5 s para fotografiar ya con datos."""
    subprocess.run(["firefox", "--headless", f"--window-size={ancho},{alto}", "--screenshot", str(archivo), url],
                   capture_output=True, timeout=180)
    return archivo.exists() and archivo.stat().st_size > 5000


def correr() -> list[str]:
    SALIDA.mkdir(parents=True, exist_ok=True)
    cands = httpx.get("http://127.0.0.1:8000/api/v1/candidatos?limite=5", timeout=30).json()
    cid = cands[0]["id"] if cands else 1
    paginas = {"inicio": "/", "panel": "/panel", "detalle": f"/candidato/{cid}", "piensa": "/como-piensa", "mapa": "/mapa",
               "plan": "/plan", "modelos": "/modelos", "reto": "/reto", "glosario": "/glosario", "vivo": "/vivo", "explorador": "/explorador", "galeria": "/galeria", "preguntale": "/preguntale",
               "tucielo": "/tu-cielo"}
    hechas = []
    for clave, ruta in paginas.items():
        for modo, tema, (w, h) in (("oscuro", "oscuro", (1360, 1500)), ("claro", "claro", (1360, 1500)), ("movil", "oscuro", (390, 1700))):
            f = SALIDA / f"{clave}_{modo}.png"
            f.unlink(missing_ok=True)
            sep = "&" if "?" in ruta else "?"
            if tomar(f"{BASE}{ruta}{sep}tema={tema}&captura=1", f, w, h):
                hechas.append(f.name)
    return hechas


if __name__ == "__main__":
    print(correr())
