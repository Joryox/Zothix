# Conclusiones

## Lo que se logró

SothiX reconoce estrellas, constelaciones, planetas y la Luna en fotografías del cielo nocturno, y el Sol en las de día, como lo hace un planetario de computadora, pero a partir de **lo que hay en la foto** y no solo de la hora y la brújula. {% if servidor.get("fotos") %}El sistema está desplegado como cliente-servidor: un servidor en AWS hace todo el cálculo con Django y Oracle, y cualquier navegador lo usa.{% else %}El sistema es cliente-servidor y está preparado para desplegarse en AWS: un servidor hace todo el cálculo con Django y Oracle, y cualquier navegador lo usa.{% endif %}

{% for o in obj.especificos %}
- **{{ o.id }}. {{ o.titulo }}:** {% for medido, cumple in logros[o.id] %}{{ medido }}. {{ {True: "Meta cumplida.", False: "**Meta no alcanzada.**", None: "Pendiente de medir."}[cumple] }} {% endfor %}

{% endfor %}

## Lo que se aprendió

- **Medir con datos que el modelo no vio.** {% set memoria = seg.modelos[lectura.que_mas_baja] %}Con las fotos de entrenamiento, {{ con_articulo[lectura.que_mas_baja] }} acierta {{ pct(memoria.en_entrenamiento.exactitud) }}; con las de prueba, {{ pct(memoria.exactitud) }}. Si se hubiera medido solo con las fotos que ya vio, parecería mucho mejor de lo que es.
{% if seg.activo == "red_convolucional" %}
- **Una red convolucional pequeña basta** si se le da contexto (lo que rodea a cada cuadrito) y aumento de datos: con solo {{ num(ia.parametros_red) }} parámetros supera a los modelos con medidas elegidas a mano, y es la más rápida de ellos al analizar.
{% endif %}
- **Es mejor no responder que responder mal.** El umbral de Bayes hace que el sistema diga «no pude reconocer» cuando hay pocas estrellas. Por eso ningún cielo simulado se reconoció con la orientación equivocada y ninguna foto en espejo se aceptó.
- **Las simulaciones miden, pero las fotos reales corrigen.** Con cielos simulados se sabe la respuesta exacta y se prueban cientos de casos. Pero los errores más importantes solo aparecieron con fotos reales: las estrellas más brillantes se descartaban por «grandes», las fotos recortadas no se reconocían y un cielo totalmente negro parecía no ser cielo.
- **Un dibujo prueba lo que las fotos no traen.** Al dibujar la Luna en todas sus fases se descubrió que el sistema no encontraba la gibosa (más de la mitad iluminada) cuando salía con la orilla nítida. Se corrigió antes del examen.
- **Un programa se califica con fotos que nunca vio.** Medir con las mismas fotos que sirvieron para corregirlo da cifras infladas; por eso se apartó un grupo de fotos solo para el examen. Hasta ese examen enseñó algo: el sistema rechazaba las fotos de celular con HDR, porque traen una segunda imagen adentro, y hubo que corregirlo.
- **Las reglas escritas a mano también se sobreajustan.** Las primeras que se hicieron para el Sol acertaban en {{ sol.primero.ajuste.solo_foto.reconocidos }} de {{ sol.primero.ajuste.soles }} fotos conocidas; con fotos nuevas, en {{ sol.primero.solo_foto.reconocidos }} de {{ sol.primero.soles }}. No se corrigieron mirando el examen: se cambiaron por tres redes que aprendieron con {{ num(sol.fotos) }} fotos, y se hizo otro examen con fotos nuevas.
- **No basta con separar las fotos: hay que separar los grupos.** Al revisar los dos conjuntos aparecieron fotos distintas del mismo bosque y la misma noche, unas para entrenar y otras para probar. Eso es una **fuga de datos**. Se corrigió agrupando las fotos por autor o por noche, el sistema ahora lo comprueba antes de entrenar, y todos los modelos se volvieron a entrenar y a medir.
- **Cliente-servidor en serio** significa un servidor real en internet, con HTTPS, secretos fuera del código, puertos cerrados, respaldos y un arranque que se recupera solo.

## Limitaciones

