"""Admin de Django: el profesor puede ver la base de Oracle desde el navegador (/api/admin/)."""
from django.contrib import admin

from sothix_web.models import ObservacionCielo


@admin.register(ObservacionCielo)
class ObservacionCieloAdmin(admin.ModelAdmin):
    list_display = ("fecha_foto", "fase", "categoria", "estrellas", "indice_oscuridad", "lat", "lon", "coincide")
    list_filter = ("fase", "categoria", "origen", "coincide")
    readonly_fields = [f.name for f in ObservacionCielo._meta.fields]

    def has_add_permission(self, request):  # las observaciones solo llegan desde la app
        return False


admin.site.site_header = "SothiX · administración"
admin.site.site_title = "SothiX"
admin.site.index_title = "Base de datos Oracle (esquema SOTHIX)"
