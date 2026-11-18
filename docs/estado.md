# Estado del proyecto SothiX (antes «Centinela»)

Entrega: 18-nov-2026 por la mañana. Materias: Inteligencia artificial (IA) y Visión por computadora y machine learning (VC/ML).
Git solo local (sin push, sin tokens). Respaldo final: zip a la partición de Windows (`/media/jorge/FC729176729135FC/Respaldo_SothiX`).

## Decisiones
- Fuente: ALeRCE (API pública) sobre ZTF; Rubin distribuye por los mismos brokers. El filtro `class_name` de la API no funciona: se clasifica cada objeto con `/probabilities`.
- BD: **Oracle 23c/26ai en Docker** (`oracle23c`), esquema `SOTHIX` en `FREEPDB1`, usuario de lectura `SOTHIX_LECTOR`. No se tocan los esquemas VC_*/IA_*/BASE.
- API: FastAPI. Interfaz: React + Vite + TypeScript, estilo vidrio sobrio, WCAG AA (probado), respeta «reducir movimiento».
- Sin marcas de SpaceX/Apple. Logos de SothiX en `docs/insumos/logos/`.

## Hecho
- Ingesta, 15 tablas Oracle con migración, 3 modelos con líneas base y métricas medidas, agente (reglas + Bayes + difusa), planificador (voraz vs ramificación y acotamiento), API, interfaz, 27 pruebas (25 pytest + 2 Vitest), ruff y ESLint limpios.
- Documentación PDF (`make docs`), guía personal (`make guia`), carpeta de entrega (`make entrega`).

## Pendiente (solo el alumno puede dar)
- Logo del Gobierno del Estado de México / TecNM: guardar como `docs/insumos/logos/logo_gobierno_edomex.png` y volver a ejecutar `make docs`.
- Grado académico del profesor (dio «9no semestre», que es el semestre).
- Temario oficial del TESH para IA y VC/ML (el de IA es el del programa nacional TecNM SCC-1012, sin confirmar) y aprobar los objetivos (cap. 2.5).
- Fuente de San Pedro Mártir (astrossp.unam.mx) no respondió al verificar; no se cita en el PDF.

## Cómo continuar
`docker start oracle23c && make demo`; para regenerar todo: `make entrenar candidatos docs entrega guia`.
