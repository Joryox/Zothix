# Instalación de SothiX para el equipo

Guía para levantar el proyecto en tu computadora y trabajar en equipo con git.
Tiempo estimado la primera vez: **30–60 minutos** (casi todo es descarga).

> **Importante:** el proyecto está pensado para **Linux**. En **Windows** se usa **WSL2** (Ubuntu dentro de Windows). En **Mac** funciona casi todo, pero Oracle en Docker puede dar problemas con chips M1/M2/M3 (ver «Problemas comunes»).

## 0. Requisitos según tu sistema

### Linux (Ubuntu/Debian)
```bash
sudo apt update && sudo apt install -y git make curl
# Docker: https://docs.docker.com/engine/install/ubuntu/  (y añade tu usuario al grupo docker)
sudo usermod -aG docker $USER      # cierra sesión y vuelve a entrar
# uv (gestor de Python; instala solo Python 3.13)
curl -LsSf https://astral.sh/uv/install.sh | sh
# Node 20+
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash - && sudo apt install -y nodejs
```
Cierra y abre la terminal después de instalar `uv`.

### Windows (con WSL2)
1. Abre **PowerShell como administrador** y ejecuta `wsl --install -d Ubuntu`. Reinicia y crea tu usuario de Ubuntu.
2. Instala **Docker Desktop** y activa *Settings → Resources → WSL integration → Ubuntu*.
3. Abre la terminal **Ubuntu** y sigue los pasos de Linux de arriba (sin Docker Engine: ya lo da Docker Desktop).
4. **Clona y trabaja DENTRO de Ubuntu** (`cd ~`), nunca en `/mnt/c/...`: ahí es muy lento y se rompen los scripts.
5. Para editar con VS Code: instala la extensión *WSL* y desde la terminal de Ubuntu ejecuta `code .`

