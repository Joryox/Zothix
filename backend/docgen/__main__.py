"""python -m docgen [--pruebas] [--capturas] [--entrega] [--guia] [--solo-pdf]
(sin banderas: diagramas, imágenes de los 5 pasos y PDF)"""
import argparse
from pathlib import Path

from docgen import diagramas, documento

RAIZ = Path(__file__).resolve().parents[2]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pruebas", action="store_true")
    ap.add_argument("--capturas", action="store_true")
    ap.add_argument("--guia", action="store_true")
    ap.add_argument("--entrega", action="store_true")
    ap.add_argument("--solo-pdf", action="store_true")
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
        from docgen import pasos
        pasos.generar()
    r = documento.construir(RAIZ / "Entrega_SothiX" / "Documentacion_SothiX.pdf")
    (RAIZ / "docs" / "generado" / "ultimo_pdf.txt").write_text(str(r))
    print(r)


if __name__ == "__main__":
    main()
