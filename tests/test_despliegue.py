"""Comprobaciones del despliegue en el servidor (deploy/): qué se publica a internet, qué no y dónde van los secretos."""
import re
import subprocess
from pathlib import Path

import yaml

R = Path(__file__).resolve().parents[1]
COMPOSE = yaml.safe_load((R / "deploy/docker-compose.yml").read_text())
SERVICIOS = COMPOSE["services"]


def test_son_tres_contenedores_que_se_levantan_solos():
    assert set(SERVICIOS) == {"oracle", "api", "web"}
    assert all(s["restart"] == "unless-stopped" for s in SERVICIOS.values())
    assert SERVICIOS["api"]["depends_on"]["oracle"]["condition"] == "service_healthy"
    assert all("healthcheck" in SERVICIOS[s] for s in ("oracle", "api"))


def test_solo_caddy_sale_a_internet():
    """El servidor web publica 80 y 443; la API no publica nada; Oracle solo escucha dentro de la máquina."""
    assert sorted(SERVICIOS["web"]["ports"]) == ["443:443", "80:80"]
    assert "ports" not in SERVICIOS["api"]
    assert all(p.startswith("127.0.0.1:") for p in SERVICIOS["oracle"]["ports"])
    caddy = (R / "deploy/Caddyfile").read_text()
    assert "{$DOMINIO}" in caddy and re.search(r"handle /api/\*\s*\{[^}]*\{[^}]*\}\s*reverse_proxy api:8000", caddy)


def test_las_contrasenas_solo_viven_en_el_env_del_servidor():
    texto = (R / "deploy/docker-compose.yml").read_text()
    for clave, valor in SERVICIOS["oracle"]["environment"].items():
        assert valor.startswith("${"), clave   # todas salen del .env del servidor
    assert SERVICIOS["api"]["env_file"] == "../.env"
    assert not re.search(r"(?i)(password|clave|pwd)\s*[:=]\s*[\"']?[A-Za-z0-9]{8,}", texto.replace("${", ""))
    ignorados = (R / ".gitignore").read_text().splitlines()
    assert "deploy/servidor.env" in ignorados and "*.pem" in ignorados
    ejemplo = (R / "deploy/servidor.env.example").read_text()
    assert "PASSWORD" not in ejemplo and "BEGIN" not in ejemplo
    out = subprocess.run(["git", "-C", str(R), "ls-files", "deploy/servidor.env", "*.pem"], capture_output=True, text=True)
    assert out.stdout.strip() == ""


def test_la_api_no_corre_como_administrador_y_no_lleva_secretos_en_la_imagen():
    docker = (R / "deploy/Dockerfile.api").read_text()
    assert re.search(r"^USER sothix$", docker, re.M)
    ignorar = (R / ".dockerignore").read_text().splitlines()
    assert {".env", "deploy/servidor.env", "*.pem", "guia_personal", "datos"} <= set(ignorar)


def test_al_arrancar_migra_y_carga_lo_que_falta():
    inicio = (R / "deploy/iniciar_api.sh").read_text()
    pasos = ["migrate --noinput", "cargar_catalogo", "importar_fotos", "usuario_demo", "exec uvicorn"]
    posiciones = [inicio.index(p) for p in pasos]
    assert posiciones == sorted(posiciones)
    usuarios = (R / "deploy/oracle/01_usuarios.sh").read_text()
    assert "create user ${SOTHIX_USUARIO}" in usuarios and "create user ${LECTOR_USUARIO}" in usuarios
