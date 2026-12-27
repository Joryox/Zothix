"""Admin de Django (/api/admin/): las 10 tablas de Oracle vistas desde el navegador.

El catálogo y los resultados son de solo lectura (los escriben `cargar_catalogo` y el análisis); las fotos de
entrenamiento y sus cuadritos se pueden corregir; los modelos solo se pueden activar o desactivar."""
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


@admin.register(m.Constelacion)
class ConstelacionAdmin(SoloLectura):
    list_display = ("abreviatura", "nombre", "nombre_latin", "rango")
    search_fields = ("abreviatura", "nombre", "nombre_latin")


@admin.register(m.Estrella)
class EstrellaAdmin(SoloLectura):
    list_display = ("hip", "nombre", "designacion", "constelacion", "magnitud", "ra", "dec")
    list_filter = ("constelacion",)
    search_fields = ("hip", "nombre", "designacion")


@admin.register(m.LineaConstelacion)
class LineaConstelacionAdmin(SoloLectura):
    list_display = ("constelacion", "estrella_inicio", "estrella_fin")
    list_filter = ("constelacion",)


class EstrellaReconocidaEnLinea(admin.TabularInline):
    model = m.EstrellaReconocida
    extra = 0
    can_delete = False
    readonly_fields = ("estrella", "x", "y", "error_px")

    def has_add_permission(self, request, obj=None):
        return False


class ConstelacionReconocidaEnLinea(admin.TabularInline):
    model = m.ConstelacionReconocida
    extra = 0
    can_delete = False
    readonly_fields = ("constelacion", "estrellas")

    def has_add_permission(self, request, obj=None):
        return False


class CuerpoReconocidoEnLinea(admin.TabularInline):
    model = m.CuerpoReconocido
    extra = 0
    can_delete = False
    readonly_fields = ("cuerpo", "visto", "certeza", "separacion", "x", "y")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(m.CuerpoReconocido)
class CuerpoReconocidoAdmin(SoloLectura):
    list_display = ("analisis", "cuerpo", "visto", "certeza", "separacion", "x", "y")
    list_filter = ("cuerpo", "visto", "certeza")


@admin.register(m.Analisis)
class AnalisisAdmin(admin.ModelAdmin):
    list_display = ("id", "creado", "modo", "reconocida", "estrellas_detectadas", "estrellas_reconocidas",
                    "fraccion_cielo", "calidad", "segundos")
    list_filter = ("reconocida", "modo", "calidad")
    inlines = [CuerpoReconocidoEnLinea, ConstelacionReconocidaEnLinea, EstrellaReconocidaEnLinea]

    def get_readonly_fields(self, request, obj=None):
        return [f.name for f in self.model._meta.fields]

    def has_add_permission(self, request):
        return False


@admin.register(m.FotoEntrenamiento)
class FotoEntrenamientoAdmin(admin.ModelAdmin):
    list_display = ("archivo", "fuente", "escena", "grupo", "conjunto", "licencia", "revisada")
    list_filter = ("fuente", "escena", "conjunto")
    search_fields = ("archivo", "autor", "grupo")
    readonly_fields = ("archivo", "ancho", "alto", "subida", "subida_por", "revisada_por", "revisada")


@admin.register(m.BloqueEtiquetado)
class BloqueEtiquetadoAdmin(admin.ModelAdmin):
    list_display = ("foto", "fila", "columna", "clase")
    list_filter = ("clase", "foto__escena")
    readonly_fields = ("foto", "fila", "columna")


@admin.register(m.Modelo)
class ModeloAdmin(admin.ModelAdmin):
    list_display = ("tipo", "version", "creado", "exactitud", "iou", "precision", "sensibilidad", "activo")
    list_filter = ("tipo", "activo")
    readonly_fields = ("tipo", "version", "creado", "exactitud", "iou", "precision", "sensibilidad",
                       "fotos_entrenamiento", "fotos_prueba", "metricas")
    exclude = ("parametros",)

    def has_add_permission(self, request):
        return False