- Con menos de 10 estrellas visibles (cielos de ciudad o fotos movidas), el reconocimiento baja; sin brújula hacen falta al menos 7 bien reconocidas.
- No reconoce fotos hechas con telescopio o con mucho acercamiento (menos de {{ ia.campo_min }}° de cielo). Con lente «ojo de pez», o cuando las estrellas salen como rayas por una exposición muy larga, casi siempre falla; y si reconoce una de ojo de pez, las líneas se separan de las estrellas en las orillas.
- {% if fotos.por_fuente.get("propia") %}La mayoría de las{% else %}Las{% endif %} fotos de entrenamiento son de Wikimedia Commons; hacen falta más fotos de celular tomadas en México, con techos y alumbrado reales, para que el modelo del paso 2 conozca mejor esas escenas.
- No todas las fotos buenas se reconocen: en el examen quedaron sin responder {{ rec.examen.aptas.fotos - rec.examen.aptas.reconocidas }} de {{ rec.examen.aptas.fotos }} aptas.
{% if rec.get("luna") %}{% set x = rec.luna.examen %}- No siempre encuentra la Luna: en el examen, con solo la foto, la encontró en {{ x.solo_foto.reconocidas }} de {{ x.lunas }} (la meta era 18). Falla si es un hilo muy delgado, si está entre hojas o con neblina.
- Un foco lejano puede verse igual que la Luna. En el examen dijo «Parece la Luna» de {{ x.solo_foto.focos_parece }} de {{ x.focos }} focos, y nunca «Es» ni «Casi seguro». Para estar seguro necesita las estrellas o la dirección de la cámara.
{% endif %}{% if rec.get("sol") %}{% set x = rec.sol %}- No siempre encuentra el Sol: en su segundo examen, en {{ x.solo_foto.reconocidos }} de {{ x.soles }} fotos. Falla si es muy pequeño, si solo asoma una orilla o si está entre ramas, y a veces marca su reflejo en el agua.
- A veces dice «Parece el Sol» y no es: en {{ sol.cruzada.falsas }} de las {{ sol.otras_de_dia }} fotos de día sin él, en la validación cruzada. También puede pasar con la Luna grande al anochecer, si no sabe la fecha y el lugar.
{% endif %}- En «Apuntar», los nombres dependen de la brújula: si falla, salen corridos hasta que se toca «Ajustar». Lejos del centro se separan un poco más, porque el sistema supone el mismo lente para todos los celulares.
- «Apuntar» se probó con una cámara y una brújula simuladas. Falta medir cuántos grados falla en celulares de verdad.
- La calidad del cielo es una estimación que depende de la cámara.
- Las recomendaciones no saben si está nublado ni si un edificio tapa esa parte del cielo.
- No reconoce objetos que no están en el catálogo (satélites, aviones, galaxias débiles).

## Trabajo futuro

- Agregar más fotos propias, tomadas con la pantalla «Fotos de entrenamiento», y volver a entrenar.
- Reconocer más cielos de 5 a 9 estrellas, usando cuadriláteros además de triángulos.
- Marcar los satélites y aviones a partir de su rastro alargado (el paso 3 ya los descarta).
- Analizar videos cortos para sumar varias fotos y ver estrellas más débiles.

## Referencias

- Lang, D., Hogg, D. W., Mierle, K., Blanton, M. y Roweis, S. (2010). *Astrometry.net: Blind astrometric calibration of arbitrary astronomical images*. The Astronomical Journal, 139(5), 1782–1800.
- Kabsch, W. (1976). A solution for the best rotation to relate two sets of vectors. *Acta Crystallographica A*, 32(5), 922–923.
- Otsu, N. (1979). A threshold selection method from gray-level histograms. *IEEE Transactions on Systems, Man, and Cybernetics*, 9(1), 62–66.
- Lowe, D. G. (2004). Distinctive image features from scale-invariant keypoints. *International Journal of Computer Vision*, 60(2), 91–110.
- Liebe, C. C. (2002). Accuracy performance of star trackers: a tutorial. *IEEE Transactions on Aerospace and Electronic Systems*, 38(2), 587–599.
- Hartley, R. y Zisserman, A. (2004). *Multiple View Geometry in Computer Vision* (2.ª ed.). Cambridge University Press.
- Breiman, L. (2001). Random forests. *Machine Learning*, 45(1), 5–32.
- Zadeh, L. A. (1965). Fuzzy sets. *Information and Control*, 8(3), 338–353.
- Takagi, T. y Sugeno, M. (1985). Fuzzy identification of systems and its applications to modeling and control. *IEEE Transactions on Systems, Man, and Cybernetics*, 15(1), 116–132.
- Barrio-Cantalejo, I. M. et al. (2008). Validación de la Escala INFLESZ para evaluar la legibilidad de los textos dirigidos a pacientes. *Anales del Sistema Sanitario de Navarra*, 31(2), 135–152.
- Astropy Collaboration (2022). The Astropy Project: Sustaining and growing a community-oriented open-source project. *The Astrophysical Journal*, 935(2), 167.
- Frohn, O. (2015–2024). *d3-celestial: Celestial map with D3.js* (licencia BSD-3). https://github.com/ofrohn/d3-celestial
- Myers, J. (2024). *pygeomag: A Python port of the World Magnetic Model* (versión 1.1.0, licencia MIT). https://github.com/boxpet/pygeomag
- Google (2026). *Gemini API Additional Terms of Service*. Consultado en diciembre de 2026. https://ai.google.dev/gemini-api/terms
- OpenAI (2026). *Terms of Use*. Consultado en diciembre de 2026. https://openai.com/policies/row-terms-of-use/
- Documentación oficial de Django, Django Ninja, Oracle Database Free, Caddy y Amazon EC2.
