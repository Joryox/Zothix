# 8. Interfaz

La interfaz es una aplicación web de una sola página hecha con React y TypeScript. Está pensada para teléfono, tableta y escritorio, con modo claro y oscuro que se distinguen de verdad y contraste accesible en ambos.

## 8.1 Mapa de navegación

{{ figura('mapa_navegacion', 'Mapa de navegación de la interfaz', 'Elaboración propia.') }}

## 8.2 Wireframes

Los wireframes son esquemas de la disposición de cada pantalla, antes del diseño visual.

{{ figura('wireframe_panel', 'Wireframe del panel de la noche', 'Elaboración propia.', ancho='60%') }}

{{ figura('wireframe_detalle', 'Wireframe del detalle de un candidato', 'Elaboración propia.', ancho='60%') }}

{{ figura('wireframe_plan', 'Wireframe del plan de observación', 'Elaboración propia.', ancho='60%') }}

## 8.3 Mockups: capturas reales

Las capturas son de la interfaz funcionando con los datos reales de la base, en modo claro, modo oscuro y pantalla de celular.

{% set nombres = {'panel': 'Panel de la noche', 'detalle': 'Detalle de un candidato', 'plan': 'Plan de observación', 'modelos': 'Modelos'} %}
{% for clave, titulo in nombres.items() %}
{% for modo, texto in [('oscuro', 'modo oscuro'), ('claro', 'modo claro'), ('movil', 'celular, modo oscuro')] %}
{% if (clave ~ '_' ~ modo ~ '.png') in capturas_lista %}
{{ figura_ruta(capturas_dir ~ '/' ~ clave ~ '_' ~ modo ~ '.png', titulo ~ ' en ' ~ texto, 'Captura de pantalla del sistema SothiX.', ancho=('38%' if modo == 'movil' else '92%')) }}

{% endif %}
{% endfor %}
{% endfor %}

## 8.4 Guía de estilo

El diseño busca un aspecto sobrio de instrumento espacial: fondos casi negros y grises fríos, un solo color de acento (el celeste del logotipo, sin neones), paneles de vidrio esmerilado y transiciones suaves entre pantallas con perspectiva en tres dimensiones. Es una interpretación propia; no usa logotipos, tipografías ni marcas de terceros. La tipografía es la del sistema operativo. Las animaciones (cielo estrellado, transiciones, contadores) se apagan cuando la persona activa «reducir movimiento» en su sistema.

{{ tabla('Tokens de color del diseño', ['Token', 'Modo oscuro', 'Modo claro'], filas_tokens(), 'Archivo frontend/src/styles/tokens.css.', 'Los colores se definen una sola vez como variables; ningún componente escribe un color a mano.') }}

{{ tabla('Razón de contraste medida (WCAG AA exige 4.5:1)', ['Modo', 'Color de texto', 'Sobre', 'Razón', 'Resultado'], filas_contraste(), 'Cálculo propio sobre los tokens, incluida la transparencia del vidrio; lo verifica tests/test_contraste.py.') }}

El logotipo de SothiX cambia solo entre su versión para fondo oscuro y para fondo claro; el isotipo se usa en el ícono de la pestaña, la pantalla de carga y el ícono de la aplicación en el celular. Las imágenes se usan en su tamaño original (unos 400 píxeles de ancho) sin ampliarse.
