# Cómo poner SothiX en internet (AWS + DuckDNS)

SothiX es un sistema **cliente-servidor**:

- **El servidor** es una máquina de Amazon (EC2) en internet. Corre tres contenedores de Docker:
  - **Oracle**: la base de datos.
  - **La API**: Django con uvicorn. Recibe la fotografía y hace los 5 pasos.
  - **Caddy**: el servidor web. Entrega la interfaz y pone HTTPS.
- **El cliente** es el navegador de cualquier computadora o celular. Descarga la interfaz (React) del servidor y la ejecuta. Solo envía la fotografía y dibuja el resultado que le devuelve el servidor.

Archivos que intervienen:

| Archivo | Para qué sirve |
|---|---|
| `deploy/docker-compose.yml` | Los tres contenedores del servidor y cómo se conectan |
| `deploy/Dockerfile.api` | Cómo se arma la API |
| `deploy/Dockerfile.web` | Cómo se arma la interfaz con Caddy |
| `deploy/Caddyfile` | Configuración de Caddy: HTTPS, interfaz y reenvío de `/api` |
| `deploy/iniciar_api.sh` | Lo que hace la API cada vez que enciende |
| `deploy/oracle/01_usuarios.sh` | Crea los usuarios de Oracle si faltan, cada vez que la base enciende |
| `scripts/desplegar.sh` | Administra el servidor desde tu computadora |
| `scripts/preparar_servidor.sh` | Deja lista una máquina nueva |

## 1. Cuenta de AWS (una sola vez, unos 15 minutos)

1. Entra a <https://aws.amazon.com/free> y crea la cuenta. Elige el **plan gratuito** (Free plan).
   - Pide una tarjeta solo para verificar.
   - Con el plan gratuito, AWS da créditos que se gastan antes que cualquier cobro.
2. Arriba a la derecha, elige la región **US East (N. Virginia) us-east-1**.
3. Protege la cuenta con **MFA**:
   - Menú de tu cuenta → *Security credentials* → *Assign MFA device*.
   - Usa una app de autenticación en el celular.
4. Crea una **alerta de gastos**:
   - *Billing and Cost Management* → *Budgets* → *Create budget*.
   - Elige un presupuesto mensual de **5 USD** con aviso a tu correo.
   - En *Billing* → *Credits* ves cuánto crédito te queda.

## 2. La máquina (unos 10 minutos)

1. **Llave para entrar por ssh.**
   - Ve a *EC2* → *Key pairs* → *Create key pair*.
   - Datos: nombre `sothix-aws`, tipo ED25519, formato `.pem`.
   - Guarda el archivo **fuera del proyecto**: `mv ~/Descargas/sothix-aws.pem ~/.ssh/ && chmod 400 ~/.ssh/sothix-aws.pem`
   - Nunca lo subas a git. `.gitignore` ya ignora los `*.pem`.
2. **La máquina.** Ve a *EC2* → *Launch instance* y llena:

   | Campo | Valor |
   |---|---|
   | Nombre | `sothix` |
   | Imagen (AMI) | **Ubuntu Server 24.04 LTS**, 64 bits (x86) |
   | Tipo | **m7i-flex.large** (2 vCPU, 8 GB; marcado como elegible del plan gratuito). Oracle necesita al menos 2 GB solo para él; en máquinas de 1 GB no cabe |
   | Key pair | `sothix-aws` |
   | Firewall (security group) | Crea uno nuevo con tres reglas (abajo) |
   | Disco | **40 GiB gp3** (unos 3 USD al mes, de los créditos). El sistema completo ocupa unos 25 GB, de los que 14 son la imagen de Oracle: con 30 también cabe, pero queda justo |

   Las tres reglas del firewall:
   - **SSH (22)** solo desde **My IP**. Si tu IP de casa cambia, actualiza esta regla.
   - **HTTP (80)** desde cualquier lugar.
   - **HTTPS (443)** desde cualquier lugar.

   **No abras el 1521 (Oracle).** La base solo se ve dentro del servidor.
3. **Dirección fija.**
   - Ve a *EC2* → *Elastic IPs* → *Allocate Elastic IP address*.
   - Después: *Actions* → *Associate* → elige la máquina `sothix`.
   - Anota la IP.

## 3. El dominio con DuckDNS (gratis, 5 minutos)

1. Entra a <https://www.duckdns.org> con tu cuenta de GitHub o de Google.
2. Crea un subdominio, por ejemplo `sothix` (queda `sothix.duckdns.org`). Si ya está ocupado, elige otro.
3. En *current ip* escribe la **IP elástica** y pulsa *update ip*.
   - Como la IP elástica no cambia, no hace falta nada más.
   - El *token* de DuckDNS es tuyo: no lo pongas en el proyecto.

## 4. Encender SothiX en el servidor (la primera vez, de 10 a 30 minutos)

En tu computadora, desde la carpeta del proyecto:

