# Pruebas y resultados

Este capítulo responde «¿cómo se sabe que funciona?». Hay dos tipos de comprobación: las **pruebas automáticas**, que revisan que cada parte haga lo que dice, y las **mediciones**, que dicen qué tan bien lo hace.

## Pruebas automáticas

Se ejecutan con `make test`: pytest para el servidor (con la base Oracle real) y Vitest para la interfaz. Cada requisito tiene al menos una prueba (anexo B).

{% if pruebas.resumen %}
{{ tabla("Resultado de las pruebas automáticas al generar este documento", ["Parte", "Pruebas", "Pasan", "Fallan", "Omitidas"], pruebas.resumen, clase="compacta") }}

{{ resumen_pruebas() }}
{% endif %}

Algunas pruebas importantes:

- **El análisis completo** (`tests/test_analisis.py` y `tests/test_api.py`): una foto simulada pasa por los 6 pasos y se reconoce; una foto real de un cielo totalmente negro también; una foto de día sin el Sol y un documento reciben el motivo por el que no sirven; si la brújula se equivoca mucho, se busca a ciegas; el resultado se guarda en Oracle sin la foto y el lugar solo con permiso, redondeado.
- **El reconocimiento** (`tests/test_reconocimiento.py`): cielos simulados se reconocen a ciegas, con brújula y aunque la foto esté recortada; puntos puestos al azar y cielos **en espejo** (que no existen) **no** se reconocen, y con pocas estrellas dice que no: el sistema no inventa.
- **La Luna** (`tests/test_cuerpos.py`): cada regla responde lo que debe; se encuentra dibujada en distintas fases, con zoom, quemada, junto a un techo y partida por una nube; una nube, una ventana y un letrero no pasan por ella; y si la brújula falla, la Luna la corrige.
- **El Sol** (`tests/test_cuerpos.py`): cada regla responde lo que debe; se reconoce en una foto simulada de día y una nube del mismo tamaño no pasa por él; si la cámara o la hora dicen que era de noche, no se menciona; y nunca se pide apuntarle.
- **La explicación** (`tests/test_explicacion.py`): en 12 situaciones distintas (sin fecha, sin lugar, de día, con la fecha equivocada, con pocas estrellas…), cada nombre y cada número tiene de dónde salir, las frases son cortas y la misma foto da siempre la misma respuesta.
- **La recomendación** (`tests/test_recomendacion.py`): recomienda lo que de verdad está arriba a esa hora, comparado con astropy; no repite lo que ya salió en la foto; las estrellas que «apuntan» sí apuntan, y con luz de ciudad no recomienda lo que brilla poco.
- **Las fichas** (`tests/test_fichas.py`): todas tienen fuente y 45 palabras o menos; lo que dicen pasa visto desde México, comprobado con el catálogo: los meses, la dirección y las figuras que usan como seña; ninguna se muestra sin que una persona la apruebe.
- **Apuntar** (`frontend/src/__tests__/apuntar.test.tsx` y `frontend/src/__tests__/sensores.test.ts`): la Luna, Júpiter y Marte caen en su lugar en una pantalla de celular; nada brinca al pasar de 359° a 0°; la flecha nunca lleva hacia el Sol; la foto lleva la dirección y la hora de ese instante; y la cámara se apaga al salir.
- **La ubicación** (`frontend/src/__tests__/foto.test.ts` y `tests/test_api.py`): el lugar que trae la foto se redondea antes de enviarla y no queda en los registros del servidor.
- **Los modelos** (`tests/test_segmentacion.py` y `tests/test_api.py`): aprenden con fotos de ejemplo, se guardan como bytes y se recuperan iguales; al variar una foto para entrenar, cada cuadrito conserva su etiqueta; las fotos de un mismo grupo nunca se reparten entre entrenamiento y prueba, y si alguien las reparte a mano, el comando no entrena.
- **El servidor de AWS** (`tests/test_despliegue.py`): solo Caddy publica puertos, la API no corre como administrador, los secretos solo viven en `.env`, los usuarios de Oracle se crean si faltan y el orden de arranque es el correcto.
- **Los modelos viajan al servidor tal cual** (`tests/test_api.py`): exportar e importar un modelo conserva sus bytes y sus métricas.

## Mediciones

