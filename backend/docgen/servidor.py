"""Mide el servidor en línea (objetivo E4): que responda por HTTPS con un certificado válido, cuánto tarda en analizar
cada fotografía de ejemplo y que Oracle (puerto 1521) no se vea desde internet. Se ejecuta desde la computadora del
equipo, no desde el servidor, para medir lo mismo que vive un usuario:

    python -m docgen.servidor https://sothix.duckdns.org

Escribe docs/generado/servidor.json, que el documento usa para la tabla de objetivos. Sin argumento usa la variable
SOTHIX_SERVIDOR. No envía nada más que las fotografías públicas de frontend/public/ejemplos."""
from __future__ import annotations

import json
import os
import socket
import ssl
import sys
import time
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

import httpx

RAIZ = Path(__file__).resolve().parents[2]
EJEMPLOS = RAIZ / "frontend" / "public" / "ejemplos"
SALIDA = RAIZ / "docs" / "generado" / "servidor.json"
LIMITE_SEGUNDOS = 10.0


def _puerto_abierto(host: str, puerto: int, espera: float = 4.0) -> bool:
    try:
        with socket.create_connection((host, puerto), timeout=espera):
            return True
    except OSError:
        return False


def _certificado(host: str) -> dict:
    ctx = ssl.create_default_context()
    with socket.create_connection((host, 443), timeout=10) as s, ctx.wrap_socket(s, server_hostname=host) as t:
        cert = t.getpeercert()
    emisor = dict(x[0] for x in cert.get("issuer", ()))
    return dict(valido=True, emisor=emisor.get("organizationName", ""), vence=cert.get("notAfter", ""))


def medir(url: str) -> dict:
    url = url.rstrip("/")
    host = urlparse(url).hostname or ""
    out: dict = dict(fecha=date.today().isoformat(), url=url, limite_segundos=LIMITE_SEGUNDOS)
    out["certificado"] = _certificado(host)
    out["puertos"] = {str(p): _puerto_abierto(host, p) for p in (80, 443, 1521, 8000)}
    with httpx.Client(timeout=60, follow_redirects=False) as cli:
        r = cli.get(url.replace("https://", "http://", 1) + "/api/v1/salud")
        out["http_redirige_a_https"] = r.status_code in (301, 302, 307, 308) and \
            r.headers.get("location", "").startswith("https://")
        r = cli.get(url + "/api/v1/salud")
        out["salud"] = dict(estado=r.status_code, cuerpo=r.json() if r.status_code == 200 else None)
        out["cabeceras"] = {k: r.headers.get(k) for k in ("strict-transport-security", "x-content-type-options")}
        fotos = []
        for p in sorted(EJEMPLOS.glob("*.jpg")):
            inicio = time.perf_counter()
            r = cli.post(url + "/api/v1/analisis", headers={"X-SothiX": "1"},
                         files={"foto": (p.name, p.read_bytes(), "image/jpeg")})
            total = time.perf_counter() - inicio
            cuerpo = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
            fotos.append(dict(foto=p.name, estado=r.status_code, segundos_total=round(total, 2),
                              segundos_servidor=cuerpo.get("segundos"), reconocida=cuerpo.get("reconocida"),
                              modo=cuerpo.get("modo")))
    out["fotos"] = fotos
    out["segundos_max"] = max((f["segundos_total"] for f in fotos), default=None)
    out["cumple"] = bool(out["certificado"]["valido"] and out["salud"]["estado"] == 200 and not out["puertos"]["1521"]
                         and not out["puertos"]["8000"] and fotos and all(f["estado"] == 200 for f in fotos)
                         and out["segundos_max"] < LIMITE_SEGUNDOS)
    return out


if __name__ == "__main__":
    destino = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("SOTHIX_SERVIDOR", "")
    if not destino.startswith("https://"):
        raise SystemExit("Uso: python -m docgen.servidor https://<dominio>")
    res = medir(destino)
    SALIDA.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))
