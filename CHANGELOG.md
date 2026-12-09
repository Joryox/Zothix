# Historial de cambios

## 4.0 · 10-dic-2026
- **Django**: la capa web pasa de FastAPI a Django 5.2 + Django Ninja (mismas rutas y mismo JSON). Admin de Django de solo lectura en `/api/admin/`.
- **«Mira tu cielo»** (ciencia ciudadana): foto del cielo → EXIF → cielo calculado sin internet → estrellas detectadas e índice de cielo oscuro con lógica difusa. Se guarda la observación con consentimiento, nunca la foto.
- **Autosuficiencia**: modo sin red, imagen del cielo con respaldo al recorte local, réplica de alertas guardadas, `/api/v1/salud/detalle` y aviso de «datos locales». `make precargar-cielo` y `make respaldo`.
- **Interfaz más sencilla**: portada nueva con una sola acción («📷 Mira tu cielo»); la barra baja de 7 entradas a 3 (Mira tu cielo, Supernovas, Pregúntale) y el resto queda en «Más» en tres grupos. El panel pasa a `/panel`. Botón de cámara en celulares; guía de bienvenida y modo presentación empiezan por «Mira tu cielo».
- **Brújula, giroscopio y GPS del celular** en «Mira tu cielo» (RF-36): al tomar la foto con la cámara se envían el rumbo (matriz de rotación con alfa, beta y gama), la ubicación y la hora; se marcan las constelaciones y objetos en esa dirección. `make web-celular` sirve la interfaz por HTTPS en la red local.
- Arreglo: posición de la Luna (GCRS en lugar de ICRS).
- Especificaciones por frente en `specs/`; requisitos RF-30 a RF-35.

## 3.1 · 18-nov-2026
- Alertas de Rubin vía ALeRCE, red de visión reentrenada para Rubin, guía personal con navegación del código.

## 3.0
- Centro de control en vivo (SSE), explorador del cielo, galería de agujeros negros, «Pregúntale a SothiX» sin modelo de lenguaje.

## 2.0
- Interfaz en lenguaje claro, «Cómo piensa SothiX», sesión y revisión humana.

## 1.0
- Ingesta de ZTF, 15 tablas en Oracle, red convolucional, bosque aleatorio, Isolation Forest, agente y planificador.
