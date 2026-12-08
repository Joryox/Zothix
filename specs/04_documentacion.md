# Spec 04 · Documentación y defensa

## Spec
**Pregunta:** «Explícame todo: dónde está tu IA, tu base, para qué sirve cada parte.»
**Criterios de aceptación**
- El PDF dice el objetivo social, la arquitectura con Django, «Mira tu cielo» y la autosuficiencia; 80 páginas o menos.
- `requisitos.yaml` tiene RF-30 a RF-35 con componente y prueba que existen; `make coherencia` en verde.
- La guía personal tiene: mapa de Django, tabla «¿Dónde está…?» (archivo:línea), tabla de autosuficiencia,
  preguntas nuevas del profesor y un simulacro de 9 minutos.

## Plan
- `backend/docgen/contenido/`: `02_introduccion.md` (objetivo social, ODS 4), `05_arquitectura.md` (Django en lugar
  de FastAPI; la tabla de decisiones), `08_inteligencia.md` (Mira tu cielo: visión + lógica difusa + astronomía),
  `10_api.md`, `12_seguridad.md` (privacidad del GPS, subida de archivos, autosuficiencia), `13_instalacion.md`,
  `14_manual.md`, `16_conclusiones.md`.
- `backend/docgen/diagramas.py`: contenedores C4 con Django.
- `docs/fuentes/requisitos.yaml`: RF-30 a RF-35 (ver specs 01–03).
- `guia.md`, `README.md`, `INSTALACION.md` (`manage.py migrate`), P1: `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`.

## Tareas
- [ ] Redactar con lo que dicen las specs; ajustar al código real después de unir los frentes.
- [ ] Regenerar PDF, capturas, `make entrega`, `make coherencia` (al final, una sola vez).
