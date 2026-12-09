"""Tablas propias de la capa web, creadas y versionadas por Django (python manage.py migrate).

Las 20 tablas del motor de IA las versiona Alembic (backend/alembic/); aquí solo se describen
para el admin, en modo de solo lectura (managed = False), en admin_modelos.py."""
from django.db import models


class ObservacionCielo(models.Model):
    """Una observación de «Mira tu cielo» (ciencia ciudadana). Nunca se guarda la foto,
    y el lugar se redondea a 2 decimales (~1 km) para no exponer dónde vive la persona."""

    creada = models.DateTimeField("registrada", auto_now_add=True)
    fecha_foto = models.DateTimeField("fecha de la foto")
    lat = models.FloatField("latitud (redondeada)")
    lon = models.FloatField("longitud (redondeada)")
    origen = models.CharField("de dónde salió el lugar y la hora", max_length=20)  # exif | formulario
    fase = models.CharField("día, crepúsculo o noche", max_length=20)
    sol_alt = models.FloatField("altura del Sol (°)")
    luna_alt = models.FloatField("altura de la Luna (°)")
    luna_iluminada = models.FloatField("fracción iluminada de la Luna")
    estrellas = models.IntegerField("estrellas detectadas")
    brillo_fondo = models.FloatField("brillo del fondo (0-1)")
    indice_oscuridad = models.FloatField("índice de cielo oscuro (0-1)")
    categoria = models.CharField("calidad del cielo", max_length=40)
    coincide = models.BooleanField("la foto coincide con lo calculado", default=True)
    constelaciones = models.JSONField("constelaciones sobre el horizonte", default=list)

    class Meta:
        db_table = "lab_observacion"
        verbose_name = "observación ciudadana"
        verbose_name_plural = "observaciones ciudadanas"
        ordering = ["-creada"]

    def __str__(self) -> str:
        return f"{self.fecha_foto:%Y-%m-%d %H:%M} · {self.categoria} · {self.estrellas} estrellas"


# ---------- Tablas del motor de IA, solo para consultarlas en el admin ----------
# managed = False: Django las lee pero nunca las crea, cambia ni borra (las versiona Alembic).
# No se describen app_user ni user_session: guardan hashes de contraseñas y sesiones.

class JSONNativo(models.JSONField):
    """Las columnas JSON nativas de Oracle llegan ya como dict/list (no como texto): se aceptan tal cual."""

    def from_db_value(self, value, expression, connection):
        return value if not isinstance(value, str) else super().from_db_value(value, expression, connection)


class _SoloLectura(models.Model):
    class Meta:
        abstract = True
        managed = False


class Survey(_SoloLectura):
    name = models.CharField("nombre", max_length=40)
    broker = models.CharField(max_length=40)

    class Meta(_SoloLectura.Meta):
        db_table = "survey"
        verbose_name = "survey (telescopio)"

    def __str__(self):
        return self.name


class AstroObject(_SoloLectura):
    id = models.BigIntegerField(primary_key=True)
    oid = models.CharField("identificador", max_length=20)
    survey = models.ForeignKey(Survey, models.DO_NOTHING, db_column="survey_id")
    ra_deg = models.FloatField("ascensión recta (°)")
    dec_deg = models.FloatField("declinación (°)")
    first_mjd = models.FloatField("primera detección (MJD)")
    last_mjd = models.FloatField("última detección (MJD)")
    n_det = models.IntegerField("detecciones")
    ingested_at = models.DateTimeField("ingerido")

    class Meta(_SoloLectura.Meta):
        db_table = "astro_object"
        verbose_name = "objeto astronómico"
        verbose_name_plural = "objetos astronómicos"

    def __str__(self):
        return self.oid


class Detection(_SoloLectura):
    id = models.BigIntegerField(primary_key=True)
    objeto = models.ForeignKey(AstroObject, models.DO_NOTHING, db_column="object_id")
    mjd = models.FloatField("fecha (MJD)")
    mag = models.FloatField("magnitud", null=True)
    mag_err = models.FloatField("error", null=True)
    band_id = models.IntegerField("filtro")

    class Meta(_SoloLectura.Meta):
        db_table = "detection"
        verbose_name = "detección (punto de la curva de luz)"
        verbose_name_plural = "detecciones"


