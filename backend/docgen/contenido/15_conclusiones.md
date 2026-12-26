# Conclusiones

## Lo que se logró

SothiX reconoce estrellas, constelaciones y planetas en fotografías del cielo nocturno, como lo hace un planetario de computadora, pero a partir de **lo que hay en la foto** y no solo de la hora y la brújula. El sistema está desplegado como cliente-servidor: un servidor en AWS hace todo el cálculo con Django y Oracle, y cualquier navegador lo usa.

{% for o in obj.especificos %}
- **{{ o.id }}. {{ o.titulo }}:** {{ logros[o.id][0] }}. {{ {True: "Meta cumplida.", False: "Meta no alcanzada.", None: "Pendiente de medir."}[logros[o.id][1]] }}
{% endfor %}

## Lo que se aprendió

- **Medir con datos que el modelo no vio.** El bosque aleatorio parecía el mejor con las fotos de entrenamiento ({{ pct(seg.modelos.bosque_aleatorio.en_entrenamiento.exactitud) }}) y resultó peor que la regresión logística con fotos nuevas. Separar las fotos de prueba **por fotografía** fue lo que permitió verlo.
- **Una red convolucional pequeña basta** si se le da contexto (lo que rodea a cada cuadrito) y aumento de datos: supera a los modelos con medidas elegidas a mano con solo unos 110 000 parámetros, y es la más rápida al analizar.
- **Es mejor no responder que responder mal.** El umbral de Bayes hace que el sistema diga «no pude reconocer» cuando hay pocas estrellas, y por eso ningún cielo simulado se reconoció con la orientación equivocada.
- **Las simulaciones permiten medir lo que las fotos reales no dicen.** Con cielos simulados se sabe la respuesta exacta y se pueden probar cientos de casos con distintos lentes, distorsiones y cielos.
- **Cliente-servidor en serio** significa un servidor real en internet, con HTTPS, secretos fuera del código, puertos cerrados, respaldos y un arranque que se recupera solo.

## Limitaciones

- Con menos de 10 estrellas visibles (cielos de ciudad o fotos movidas), el reconocimiento baja.
- Las fotos de entrenamiento son de Wikimedia Commons; hacen falta más fotos de celular tomadas en México, con techos y alumbrado reales, para que el modelo del paso 2 conozca mejor esas escenas.
- La calidad del cielo es una estimación que depende de la cámara.
- No reconoce objetos que no están en el catálogo (satélites, aviones, galaxias débiles).

## Trabajo futuro

- Agregar más fotos propias, tomadas con la pantalla «Fotos de entrenamiento», y volver a entrenar.
- Reconocer también con 5 a 9 estrellas usando cuadriláteros además de triángulos.
- Marcar los satélites y aviones a partir de su rastro alargado (el paso 3 ya los descarta).
- Analizar videos cortos para sumar varias fotos y ver estrellas más débiles.

## Referencias

- Lang, D., Hogg, D. W., Mierle, K., Blanton, M. y Roweis, S. (2010). *Astrometry.net: Blind astrometric calibration of arbitrary astronomical images*. The Astronomical Journal, 139(5), 1782–1800.
- Kabsch, W. (1976). A solution for the best rotation to relate two sets of vectors. *Acta Crystallographica A*, 32(5), 922–923.
- Bertin, E. y Arnouts, S. (1996). SExtractor: Software for source extraction. *Astronomy and Astrophysics Supplement*, 117, 393–404.
- Liebe, C. C. (2002). Accuracy performance of star trackers: a tutorial. *IEEE Transactions on Aerospace and Electronic Systems*, 38(2), 587–599.
- Hartley, R. y Zisserman, A. (2004). *Multiple View Geometry in Computer Vision* (2.ª ed.). Cambridge University Press.
- Breiman, L. (2001). Random forests. *Machine Learning*, 45(1), 5–32.
- Zadeh, L. A. (1965). Fuzzy sets. *Information and Control*, 8(3), 338–353.
- Takagi, T. y Sugeno, M. (1985). Fuzzy identification of systems and its applications to modeling and control. *IEEE Transactions on Systems, Man, and Cybernetics*, 15(1), 116–132.
- Astropy Collaboration (2022). The Astropy Project: Sustaining and growing a community-oriented open-source project. *The Astrophysical Journal*, 935(2), 167.
- Frohn, O. (2015–2024). *d3-celestial: Celestial map with D3.js* (licencia BSD-3). https://github.com/ofrohn/d3-celestial
- Documentación oficial de Django, Django Ninja, Oracle Database Free, Caddy y Amazon EC2.
