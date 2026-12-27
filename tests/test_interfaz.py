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


def test_es_responsiva():
    assert "width=device-width" in (R / "frontend/index.html").read_text()
    css = (R / "frontend/src/styles/global.css").read_text()
    assert re.search(r"@media \(max-width: \d+px\)", css) and "minmax(" in css


def test_la_barra_fija_no_tapa_lo_que_se_lee():
    """Al terminar el análisis la página baja sola al resultado: sin este espacio, la barra tapaba el mensaje (en un
    celular de 360 px, 96 px). La barra mide 113 px de alto en el celular y 67 en la computadora, con su margen."""
    css = (R / "frontend/src/styles/global.css").read_text(encoding="utf-8")
    libre = [int(v) for v in re.findall(r"html \{ scroll-padding-top: (\d+)px; \}", css)]
    assert len(libre) == 2 and libre[0] >= 113 and libre[1] >= 67


def test_son_6_pantallas_y_ninguna_de_la_version_5():
    """Inicio, Apuntar, Analizar, Planetario, Cómo funciona y Fotos de entrenamiento (más el admin de Django)."""
    paginas = sorted(f.stem for f in (R / "frontend/src/pages").glob("*.tsx"))
    assert paginas == ["Analizar", "Apuntar", "ComoFunciona", "Entrenamiento", "Inicio", "Planetario"]
    app = (R / "frontend/src/App.tsx").read_text()
    for ruta in ("/apuntar", "/analizar", "/planetario", "/como-funciona", "/entrenamiento"):
        assert f'path="{ruta}"' in app
    for f in (R / "frontend/src").rglob("*.ts*"):
        txt = f.read_text().lower()
        assert "supernova" not in txt and "alerce" not in txt and "rubin" not in txt, f


def test_se_llama_sothix_en_espanol():
    for archivo in ("frontend/index.html", "frontend/public/manifest.webmanifest"):
        txt = (R / archivo).read_text(encoding="utf-8")
        assert "SothiX · Descubre qué estás viendo en el cielo" in txt and "Space Object" not in txt


def test_el_servidor_calcula_y_el_navegador_solo_dibuja():
    """La interfaz no reconoce estrellas: solo envía la foto a /analisis y dibuja la respuesta."""
    for f in (R / "frontend/src").rglob("*.ts*"):
        txt = f.read_text()
        assert "KDTree" not in txt and "kabsch" not in txt.lower() and "detectar(" not in txt, f
    assert 'enviarArchivos<Resultado>("/analisis"' in (R / "frontend/src/pages/Analizar.tsx").read_text()


def test_secretos_fuera_de_git():
    assert ".env" in (R / ".gitignore").read_text().splitlines()
    ej = (R / ".env.example").read_text()
    assert "__GENERAR__" in ej
    assert not re.search(r"PASSWORD=(?!__GENERAR__)\S+", ej)
    out = subprocess.run(["git", "-C", str(R), "ls-files", ".env"], capture_output=True, text=True).stdout
    assert out.strip() == ""
