"""Admin de Django: el profesor puede ver la base de Oracle desde el navegador (/api/admin/).

Todo es de solo lectura: los datos los escribe el motor de IA (ingesta, entrenamiento, agente) y la app."""
from django.contrib import admin

from sothix_web import models as m


class SoloLectura(admin.ModelAdmin):
    list_per_page = 50

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(m.ObservacionCielo)
class ObservacionCieloAdmin(SoloLectura):
    list_display = ("fecha_foto", "fase", "categoria", "estrellas", "indice_oscuridad", "lat", "lon", "coincide")
    list_filter = ("fase", "categoria", "origen", "coincide")


@admin.register(m.AstroObject)
class AstroObjectAdmin(SoloLectura):
    list_display = ("oid", "survey", "ra_deg", "dec_deg", "n_det", "ingested_at")
    list_filter = ("survey",)
    search_fields = ("oid",)


@admin.register(m.Candidate)
class CandidateAdmin(SoloLectura):
    list_display = ("id", "objeto", "priority", "p_real", "anomaly_score", "status")
    list_filter = ("status",)
    search_fields = ("objeto__oid",)
    ordering = ("-priority",)
    list_select_related = ("objeto",)


@admin.register(m.Prediction)
class PredictionAdmin(SoloLectura):
    list_display = ("objeto", "modelo", "label", "score")
    list_filter = ("modelo",)
    search_fields = ("objeto__oid",)
    list_select_related = ("objeto", "modelo")


@admin.register(m.MLModel)
class MLModelAdmin(SoloLectura):
    list_display = ("name", "task", "is_baseline", "trained_at")
    list_filter = ("task", "is_baseline")


@admin.register(m.Detection)
class DetectionAdmin(SoloLectura):
    list_display = ("objeto", "mjd", "mag", "mag_err", "band_id")
    search_fields = ("objeto__oid",)
    list_select_related = ("objeto",)
    show_full_result_count = False  # son decenas de miles: no contar en cada página


@admin.register(m.HumanReview)
class HumanReviewAdmin(SoloLectura):
    list_display = ("objeto", "status", "note", "created_at")
    list_filter = ("status",)


@admin.register(m.SystemEvent)
class SystemEventAdmin(SoloLectura):
    list_display = ("id", "created_at", "kind", "message")
    list_filter = ("kind",)
    ordering = ("-id",)
    show_full_result_count = False


@admin.register(m.ChatTurn)
class ChatTurnAdmin(SoloLectura):
    list_display = ("created_at", "question", "intent", "confidence")
    list_filter = ("intent",)


admin.site.register(m.Observatory, SoloLectura)
admin.site.register(m.Survey, SoloLectura)

admin.site.site_header = "SothiX · administración"
admin.site.site_title = "SothiX"
admin.site.index_title = "Base de datos Oracle (esquema SOTHIX), en solo lectura"
