"""python -m docgen [--pruebas] [--capturas] [--entrega] [--guia] [--sin-red]  (sin banderas: arma el PDF)"""
import argparse
import json
import os
from pathlib import Path

from docgen import diagramas, documento, referencias

RAIZ = Path(__file__).resolve().parents[2]
VERIFICADAS = RAIZ / "docs" / "generado" / "referencias_verificadas.json"


def verificar_referencias(sin_red: bool = False) -> str:
    """Verifica las referencias en línea SIN perder lo ya verificado.
    Sin red (bandera --sin-red, SOTHIX_SIN_RED=1 o arXiv no responde) no se toca el JSON: el PDF usa la última
    verificación buena. Con red, si una fuente falla hoy pero ya estaba verificada, se conserva esa verificación
    (una caída momentánea de un sitio no debe borrar una referencia del documento)."""
    if sin_red or os.environ.get("SOTHIX_SIN_RED", "").lower() in ("1", "true", "si", "sí"):
        return "referencias: sin red, se conservan las verificadas antes"
    import httpx
    try:  # comprobación rápida: si no hay red, no esperar 40 s por cada una de las referencias
        httpx.head("https://arxiv.org", timeout=5, follow_redirects=True)
    except httpx.HTTPError:
        return "referencias: no hay conexión, se conservan las verificadas antes"
    previas = {r["id"]: r for r in json.loads(VERIFICADAS.read_text())} if VERIFICADAS.exists() else {}
    nuevas = referencias.verificar()  # escribe el JSON con el resultado de hoy
    fusion, conservadas = [], 0
    for r in nuevas:
        vieja = previas.get(r["id"])
        if not r["verificada"] and vieja and vieja.get("verificada") and vieja.get("url") == r["url"]:
            fusion.append(dict(vieja, nota=f"{vieja['nota']} (hoy: {r['nota']}; se conserva la verificación del {vieja['fecha']})"))
            conservadas += 1
        else:
            fusion.append(r)
    VERIFICADAS.write_text(json.dumps(fusion, indent=1, ensure_ascii=False))
    ok = sum(r["verificada"] for r in fusion)
    return f"referencias: {ok}/{len(fusion)} verificadas ({conservadas} conservadas de una verificación anterior)"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pruebas", action="store_true")
    ap.add_argument("--capturas", action="store_true")
    ap.add_argument("--guia", action="store_true")
    ap.add_argument("--entrega", action="store_true")
    ap.add_argument("--solo-pdf", action="store_true")
    ap.add_argument("--sin-red", action="store_true", help="no verifica referencias en línea; conserva las ya verificadas")
    a = ap.parse_args()
    if a.pruebas:
        from docgen import pruebas
        print(pruebas.correr()["resumen"]); return
    if a.capturas:
        from docgen import capturas
        print(capturas.correr()); return
    if a.guia:
        from docgen import guia
        print("páginas de la guía:", guia.construir(RAIZ / "guia_personal" / "Guia_Personal_SothiX.pdf"))
        print("páginas de los comandos:", guia.construir_comandos(RAIZ / "guia_personal" / "Comandos_SothiX.pdf")); return
    if a.entrega:
        from docgen import entrega
        entrega.armar(); return
    if not a.solo_pdf:
        diagramas.todos()
        print(verificar_referencias(a.sin_red))
    r = documento.construir(RAIZ / "Entrega_SothiX" / "Documentacion_SothiX.pdf")
    (RAIZ / "docs" / "generado" / "ultimo_pdf.txt").write_text(str(r))
    print(r)


if __name__ == "__main__":
    main()
