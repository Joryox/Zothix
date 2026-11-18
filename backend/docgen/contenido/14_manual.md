# Manual de usuario

**Para qué sirve.** SothiX muestra cada noche los objetos del cielo que más conviene revisar y cuándo observarlos desde México. Mirar no requiere cuenta; solo para marcar candidatos hay que iniciar sesión.

1. **Abre** `http://127.0.0.1:5173`. La primera vez aparece una guía de bienvenida de tres pasos; puedes saltarla y volver a abrirla con el botón «?».
2. **Lee el panel.** Los cuatro números son objetos analizados, mediciones, candidatos por revisar y descartados. La lista ya está ordenada: el primero es el más prometedor. Cada fila dice qué tipo de objeto es, si parece real, qué tan rara es su curva y su prioridad.
3. **Abre un candidato.** «En pocas palabras» resume por qué está en ese lugar. Las tres fotos son la foto nueva, la de referencia y lo que cambió; a su lado, dónde miró la red. Debajo, la curva de luz con su recuadro «Cómo leer esta gráfica».
4. **Sigue «Cómo piensa SothiX»** para ver el recorrido completo de una alerta. Puedes reproducirlo automáticamente.
5. **Explora el mapa.** Da clic en un punto para ver la ficha y, con internet, el cielo real a su alrededor.
6. **Consulta el plan** para saber a qué hora observar cada candidato, a qué altura y qué tan lejos de la Luna.
7. **Juega el reto** para comparar tu ojo con el de la red.
8. **Marca candidatos** (con sesión): en la ficha, «Marcar como revisado» o «Descartar». Queda registrado quién y cuándo.
9. **Mira el centro «En vivo».** «Ingerir de ZTF» o «Ingerir de Rubin» pide hasta 6 objetos nuevos y muestra cada paso en la bitácora. La etiqueta ZTF o Rubin de cada candidato dice de qué telescopio viene.

{% if 'panel' in compuestas %}{{ figura_ruta(compuestas['panel'], 'Panel de la noche (referencia del manual)') }}{% endif %}

{% if 'glosario' in compuestas %}{{ figura_ruta(compuestas['glosario'], 'Glosario con buscador') }}{% endif %}