Las cifras del capítulo 8 salen de estos comandos, que cualquiera puede repetir:

- `make entrenar` (`python manage.py entrenar_segmentacion`): entrena los modelos del paso 2 y los mide con las fotografías de prueba. Escribe `docs/generado/segmentacion.json`.
- `make evaluar` (`python manage.py evaluar`, semilla {{ rec.semilla|default(7) }}): mide el reconocimiento con {{ rec.simulados.casos if rec.get("simulados") else 300 }} cielos simulados, con las fotografías reales de examen y de desarrollo, y con todas ellas en espejo. Mide también si encuentra la Luna y el Sol, y si los confunde con otra cosa. Escribe `docs/generado/reconocimiento.json`.
- `python manage.py evaluar_explicacion` (también lo corre `make evaluar`): explica cada fotografía de desarrollo dos veces y busca nombres o números sin respaldo. Mide además qué tan fácil se lee y cuánto tarda. Escribe `docs/generado/explicacion.json`.
- `python manage.py entrenar_sol <carpeta>`: entrena las tres redes que reconocen el Sol y las mide con validación cruzada. Las fotos pesan 280 MB y no van en el proyecto; `tests/fotos/sol/aprendizaje.json` dice de dónde se baja cada una. Escribe `docs/generado/sol.json`.
- `python -m docgen.servidor https://<dominio>`: mide el servidor en línea desde fuera. Escribe `docs/generado/servidor.json`.

## El ensayo del despliegue

Antes de usar AWS, el 26 de diciembre de 2026 se ensayó el despliegue completo en la computadora del equipo: los mismos scripts y contenedores, una base vacía y solo 2 procesadores, los mismos que tiene la máquina de AWS.

| Qué se probó | Resultado |
|---|---|
| Encender todo desde cero (`scripts/desplegar.sh preparar`), con las imágenes ya descargadas | Responde por HTTPS en 2 min 31 s, con las tablas, el catálogo y las 93 fotos de entrenamiento ya cargados |
| Analizar 21 fotografías por HTTPS | 2.1 s de promedio; 5.0 s la más lenta |
| Subir una versión nueva (`make desplegar`) | 46 s; los datos quedan iguales |
| Apagar y encender los tres contenedores | Vuelven a responder solos en 25 s |
| Respaldar, borrar y cambiar datos a propósito, y restaurar | Las 19 tablas (9 del sistema y 10 de Django) quedaron como antes |

El ensayo encontró dos fallas que no se veían en la computadora de desarrollo, porque ahí la base ya existía: en una base nueva no se creaban los usuarios de Oracle, y al usuario `SOTHIX` le faltaba el permiso para respaldar. Las dos se corrigieron en `deploy/oracle/01_usuarios.sh`.

## Los objetivos, medidos

{{ tabla("Objetivos específicos: meta y resultado medido", ["Id", "Objetivo", "Meta", "Medido", "Resultado"], filas_obj(), clase="obj compacta") }}

{% if servidor.get("fotos") %}
{% for f in servidor.fotos %}- `{{ f.foto }}`: respuesta {{ f.estado }} en {{ "%.1f"|format(f.segundos_total) }} s ({{ f.segundos_servidor }} s dentro del servidor), {{ "reconocida" if f.reconocida else "no reconocida" }}.
{% endfor %}
{% endif %}

## Coherencia del documento con el sistema

`make coherencia` (`backend/docgen/coherencia.py`) revisa que este documento diga la verdad sobre el sistema:

- Las tablas de Oracle coinciden con los modelos de Django, y el diagrama entidad-relación tiene las mismas tablas y relaciones que Oracle.
- Cada columna de Oracle tiene su descripción en el diccionario de datos.
- Cada ruta de la API aparece en el documento, y cada ruta que nombran los diagramas de secuencia existe.
- Cada archivo que cita el documento existe, y cada requisito tiene su archivo y su prueba.
- Hay exactamente un objetivo general y cuatro específicos, y cada requisito apunta a uno de ellos.
- Hay captura de las 5 pantallas que se fotografían solas. «Apuntar» necesita la cámara y la brújula de un celular.
- No aparecen las frases confusas de la lista `PROHIBIDAS` (por ejemplo, decir que cada persona tiene «un cielo» propio, o usar «web» como sustantivo).
