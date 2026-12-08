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
