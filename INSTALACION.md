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
make env            # crea tu .env con contraseñas aleatorias (solo tuyas, nunca se sube)
make oracle-up      # enciende Oracle en Docker (la 1.ª vez descarga 3.7 GB)
make install        # dependencias de Python y de Node
make db-init        # crea los usuarios SOTHIX y SOTHIX_LECTOR
make migrate        # crea las 12 tablas (migraciones de Django)
make db-lector      # permisos de solo lectura para SOTHIX_LECTOR
make catalogo       # carga 5 044 estrellas, 88 constelaciones y 741 líneas
make fichas         # carga las 37 fichas que explican cada cosa del cielo
make admin          # crea TU usuario del admin de Django (te pide nombre y contraseña)
make usuario-demo   # cuenta de demostración (para «Fotos de entrenamiento»)
make importar-fotos CARPETA=fotos_entrenamiento/wikimedia   # fotos libres con sus marcas de cielo
make entrenar       # entrena y compara los 3 modelos que separan el cielo (unos 25 minutos en CPU)
make demo           # arranca la API y la interfaz
```

Abre **http://127.0.0.1:5173** (interfaz), http://127.0.0.1:8000/api/docs (API) y http://127.0.0.1:8000/api/admin/ (admin de Django, con el usuario de `make admin`). Para probarlo sin foto propia, en «Analizar» elige el ejemplo «Orión y la Vía Láctea».

**Desde el celular en tu red** (cámara, brújula e inclinación): con la API encendida, en lugar de `make web` usa `make web-celular`, abre en el celular la dirección *Network* que imprime Vite (`https://…:5173`) y acepta el aviso del certificado propio. **Desde cualquier lugar** se usa el servidor de AWS, con HTTPS de verdad: [docs/despliegue.md](docs/despliegue.md).

Para apagar: `scripts/apagar.sh`. Otro día, para volver a arrancar: `make oracle-up && make demo`.

La contraseña de la cuenta demo está en tu `.env` (`DEMO_USER` / `DEMO_PASSWORD`).

Comandos útiles después:
- `make evaluar`: mide el reconocimiento con 300 cielos simulados (más 150 con techos) y las fotos reales; tarda de 10 a 15 minutos.
- `make sql`: consola de Oracle como `SOTHIX_LECTOR`; las consultas guiadas están en `scripts/sql/consultas.sql`.
- `make regenerar`: pruebas, diagramas, PDF, guía, entrega y coherencia, todo de una vez.

### ¿Por qué mis modelos no dan exactamente lo mismo que los de mi compañero?
El catálogo y las fotos de entrenamiento **sí están en el repositorio**, así que la base queda igual. Los modelos entrenados no se suben (pesan); cada quien los entrena con `make entrenar` y las cifras pueden variar en décimas. Para tener los mismos, uno los exporta (`manage.py exportar_modelos modelos.zip`) y el otro los importa (`manage.py importar_modelos modelos.zip`). El **código es exactamente el mismo**.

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
| Puerto 1521, 8000 o 5173 ocupado | Cierra lo que lo use (`scripts/apagar.sh`) o `fuser -k 8000/tcp`. |
| Scripts con `\r: command not found` (Windows) | Clonaste fuera de WSL. Vuelve a clonar dentro de Ubuntu (`cd ~`). |
| `ORA-00942` o «no such table» | Faltan las tablas: corre `make migrate` otra vez (es repetible). En `make sql`, corre antes `make db-lector`. |
| «No pude reconocer» con una foto buena | Necesita unas 10 estrellas visibles. Usa el modo noche con el celular apoyado, apunta lejos de focos y edificios, o toma la foto con «Apuntar al cielo», en el celular, para enviar también la dirección. |
| La separación del cielo confunde techos o árboles | Sin un modelo entrenado se usa la regla escrita a mano («Cómo funciona» dice cuál está activo). Corre `make importar-fotos CARPETA=fotos_entrenamiento/wikimedia` y `make entrenar`. |
| Mac con chip Apple: Oracle no arranca | La imagen de Oracle es para Intel/AMD. Usa Linux/WSL o conéctate a la base de otra persona. |