```bash
cp deploy/servidor.env.example deploy/servidor.env   # este archivo no va a git
nano deploy/servidor.env                             # SERVIDOR, LLAVE, DOMINIO y RAMA
git push -u origin v7                                # el servidor baja el código de GitHub
scripts/desplegar.sh preparar
```

`preparar` hace todo esto:

1. Instala Docker en el servidor.
2. Baja el proyecto de GitHub.
3. Crea el `.env` del servidor con contraseñas nuevas que solo existen allá.
4. Enciende los tres contenedores.

La primera vez:

1. Baja la imagen de Oracle (3.7 GB), que trae la base vacía ya creada. Es lo que más tarda.
2. Crea los usuarios `SOTHIX` y `SOTHIX_LECTOR`.
3. Crea las tablas.
4. Carga el catálogo (5 044 estrellas, 88 constelaciones y 741 líneas).
5. Importa las 93 fotos de entrenamiento de Wikimedia.
6. Pide el certificado HTTPS.

Después, dos pasos:

```bash
scripts/desplegar.sh modelos   # copia los modelos entrenados en tu computadora (los mismos del documento)
scripts/desplegar.sh admin     # crea tu usuario del admin de Django en el servidor
```

### Comprobar que quedó bien

| Qué | Cómo | Qué debe salir |
|---|---|---|
| El servidor responde | `curl https://sothix.duckdns.org/api/v1/salud` | `{"estado": "ok"}` |
| Qué hay en la base | `scripts/desplegar.sh estado` | Los 3 contenedores *healthy* o *running*, más el espacio libre en disco, los conteos y el modelo activo |
| Funciona desde fuera | Abre `https://sothix.duckdns.org` en el celular **con datos móviles** (sin wifi) y analiza una foto | El análisis completo |
| Oracle no se ve desde internet | `nc -zv -w 5 <IP elástica> 1521` | La conexión debe fallar |
| Se levanta solo | Reinicia la máquina desde la consola de EC2 y espera unos 3 minutos | Todo vuelve sin tocar nada |

## 5. El día a día

| Qué quieres hacer | Comando (en tu computadora) |
|---|---|
| Subir cambios | `git push` y luego `make desplegar` |
| Ver cómo está | `scripts/desplegar.sh estado` |
| Respaldo de la base del servidor | `make respaldo-servidor` (queda en `../Respaldos_Oracle/servidor_*.dmp`) |
| Regresar la base a un respaldo | En el servidor: `cd ~/sothix && scripts/restaurar.sh ~/respaldos/<archivo>.dmp` y luego `docker restart sothix_api` |
| Ver las tablas en DBeaver | `scripts/desplegar.sh tunel`. En DBeaver: `localhost`, puerto `15210`, servicio `FREEPDB1`, usuario `SOTHIX_LECTOR` |
| Modelos nuevos tras reentrenar | `make entrenar` en tu computadora y luego `scripts/desplegar.sh modelos` |
| Entrar al servidor | `ssh -i ~/.ssh/sothix-aws.pem ubuntu@sothix.duckdns.org` |

La contraseña de `SOTHIX_LECTOR` del servidor está en su `.env`:

```bash
ssh -i ~/.ssh/sothix-aws.pem ubuntu@sothix.duckdns.org grep ORACLE_READONLY sothix/.env
```

No la copies a ningún archivo del proyecto.

## 6. Costo y cómo apagarlo

- **Costo:** la m7i-flex.large cuesta unos **0.10 USD por hora** (unos 70 USD al mes), pagados con los créditos de la cuenta nueva. El disco y la IP elástica suman unos centavos al día.
- **Cuánto duran los créditos:** la cuenta nueva trae 100 USD. Con la máquina siempre encendida se gastan unos 2.50 USD al día, así que alcanzan para unos 39 días. El plan gratuito termina a los 6 meses o cuando se acaban los créditos, lo que pase primero ([preguntas frecuentes de AWS](https://aws.amazon.com/free/faqs/)). Revisa cuánto queda en *Billing* → *Credits*.
- **Después de la calificación:**
  - *EC2* → la máquina → *Instance state* → **Stop**. Deja de cobrar por hora; la base se conserva.
  - Si ya no la vas a usar, haz **Terminate** y libera la IP elástica (*Release*).
- **Plan B:** si AWS falla (registro o créditos), sirven los mismos archivos en otro servidor con Docker y 4 GB o más, por ejemplo Oracle Cloud Always Free. Solo cambia `deploy/servidor.env`.

## 7. Qué protege a cada parte

- **Contraseñas:** viven solo en el `.env` del servidor. Lo genera `scripts/gen_env.sh` y nunca va a git.
- **Oracle:** solo escucha en `127.0.0.1` dentro del servidor, y el firewall de AWS no abre el 1521.
- **La API:** no se publica; solo Caddy le habla por la red privada de Docker.
- **HTTPS en todo:** Caddy renueva el certificado solo. Django marca las cookies como seguras (`DOMINIO` en `.env`).
- **La fotografía que se analiza:** nunca se guarda. Del análisis solo queda el resultado en la tabla `analisis`.
- **SSH:** solo desde tu IP y con tu llave.
