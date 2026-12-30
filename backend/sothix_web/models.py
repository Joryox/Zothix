"""Las tablas de SothiX en Oracle, descritas con el ORM de Django (python manage.py migrate las crea).

Son 12 tablas propias en 3 grupos, más las de cuentas que trae Django (auth_user):
- Catálogo: lo que el sistema sabe del cielo (constelacion, estrella, linea_constelacion) y las fichas que lo explican
  (ficha).
- Análisis: lo que salió de cada fotografía analizada (analisis, estrella_reconocida, constelacion_reconocida,
  cuerpo_reconocido) y lo que se recomendó buscar después (recomendacion).
  Nunca se guarda la foto; el lugar solo se guarda si el usuario lo permite, y redondeado a 0.1° (unos 11 km).
- Aprendizaje: las fotos con las que se entrena el modelo que separa el cielo, sus cuadritos marcados a mano y los
  modelos entrenados con sus métricas (foto_entrenamiento, bloque_etiquetado, modelo).
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

# ---------------------------------------------------------------- catálogo


class Constelacion(models.Model):
    abreviatura = models.CharField("abreviatura oficial (IAU)", max_length=3, primary_key=True)
    nombre = models.CharField("nombre en español", max_length=40)
    nombre_latin = models.CharField("nombre en latín", max_length=40)
    ra_etiqueta = models.FloatField("ascensión recta de la etiqueta (°)")
    dec_etiqueta = models.FloatField("declinación de la etiqueta (°)")
    rango = models.PositiveSmallIntegerField("importancia para rotular (1 = mayor)", default=3)

    class Meta:
        db_table = "constelacion"
        verbose_name = "constelación"
        verbose_name_plural = "constelaciones"
        ordering = ["nombre"]

    def __str__(self) -> str:
        return f"{self.nombre} ({self.abreviatura})"


class Estrella(models.Model):
    hip = models.PositiveIntegerField("número Hipparcos", primary_key=True)
    nombre = models.CharField("nombre propio", max_length=40, blank=True, null=True)
    designacion = models.CharField("designación de Bayer", max_length=20, blank=True, null=True)
    ra = models.FloatField("ascensión recta (°)")
    dec = models.FloatField("declinación (°)")
    magnitud = models.FloatField("magnitud (más pequeña = más brillante)")
    color_bv = models.FloatField("índice de color B−V", null=True, blank=True)
    constelacion = models.ForeignKey(Constelacion, on_delete=models.PROTECT, related_name="estrellas",
                                     db_column="constelacion")

    class Meta:
        db_table = "estrella"
        verbose_name_plural = "estrellas"
        ordering = ["magnitud"]
        indexes = [models.Index(fields=["magnitud"], name="estrella_magnitud_idx")]

    def __str__(self) -> str:
        return self.nombre or self.designacion or f"HIP {self.hip}"


class LineaConstelacion(models.Model):
    constelacion = models.ForeignKey(Constelacion, on_delete=models.CASCADE, related_name="lineas",
                                     db_column="constelacion")
    estrella_inicio = models.ForeignKey(Estrella, on_delete=models.PROTECT, related_name="+",
                                        db_column="estrella_inicio")
    estrella_fin = models.ForeignKey(Estrella, on_delete=models.PROTECT, related_name="+", db_column="estrella_fin")

    class Meta:
        db_table = "linea_constelacion"
        verbose_name = "línea de constelación"
        verbose_name_plural = "líneas de constelaciones"
        constraints = [models.UniqueConstraint(fields=["constelacion", "estrella_inicio", "estrella_fin"],
                                               name="linea_unica")]

    def __str__(self) -> str:
        return f"{self.constelacion_id}: {self.estrella_inicio_id} – {self.estrella_fin_id}"


class Ficha(models.Model):
    """Qué es una constelación, un planeta, la Luna o el Sol. El sistema solo la muestra si una persona la leyó y la aprobó."""

    TEXTOS = ("que_es", "como_encontrarla", "dato")
    MAX_PALABRAS = 45
    clave = models.CharField("abreviatura de la constelación, o moon, sun, mars…", max_length=10, primary_key=True)
    nombre = models.CharField("nombre en español", max_length=40)
    constelacion = models.OneToOneField(Constelacion, on_delete=models.PROTECT, null=True, blank=True,
                                        related_name="ficha", db_column="constelacion")
    que_es = models.CharField("qué es", max_length=200)
    como_encontrarla = models.CharField("cómo encontrarla", max_length=200)
    dato = models.CharField("dato curioso", max_length=200)
    fuente = models.CharField("de dónde salió", max_length=120)
    fuente_url = models.URLField("página de la fuente", max_length=300)
    aprobada = models.BooleanField("está bien y se puede mostrar", default=False)
    revisada_por = models.CharField("quién la revisó", max_length=150, blank=True, default="")
    revisada = models.DateTimeField("cuándo se revisó", null=True, blank=True)

    class Meta:
        db_table = "ficha"
        ordering = ["nombre"]
        constraints = [models.CheckConstraint(condition=models.Q(aprobada=False) | models.Q(revisada__isnull=False),
                                              name="ficha_aprobada_y_revisada")]

    def texto(self) -> str:
        return " ".join(getattr(self, campo) for campo in self.TEXTOS)

    def clean(self) -> None:
        """Corta y fácil de leer. Lo revisan el admin, antes de guardar, y una prueba, con todas las del archivo."""
        # Se importa aquí y no arriba porque carga astropy, que haría más lentos todos los comandos.
        from sothix.services.ia.revisar import FACIL, facilidad

        palabras = len(self.texto().split())
        if palabras > self.MAX_PALABRAS:
            raise ValidationError(f"Tiene {palabras} palabras y caben {self.MAX_PALABRAS}.")
        if (facil := facilidad(self.texto())) < FACIL:
            raise ValidationError(f"Es difícil de leer: {facil:.0f} de 100, y hacen falta {FACIL}. Usa palabras y frases más "
                                  "cortas.")

    def __str__(self) -> str:
        return self.nombre


# ---------------------------------------------------------------- aprendizaje


class Modelo(models.Model):
    """Un modelo entrenado para separar el cielo, con sus métricas en las fotos de prueba."""

    TIPOS = [("regla", "Regla escrita a mano"), ("regresion_logistica", "Regresión logística"),
             ("bosque_aleatorio", "Bosque aleatorio"), ("red_convolucional", "Red neuronal convolucional")]
    tipo = models.CharField(max_length=30, choices=TIPOS)
    version = models.PositiveIntegerField("versión", default=1)
    creado = models.DateTimeField(auto_now_add=True)
    exactitud = models.FloatField("exactitud (cuadritos bien clasificados)")
    iou = models.FloatField("IoU del cielo")
    precision = models.FloatField("precisión")
    sensibilidad = models.FloatField("sensibilidad")
    fotos_entrenamiento = models.PositiveIntegerField(default=0)
    fotos_prueba = models.PositiveIntegerField(default=0)
    metricas = models.JSONField("métricas completas (matriz de confusión, por escena…)", default=dict)
    parametros = models.BinaryField("modelo entrenado (bytes)", null=True, blank=True, editable=False)
    activo = models.BooleanField("es el que usa el sistema", default=False)

    class Meta:
        db_table = "modelo"
        verbose_name_plural = "modelos"
        ordering = ["-creado"]

    def __str__(self) -> str:
        return f"{self.get_tipo_display()} v{self.version} · exactitud {self.exactitud:.1%}"


class FotoEntrenamiento(models.Model):
    """Una foto del conjunto de datos. El archivo vive en datos/entrenamiento/ (sin GPS: se borra al subirla)."""

    FUENTES = [("propia", "Tomada por el equipo"), ("wikimedia", "Wikimedia Commons (licencia libre)")]
    CONJUNTOS = [("entrenamiento", "Entrenamiento"), ("prueba", "Prueba")]
    ESCENAS = [("despejado", "Cielo despejado"), ("techo", "Con techos"), ("arboles", "Con árboles"),
               ("edificios", "Con edificios, postes o focos"), ("nubes", "Con nubes"), ("otra", "Otra")]
    archivo = models.CharField("archivo (relativo a datos/entrenamiento)", max_length=200, unique=True)
    fuente = models.CharField(max_length=20, choices=FUENTES)
    autor = models.CharField(max_length=200, blank=True, default="")
    licencia = models.CharField(max_length=60, blank=True, default="")
    url_origen = models.URLField("página de origen", max_length=500, blank=True, default="")
    escena = models.CharField(max_length=20, choices=ESCENAS, default="otra")
    grupo = models.CharField("grupo: fotos parecidas (mismo autor o misma noche), que van siempre al mismo conjunto",
                             max_length=200, blank=True, default="")
    conjunto = models.CharField(max_length=20, choices=CONJUNTOS, default="entrenamiento")
    ancho = models.PositiveIntegerField("ancho analizado (px)")
    alto = models.PositiveIntegerField("alto analizado (px)")
    fecha_foto = models.DateTimeField("fecha de la foto", null=True, blank=True)
    rumbo = models.FloatField("brújula (°)", null=True, blank=True)
    altura = models.FloatField("inclinación (°)", null=True, blank=True)
    giro = models.FloatField("giro (°)", null=True, blank=True)
    subida = models.DateTimeField(auto_now_add=True)
    subida_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="fotos_subidas", db_column="subida_por")
    revisada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name="fotos_revisadas", db_column="revisada_por")
    revisada = models.DateTimeField("cuándo se revisaron sus marcas", null=True, blank=True)

    class Meta:
        db_table = "foto_entrenamiento"
        verbose_name = "foto de entrenamiento"
        verbose_name_plural = "fotos de entrenamiento"
        ordering = ["-subida"]

    def __str__(self) -> str:
        return f"{self.archivo} ({self.get_escena_display()}, {self.conjunto})"


class BloqueEtiquetado(models.Model):
    """Un cuadrito de 32 × 32 px de una foto de entrenamiento con su clase (cielo o no cielo)."""

    CLASES = [(1, "cielo"), (0, "no es cielo")]
    foto = models.ForeignKey(FotoEntrenamiento, on_delete=models.CASCADE, related_name="bloques", db_column="foto")
    fila = models.PositiveSmallIntegerField()
    columna = models.PositiveSmallIntegerField()
    clase = models.PositiveSmallIntegerField(choices=CLASES)

    class Meta:
        db_table = "bloque_etiquetado"
        verbose_name = "cuadrito etiquetado"
        verbose_name_plural = "cuadritos etiquetados"
        constraints = [models.UniqueConstraint(fields=["foto", "fila", "columna"], name="bloque_unico")]

    def __str__(self) -> str:
        return f"{self.foto_id} [{self.fila}, {self.columna}] = {self.get_clase_display()}"


# ---------------------------------------------------------------- análisis


class Analisis(models.Model):
    """El resultado de analizar una fotografía (sin la foto)."""

    creado = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                db_column="usuario")
    fecha_foto = models.DateTimeField("fecha de la foto", null=True, blank=True)
    lat = models.FloatField("latitud (redondeada a 0.1°, con permiso)", null=True, blank=True)
    lon = models.FloatField("longitud (redondeada a 0.1°, con permiso)", null=True, blank=True)
    origen = models.CharField("de dónde salieron la fecha y el lugar", max_length=20)
    rumbo = models.FloatField("brújula (°)", null=True, blank=True)
    altura = models.FloatField("inclinación (°)", null=True, blank=True)
    giro = models.FloatField("giro (°)", null=True, blank=True)
    ancho = models.PositiveIntegerField("ancho analizado (px)")
    alto = models.PositiveIntegerField("alto analizado (px)")
    fraccion_cielo = models.FloatField("parte de la foto que es cielo")
    modelo = models.ForeignKey(Modelo, on_delete=models.SET_NULL, null=True, blank=True, db_column="modelo")
    estrellas_detectadas = models.PositiveIntegerField()
    estrellas_reconocidas = models.PositiveIntegerField()
    reconocida = models.BooleanField("se reconocieron las estrellas")
    modo = models.CharField(max_length=30)  # a ciegas, con brújula, corregida con la Luna, estimada con la brújula…
    centro_ra = models.FloatField("ascensión recta del centro (°)", null=True, blank=True)
    centro_dec = models.FloatField("declinación del centro (°)", null=True, blank=True)
    angulo_norte = models.FloatField("dónde queda el norte en la foto (°)", null=True, blank=True)
    campo_ancho = models.FloatField("campo horizontal (°)", null=True, blank=True)
    campo_alto = models.FloatField("campo vertical (°)", null=True, blank=True)
    error_px = models.FloatField("error medio (px)", null=True, blank=True)
    confianza_log10 = models.FloatField("cuántas veces más probable que la casualidad (log10)", null=True, blank=True)
    indice_calidad = models.FloatField("índice de cielo oscuro (0–1)", null=True, blank=True)
    calidad = models.CharField("calidad del cielo", max_length=20, null=True, blank=True)
    segundos = models.FloatField("tiempo del análisis (s)")

    class Meta:
        db_table = "analisis"
        verbose_name = "análisis"
        verbose_name_plural = "análisis"
        ordering = ["-creado"]

    def __str__(self) -> str:
        return f"#{self.pk} · {self.creado:%Y-%m-%d %H:%M} · {self.modo} · {self.estrellas_reconocidas} estrellas"


class EstrellaReconocida(models.Model):
    analisis = models.ForeignKey(Analisis, on_delete=models.CASCADE, related_name="estrellas", db_column="analisis")
    estrella = models.ForeignKey(Estrella, on_delete=models.PROTECT, related_name="+", db_column="estrella")
    x = models.FloatField("x en la foto (px)")
    y = models.FloatField("y en la foto (px)")
    error_px = models.FloatField("distancia a la posición calculada (px)")

    class Meta:
        db_table = "estrella_reconocida"
        verbose_name = "estrella reconocida"
        verbose_name_plural = "estrellas reconocidas"

    def __str__(self) -> str:
        return f"análisis {self.analisis_id}: HIP {self.estrella_id}"


class ConstelacionReconocida(models.Model):
    analisis = models.ForeignKey(Analisis, on_delete=models.CASCADE, related_name="constelaciones",
                                 db_column="analisis")
    constelacion = models.ForeignKey(Constelacion, on_delete=models.PROTECT, related_name="+",
                                     db_column="constelacion")
    estrellas = models.PositiveSmallIntegerField("estrellas reconocidas de ella")

    class Meta:
        db_table = "constelacion_reconocida"
        verbose_name = "constelación reconocida"
        verbose_name_plural = "constelaciones reconocidas"
        constraints = [models.UniqueConstraint(fields=["analisis", "constelacion"], name="constelacion_unica")]

    def __str__(self) -> str:
        return f"análisis {self.analisis_id}: {self.constelacion_id} ({self.estrellas})"


class CuerpoReconocido(models.Model):
    """La Luna, el Sol o un planeta marcado en la foto. `visto` separa lo que el sistema vio de lo que solo calculó."""

    CERTEZAS = [("es", "Es"), ("casi seguro", "Casi seguro"), ("parece", "Parece")]
    analisis = models.ForeignKey(Analisis, on_delete=models.CASCADE, related_name="cuerpos", db_column="analisis")
    cuerpo = models.CharField("qué es (la Luna, el Sol o un planeta)", max_length=10)
    x = models.FloatField("x en la foto (px)")
    y = models.FloatField("y en la foto (px)")
    visto = models.BooleanField("se vio en la foto (si no, solo se calculó)")
    certeza = models.CharField("qué tan seguro está el sistema de lo que vio", max_length=12, choices=CERTEZAS,
                               null=True, blank=True)
    separacion = models.FloatField("grados entre lo que se vio y lo que se calculó", null=True, blank=True)

    class Meta:
        db_table = "cuerpo_reconocido"
        verbose_name = "cuerpo reconocido"
        verbose_name_plural = "cuerpos reconocidos"
        constraints = [models.UniqueConstraint(fields=["analisis", "cuerpo"], name="cuerpo_unico")]

    def __str__(self) -> str:
        return f"análisis {self.analisis_id}: {self.cuerpo} ({'visto' if self.visto else 'calculado'})"


class Recomendacion(models.Model):
    """Lo que el sistema experto recomendó buscar después de ver la foto. No se guarda en qué parte del cielo estaba, porque
    con eso se podría calcular el lugar."""

    TIPOS = [("luna", "Luna"), ("planeta", "Planeta"), ("constelación", "Constelación"), ("estrella", "Estrella")]
    analisis = models.ForeignKey(Analisis, on_delete=models.CASCADE, related_name="recomendaciones",
                                 db_column="analisis")
    orden = models.PositiveSmallIntegerField("lugar en la lista (1 = la que más conviene)")
    nombre = models.CharField("qué se recomendó", max_length=40)
    tipo = models.CharField(max_length=12, choices=TIPOS)
    puntaje = models.FloatField("qué tanto conviene (0–1)")
    regla = models.PositiveSmallIntegerField("número de la regla que más pesó")
    porque = models.CharField("por qué", max_length=200)

    class Meta:
        db_table = "recomendacion"
        verbose_name = "recomendación"
        verbose_name_plural = "recomendaciones"
        ordering = ["analisis", "orden"]
        constraints = [models.UniqueConstraint(fields=["analisis", "orden"], name="recomendacion_unica")]

    def __str__(self) -> str:
        return f"análisis {self.analisis_id}: {self.orden}. {self.nombre} ({self.puntaje:.2f})"
