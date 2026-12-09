# Spec 02 · «Mira tu cielo» (RF-31, RF-32, RF-33)

## Spec
**Preguntas:** «¿Qué puede ingresar el usuario a tu IA y a tu visión por computadora?» y «¿Cuál es el objetivo social?»
**Objetivo social:** ciencia ciudadana en México. Cualquier estudiante o club de astronomía sube una foto del cielo
tomada con su celular y aprende qué hay arriba; con su permiso, la observación (nunca la foto) alimenta un registro
de la calidad del cielo nocturno (contaminación lumínica), al estilo del programa Globe at Night. Funciona sin internet.

**Requisitos**
- **RF-31** El sistema debe leer de la foto la fecha, la hora y el lugar (metadatos EXIF), o pedirlos si faltan, y
  calcular sin conexión si era de día, crepúsculo o noche, dónde estaban el Sol y la Luna, qué constelaciones y qué
  objetos de SothiX estaban sobre el horizonte. Prueba: `tests/test_tu_cielo.py::test_metadatos_y_fase_del_cielo`.
- **RF-32** El sistema debe detectar las estrellas de la foto y medir el brillo del fondo con visión por computadora,
  y estimar con lógica difusa un índice de cielo oscuro, contrastándolo con lo calculado.
  Prueba: `tests/test_tu_cielo.py::test_detecta_estrellas_e_indice_difuso`.
- **RF-33** Con el consentimiento del usuario, el sistema debe guardar la observación en Oracle sin la foto y con el
  lugar redondeado a ~1 km. Prueba: `tests/test_tu_cielo.py::test_guarda_observacion_sin_foto`.

**Criterios de aceptación**
- Foto con EXIF completo → responde sin preguntar nada. Foto sin EXIF (WhatsApp) → 422 con `faltan: ["fecha", "lugar"]`
  y la interfaz los pide (fecha/hora y un lugar de una lista local).
- Respuesta en menos de 5 s con una foto de 12 MP, sin red. Límite 5 MB; tipos JPEG, PNG, WebP.
- La imagen marcada (estrellas detectadas en círculos) vuelve en la respuesta (PNG en base64, reducida), nunca se guarda.
- La pantalla dice sus límites: no identifica cada estrella de la foto; muestra qué hay en esa zona del cielo.

## Plan (interfaces fijas)
`backend/sothix/tu_cielo.py` (Python puro, sin Django), en tres pasos:
```python
@dataclass
class Metadatos:            # paso 1: ¿dónde y cuándo?
    fecha: datetime | None   # con zona horaria (OffsetTimeOriginal; si falta, America/Mexico_City)
    lat: float | None; lon: float | None; alt_m: float | None
    rumbo: float | None      # GPSImgDirection (brújula), grados
    focal_35mm: float | None # para estimar el campo de visión
    camara: str | None
    origen: str              # "exif" | "formulario" | "mixto"

def leer_metadatos(contenido: bytes) -> Metadatos
def calcular_cielo(fecha, lat, lon, alt_m=0, rumbo=None, campo_deg=None, objetos: list[dict] | None = None) -> dict
    # reusa sothix.cielo.noche(..., momento=fecha); constelaciones de frontend/public/datos/cielo_base.json
    # ("nombres": n, c, ra, dec); si hay rumbo, marca "en_tu_direccion" por azimut ± campo/2
def mirar_foto(contenido: bytes) -> dict        # paso 3: estrellas (x, y, brillo), n_estrellas, brillo_fondo (0-1),
                                                # aspecto ("cielo oscuro" | "cielo claro" | "nublado o con luz"), png marcada
def indice_oscuridad(n_estrellas: int, brillo_fondo: float, fase: str) -> dict
    # lógica difusa (trapecios como agente/motor.py:trapecio): pertenencias explicadas, índice 0-1 y categoría
    # ("urbano", "suburbano", "rural", "muy oscuro"); "coincide" = la foto concuerda con la fase calculada
def analizar(contenido: bytes, fecha=None, lat=None, lon=None, objetos=None) -> dict   # orquesta los tres pasos
```
- Lugares de la lista local: `backend/sothix/lugares.yaml` (ciudades de México, el TESH en Huixquilucan y los
  observatorios de San Pedro Mártir y Guillermo Haro con las coordenadas de `seed.py`).
- Rutas Django Ninja en `backend/sothix/api_tu_cielo.py`: `router = Router(tags=["Mira tu cielo"])`, se monta en `/v1`:
  - `POST /tu-cielo` (multipart: `foto`, opcionales `fecha` ISO local, `lat`, `lon`, `lugar`, `guardar`) → resultado.
    Exige la cabecera `X-SothiX: 1`. Guarda con el modelo Django `sothix_web.models.ObservacionCielo`.
  - `GET /tu-cielo/lugares` y `GET /tu-cielo/observaciones` (resumen para «Cielos de México»).
- Objetos de SothiX para el paso 2: candidatos con ra/dec y clase (consulta a `candidate`/`astro_object`) y los agujeros
  negros de `galeria.yaml`.
- Interfaz: `frontend/src/pages/TuCielo.tsx` (subir o arrastrar foto, consentimiento explícito, resultados en 3 tarjetas
  «¿Dónde y cuándo?», «¿Qué hay arriba?», «¿Qué tan oscuro está tu cielo?»), `enviarArchivos(FormData)` en `api.ts`,
  ruta y enlace en `App.tsx`. Fotos de ejemplo (sintéticas, con EXIF) en `frontend/public/ejemplos/`.

## Tareas
- [ ] `lugares.yaml`, `tu_cielo.py` con los cuatro pasos y docstrings que expliquen cada técnica.
- [ ] `api_tu_cielo.py` (validación de tamaño y tipo; respuesta 422 con `faltan`).
- [ ] `tests/test_tu_cielo.py` (fotos sintéticas generadas en la prueba con EXIF conocido).
- [ ] `TuCielo.tsx`, `api.ts`, `App.tsx`, ejemplos.

## Cómo se demuestra
Subir la foto de ejemplo de noche → «noche astronómica, 40 estrellas detectadas, cielo rural, sobre ti: Orión, Tauro…».
Subir una de día → «de día»; y una foto sin metadatos → la app pide la fecha y el lugar. Todo con el wifi apagado.
