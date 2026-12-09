# Spec 03 · Autosuficiencia (RF-34, RF-35)

## Spec
**Pregunta:** «¿Y si se cae ALeRCE, los observatorios o el servidor?»
**Respuesta del sistema:** lo externo solo sirve para *actualizar*. Si se cae, SothiX sigue con lo que ya tiene en
Oracle, lo dice en pantalla y no se queda esperando.

**Requisitos**
- **RF-34** Sin conexión, todas las páginas deben seguir funcionando con datos locales: la imagen del cielo cae al
  recorte guardado del objeto y «En vivo» reproduce alertas guardadas marcadas como «sin conexión».
  Prueba: `tests/test_autosuficiencia.py::test_sin_red_imagen_cae_a_recorte`.
- **RF-35** El sistema debe informar su estado: Oracle, modelos, cobertura de la caché, fuentes externas y última
  ingesta. Prueba: `tests/test_autosuficiencia.py::test_salud_detalle`.

**Criterios de aceptación**
- Con `SOTHIX_SIN_RED=1` (o sin red real) ninguna petición tarda más de 3 s esperando a un servidor externo.
- `/api/v1/salud` no cambia (ya lo usan las pruebas); `/api/v1/salud/detalle` es nuevo.
- La réplica no altera métricas ni escribe predicciones nuevas.

## Plan (interfaces fijas)
- `config.py`: `sin_red: bool = False` (variable `SOTHIX_SIN_RED`).
- `backend/sothix/fuentes.py`: `disponible(nombre: str, url: str, timeout=3.0) -> bool` con memoria de 5 minutos de
  la última falla; respeta `sin_red`.
- `cielo.py`: timeout de SkyView a 8 s (sin retener el candado global mientras espera la red si es posible) y
  `imagen_o_recorte(s, ra, dec, fov) -> tuple[bytes, str]` → `(jpg, "skyview" | "cache" | "recorte")`; el recorte de
  ciencia más cercano (≤ 0.0003°) desde la tabla `stamp`. Lanza `SinImagen` si no hay nada. `estado()` responde falso
  al instante sin red.
- `vivo.py` (no tocar `flujo`, que se vuelve asíncrono en la spec 01): antes de llamar a ALeRCE, `fuentes.disponible`;
  si no, `_repeticion(n)` toma objetos guardados, corre la inferencia real y emite eventos de tipo `repeticion`.
- `backend/sothix/salud.py`: `detalle(s) -> dict` (oracle, modelos presentes, cache: n imágenes / n objetos, fuentes,
  ultima_ingesta, modo: "en línea" | "datos locales").
- `docgen/__main__.py`: opción `--sin-red` (no verifica referencias en línea; conserva las ya verificadas).
- `cli.py` + objetivo `make precargar-cielo`: descarga una vez la imagen de cada candidato (con las mismas claves de caché).
- Interfaz: `frontend/src/components/EstadoLocal.tsx` (aviso «Funcionando con datos locales · última ingesta …»),
  leyenda «recorte del telescopio» cuando `X-Fuente: recorte` (VistaRapida, Explorador), icono de réplica en Vivo.
- P1: `infra/nginx.conf` (`client_max_body_size 6m`, `proxy_read_timeout 3600s`, `proxy_buffering off` en eventos),
  `restart: unless-stopped` en compose, `scripts/respaldo.sh` (Data Pump) y su documentación.

## Tareas
- [ ] `fuentes.py`, `salud.py`, cambios en `cielo.py`, `vivo.py`, `config.py`, `docgen/__main__.py`, `cli.py`.
- [ ] `tests/test_autosuficiencia.py`.
- [ ] Componentes de interfaz.
- [ ] Precargar la caché de SkyView (requiere internet una vez).
- [ ] P1: nginx, compose y respaldo.

## Cómo se demuestra
`nmcli networking off` frente al profesor → recorrer todas las páginas, «En vivo» → «Ingerir» muestra la réplica,
«Mira tu cielo» funciona. `GET /api/v1/salud/detalle` dice «datos locales».
