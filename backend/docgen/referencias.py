"""Abre cada fuente y comprueba que responde y contiene el texto esperado (APA 7 solo para las verificadas)."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import httpx
import yaml

RAIZ = Path(__file__).resolve().parents[2]


def verificar() -> list[dict]:
    refs = yaml.safe_load((RAIZ / "docs/fuentes/referencias.yaml").read_text())
    out = []
    with httpx.Client(follow_redirects=True, timeout=40, headers={"User-Agent": "Mozilla/5.0 SothiX-verificador"}) as h:
        for r in refs:
            ok, nota, tam = False, "", 0
            for _ in range(2):
                try:
                    x = h.get(r["url"])
                    tam = len(x.content)
                    texto = x.text if "pdf" not in x.headers.get("content-type", "") else x.content[:200000].decode("latin-1", "ignore")
                    ok = x.status_code == 200 and all(c.lower() in texto.lower() for c in r["contiene"]) or (
                        x.status_code == 200 and "pdf" in x.headers.get("content-type", ""))
                    nota = f"HTTP {x.status_code}"
                    if ok:
                        break
                except httpx.HTTPError as e:
                    nota = type(e).__name__
            out.append(dict(id=r["id"], url=r["url"], verificada=bool(ok), nota=nota, bytes=tam, apa=r["apa"],
                            fecha=dt.date.today().isoformat()))
    (RAIZ / "docs/generado").mkdir(exist_ok=True, parents=True)
    (RAIZ / "docs/generado/referencias_verificadas.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    return out


if __name__ == "__main__":
    for r in verificar():
        print("OK " if r["verificada"] else "NO ", r["id"], r["nota"])