### Mac
Instala [Homebrew](https://brew.sh), luego `brew install git make uv node@20` y Docker Desktop. Si tu Mac es de chip Apple, Oracle puede no arrancar bien; en ese caso pide a tu compañero que use la base de datos desde su equipo o usa una máquina Linux.

## 1. Descargar el proyecto

Acepta primero la invitación de GitHub (correo o https://github.com/Joryox/Zothix/invitations). Luego:

```bash
git clone https://github.com/Joryox/Zothix.git
cd Zothix
```

Para subir cambios, GitHub pide **un token** en lugar de contraseña:
GitHub → Settings → Developer settings → Personal access tokens → *Tokens (classic)* → permiso `repo`.
Cuando `git push` pida *Password*, pega el token (nunca se comparte ni se sube al repo).

## 2. Levantar el sistema (en orden)

```bash
make env          # crea tu .env con contraseñas aleatorias (solo tuyas, nunca se sube)
make oracle-up    # baja y enciende Oracle en Docker (la 1ª vez: varios GB y 3–10 min)
make install      # dependencias de Python y de Node
make db-init      # crea los usuarios de la base
make migrate      # crea las tablas (motor de IA con Alembic y web con Django)
make admin        # crea TU usuario del admin de Django (te pide nombre y contraseña)
make db-lector    # permisos de solo lectura
make ingest       # descarga una muestra REAL de datos de ALeRCE (tarda; es normal)
make entrenar     # entrena los modelos (unos minutos en CPU)
make candidatos   # el agente prioriza qué objetos revisar
make usuario-demo # cuenta de demostración
make demo         # arranca API e interfaz
```

Abre: **http://127.0.0.1:5173** (interfaz), http://127.0.0.1:8000/api/docs (API) y http://127.0.0.1:8000/api/admin/ (admin de Django, con el usuario de `make admin`).
**Variante con Docker (Linux):** en lugar de `make demo`, `make docker-app` construye y enciende la API y la interfaz en contenedores (la primera vez tarda unos minutos) → http://127.0.0.1:8080. Se apagan con `make docker-app-down`.

**Desde el celular** (brújula, giroscopio y GPS en «Mira tu cielo»): con la API encendida, en lugar de `make web` usa `make web-celular`, abre en el celular (misma red) la dirección *Network* que imprime Vite (`https://…:5173`) y acepta el aviso del certificado propio. La API sigue escuchando solo en tu computadora.

**Desde cualquier celular, aunque no esté en tu red:** con `make api` encendida, `make celular` compila la interfaz, la sirve en 127.0.0.1:4173 y abre un túnel temporal de Cloudflare: imprime una dirección `https://….trycloudflare.com` y un QR. Solo sale la interfaz y `/api/v1` (el admin no). Cualquiera con el enlace entra mientras esté encendido; Ctrl+C lo apaga.

Para apagar: `scripts/apagar.sh`. Otro día, para volver a arrancar: `make oracle-up && make demo`.

La contraseña de la cuenta demo está en tu `.env` (`DEMO_USER` / `DEMO_PASSWORD`).

### ¿Por qué los datos no son idénticos a los de mi compañero?
Los datos y los modelos entrenados **no están en el repositorio** (pesan, y los datos vienen de una API pública con sus propias condiciones). Cada quien los descarga con `make ingest` y los entrena con `make entrenar`, así que tendrás una muestra parecida, no igual. El **código sí es exactamente el mismo**.

## 3. Trabajo en equipo con git

```bash
git pull                         # SIEMPRE antes de empezar: trae lo último
git switch -c mi-cambio          # (recomendado) trabaja en tu propia rama
# ... editas ...
git add -A
git commit -m "qué hice, en una línea"
git push -u origin mi-cambio     # sube tu rama
```
Luego abre un *Pull Request* en GitHub para que el otro lo revise, o únelo tú a `main` cuando estén de acuerdo.
Si git avisa de un **conflicto**, es que los dos editaron lo mismo: abran el archivo, quiten las marcas `<<<<<<<` y decidan juntos qué queda.

Antes de subir un cambio:
- `make test` y `make lint` en verde. Si cambias tablas, rutas o requisitos, corre también `make coherencia`.
- Documenta en el mismo cambio: `backend/docgen/contenido/` (el documento), `docs/fuentes/requisitos.yaml` y, si aplica, `CHANGELOG.md`.
- Mensajes de commit en español y en una línea: `feat(...)`, `fix(...)`, `docs(...)`.

### Reglas de seguridad (el repo es PÚBLICO)
- **Nunca** subas `.env`, contraseñas, tokens ni PDF con credenciales. `.env` ya está ignorado: no lo fuerces con `git add -f`.
- Antes de cada `git push`, mira qué sube con `git status` y `git diff --stat`.
- Si subes un secreto por error: **cámbialo de inmediato** (borrar el commit no basta, ya fue público) y avisa al equipo.

## 4. Problemas comunes

| Síntoma | Solución |
|---|---|
| `permission denied` con docker | Falta el grupo: `sudo usermod -aG docker $USER` y reinicia la sesión. |
| `make oracle-up` no termina | La primera vez tarda. Mira el avance: `docker logs -f oracle23c`. Necesita ~4 GB de RAM libres para Docker. |
| `pull access denied` al bajar Oracle | Crea cuenta gratis en container-registry.oracle.com, acepta los términos y ejecuta `docker login container-registry.oracle.com`. |
| `uv: command not found` | Cierra y abre la terminal, o ejecuta `export PATH=$HOME/.local/bin:$PATH`. |
| La API deja de responder después de cambiar código (con `--reload`) | `--reload` espera a que se cierren las conexiones abiertas y la página «En vivo» mantiene una abierta siempre. Ctrl+C en la terminal de la API y vuelve a encenderla; para presentar usa `make api` (sin `--reload`). |
| Puerto 1521, 8000 o 5173 ocupado | Cierra lo que lo use (`scripts/apagar.sh`) o `fuser -k 8000/tcp`. |
| Scripts con `\r: command not found` (Windows) | Clonaste fuera de WSL. Vuelve a clonar dentro de Ubuntu (`cd ~`). |
| `make ingest` falla o va lento | ALeRCE limita las peticiones; vuelve a correrlo, es repetible. |
| `ORA-00942` o «no such table» en el admin | Faltó la parte de Django: corre `make migrate` otra vez (es repetible). |
| Aviso «Funcionando con datos locales» | ALeRCE no responde o no tienes internet. Todo sigue funcionando con lo guardado; revisa también que `.env` no tenga `SOTHIX_SIN_RED=1`. |
| Mac con chip Apple: Oracle no arranca | La imagen de Oracle es para Intel/AMD. Usa Linux/WSL o conéctate a la base de otra persona. |