class MLModel(_SoloLectura):
    name = models.CharField("modelo", max_length=60)
    version = models.CharField(max_length=20)
    task = models.CharField("tarea", max_length=12)
    is_baseline = models.BooleanField("línea base")
    trained_at = models.DateTimeField("entrenado")
    metrics = JSONNativo("métricas", null=True)
    params = JSONNativo("parámetros", null=True)

    class Meta(_SoloLectura.Meta):
        db_table = "ml_model"
        verbose_name = "modelo de IA entrenado"
        verbose_name_plural = "modelos de IA entrenados"

    def __str__(self):
        return f"{self.name} ({self.task})"


class Prediction(_SoloLectura):
    id = models.BigIntegerField(primary_key=True)
    objeto = models.ForeignKey(AstroObject, models.DO_NOTHING, db_column="object_id")
    modelo = models.ForeignKey(MLModel, models.DO_NOTHING, db_column="model_id")
    label = models.CharField("etiqueta", max_length=40, null=True)
    score = models.FloatField("puntaje")

    class Meta(_SoloLectura.Meta):
        db_table = "prediction"
        verbose_name = "predicción"
        verbose_name_plural = "predicciones"


class Candidate(_SoloLectura):
    id = models.BigIntegerField(primary_key=True)
    objeto = models.ForeignKey(AstroObject, models.DO_NOTHING, db_column="object_id")
    priority = models.FloatField("prioridad")
    p_real = models.FloatField("P(real)")
    anomaly_score = models.FloatField("rareza")
    status = models.CharField("estado", max_length=12)
    reasoning = JSONNativo("razonamiento del agente", null=True)
    created_at = models.DateTimeField("creado")

    class Meta(_SoloLectura.Meta):
        db_table = "candidate"
        verbose_name = "candidato (salida del agente)"
        verbose_name_plural = "candidatos"


class HumanReview(_SoloLectura):
    id = models.BigIntegerField(primary_key=True)
    objeto = models.ForeignKey(AstroObject, models.DO_NOTHING, db_column="object_id")
    user_id = models.IntegerField("usuario")
    status = models.CharField("decisión", max_length=12)
    note = models.CharField("comentario", max_length=500, null=True)
    created_at = models.DateTimeField("cuándo")

    class Meta(_SoloLectura.Meta):
        db_table = "human_review"
        verbose_name = "revisión humana"
        verbose_name_plural = "revisiones humanas"


class Observatory(_SoloLectura):
    name = models.CharField("observatorio", max_length=120)
    lat_deg = models.FloatField("latitud")
    lon_deg = models.FloatField("longitud")
    elevation_m = models.FloatField("altura (m)")
    timezone = models.CharField("zona horaria", max_length=40)

    class Meta(_SoloLectura.Meta):
        db_table = "observatory"
        verbose_name = "observatorio (solo coordenadas)"

    def __str__(self):
        return self.name


class SystemEvent(_SoloLectura):
    id = models.BigIntegerField(primary_key=True)
    created_at = models.DateTimeField("cuándo")
    kind = models.CharField("tipo", max_length=30)
    message = models.CharField("mensaje", max_length=500)
    data = JSONNativo("datos", null=True)

    class Meta(_SoloLectura.Meta):
        db_table = "system_event"
        verbose_name = "evento de la bitácora"
        verbose_name_plural = "bitácora del sistema"


class ChatTurn(_SoloLectura):
    id = models.BigIntegerField(primary_key=True)
    conversation_id = models.CharField("conversación", max_length=36)
    created_at = models.DateTimeField("cuándo")
    question = models.CharField("pregunta", max_length=1000)
    intent = models.CharField("intención", max_length=30, null=True)
    confidence = models.FloatField("confianza", null=True)

    class Meta(_SoloLectura.Meta):
        db_table = "chat_turn"
        verbose_name = "pregunta a SothiX"
        verbose_name_plural = "preguntas a SothiX"
