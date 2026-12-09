# Especificaciones de SothiX v4

Desarrollo guiado por especificaciones: **spec → plan → tareas**. Ninguna función nueva se programa sin
una especificación aprobada que diga qué pregunta responde, cómo se acepta y cómo se demuestra.

| Spec | Frente | Pregunta del profesor que responde | Requisitos |
|---|---|---|---|
| [01_django.md](01_django.md) | Capa web con Django | «¿Usaste Django? ¿Dónde está tu base de datos?» | RF-30 |
| [02_mira_tu_cielo.md](02_mira_tu_cielo.md) | Entrada del usuario: foto del cielo | «¿Qué puede hacer el usuario con tu IA y tu visión?» «¿Cuál es el objetivo social?» | RF-31, RF-32, RF-33 |
| [03_autosuficiencia.md](03_autosuficiencia.md) | Funcionar sin fuentes externas | «¿Y si se cae ALeRCE, el observatorio o el servidor?» | RF-34, RF-35 |
| [04_documentacion.md](04_documentacion.md) | Documentación y defensa | «Explícame dónde está cada cosa» | — |

Reglas comunes:
- El motor de IA (`backend/sothix/`) sigue sin depender de Django: Django lo importa como librería.
- Se guardan resultados, nunca fotos. Ningún secreto en el repositorio.
- Cada requisito nuevo tiene componente y prueba en `docs/fuentes/requisitos.yaml` (lo verifica `make coherencia`).
