# Calibración del filtro «¿es cielo?» (`backend/sothix/es_cielo.py`)
**arriba** = fracción de la mitad superior que es cielo liso, de color de cielo y unido al borde de arriba (miniatura de 256 px); **rectas** = fracción de bordes fuertes perfectamente horizontales o verticales en tramos de 15 px o más. Valores con las fotos guardadas (≤ 800 px); a 1024 px el veredicto es el mismo en las 36 (diferencia máxima de arriba: 0.028).

| Cielo (debe aceptarse) | arriba | rectas | ✓ | No cielo (debe rechazarse) | arriba | rectas | ✓ |
|---|---|---|---|---|---|---|---|
| noche_estrellada | 1.000 | 0 | ✓ | captura_tucielo_oscuro | 0.846 | 0.083 | ✓ |
| noche_arboles | 1.000 | 0 | ✓ | captura_tucielo_claro | 0.811 | 0.082 | ✓ |
| noche_rosa | 1.000 | 0 | ✓ | captura_inicio_oscuro | 0.844 | 0.109 | ✓ |
| via_lactea | 0.998 | 0 | ✓ | captura_glosario_movil | 0.652 | 0.065 | ✓ |
| nublado_gris | 0.996 | 0 | ✓ | gato | 0.568 | 0 | ✓ (por poco) |
| noche_osa_mayor | 0.994 | 0 | ✓ | calle_tienda | 0.507 | 0 | ✓ |
| luna_ciudad | 0.988 | 0 | ✓ | cuarto | 0.441 | 0 | ✓ |
| noche_arboles_resplandor | 0.989 | 0 | ✓ | selfie | 0.337 | 0 | ✓ |
| via_lactea_niebla | 0.981 | 0 | ✓ | comida_tacos | 0.345 | 0 | ✓ |
| luna_arbol | 0.964 | 0 | ✓ | monitor | 0.289 | 0 | ✓ |
| noche_casa | 0.966 | 0 | ✓ | calle_mercado | 0.106 | 0 | ✓ |
| urbano_resplandor_cactus | 0.961 | 0 | ✓ | documento_impreso | 0.038 | 0 | ✓ |
| noche_arbol_josue | 0.898 | 0 | ✓ | documento_maquina | 0.003 | 0 | ✓ |
| noche_edificios | 0.875 | 0 | ✓ | **retrato_estudio** | 0.832 | 0 | ✗ falla (xfail) |
| dia_azul | 0.861 | 0 | ✓ | **monitores_escritorio** | 0.640 | 0 | ✗ falla (xfail) |
| atardecer | 0.842 | 0 | ✓ | | | | |
| dia_nubes | 0.784 | 0 | ✓ | | | | |
| urbano_resplandor | 0.743 | 0 | ✓ | | | | |
| tormenta | 0.707 | 0 | ✓ | | | | |
| atardecer_cumulonimbo | 0.658 | 0 | ✓ | | | | |
| luna_nubes | 0.630 | 0 | ✓ | | | | |

**Umbrales.** Es cielo si `arriba ≥ 0.60` **y** `rectas ≤ 0.01`.
- `rectas ≤ 0.01`: las 32 fotos reales dan exactamente 0 (el ruido de la cámara impide bordes de píxeles idénticos). Al calibrar, las 42 capturas que había en `docs/generado/capturas` (versión 4) dieron entre 0.038 y 0.235, y entre 0.033 y 0.214 recomprimidas en JPEG calidad 75. Las 24 capturas de la versión 5.0 se rechazan todas, entre 0.025 y 0.249: al menos 2.5 veces el umbral. Las imágenes sintéticas de `test_tu_cielo.py` (incluida la barra de 600 px «edificio») dan 0.
- `arriba ≥ 0.60`: el cielo más bajo es luna_nubes (0.63; las nubes iluminadas por la Luna tienen textura) y el no cielo más alto que se separa es el gato (0.57; el sofá azul oscuro del fondo parece cielo de noche). El margen es solo de ±0.03. Los demás no cielos dan ≤ 0.51.
- Medidas descartadas: la *lisura* y los *colores de cielo* sobre toda la foto (cuartos, gatos y retratos también son lisos y de colores parecidos); casi-rectas con ±1° de tolerancia (rechazaban la barra sintética y no separaban cuartos de fotos con edificios); píxeles idénticos al vecino (un cielo nocturno muy oscuro da 0.73).

**Confusión** (36 fotos guardadas): 21/21 cielos aceptados; 13/15 no cielos rechazados (4/4 capturas y 9/11 fotos).

| | dice cielo | dice no cielo |
|---|---|---|
| es cielo | 21 | 0 |
| no es cielo | 2 (retrato_estudio, monitores_escritorio) | 13 |

**Límites conocidos.** Si la mitad de arriba es lisa y de color de cielo, el filtro no distingue: un fondo de estudio oscuro, una pared blanca, o el gato (pasa por 0.03). Tampoco detecta la *foto con celular* de una pantalla que muestra la app (no hay bordes exactos). Una foto con marco liso o con barras de una app podría rechazarse por «rectas». Además se probó `cuarto_claro`, rechazada con 0.40; no se incluyó porque trae la marca de agua de una empresa.
