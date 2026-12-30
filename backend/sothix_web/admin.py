"""Admin de Django (/api/admin/): las 12 tablas de Oracle vistas desde el navegador.

El catálogo y los resultados son de solo lectura (los escriben `cargar_catalogo` y el análisis). Las fichas se leen, se
corrigen y se aprueban aquí. Las fotos de entrenamiento y sus cuadritos se pueden corregir; los modelos solo se pueden
activar o desactivar."""
from django import forms
from django.contrib import admin
from django.utils import timezone
from django.utils.html import format_html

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


class FichaForm(forms.ModelForm):
    fuente_url = forms.URLField(label="página de la fuente", max_length=300, assume_scheme="https")

    class Meta:
        model = m.Ficha
        fields = (*m.Ficha.TEXTOS, "fuente", "fuente_url", "aprobada")
        widgets = {campo: forms.Textarea(attrs={"rows": 2, "cols": 90}) for campo in m.Ficha.TEXTOS}
        labels = {"aprobada": "Ya la leí y está bien"}
        help_texts = {"dato": f"Los tres textos juntos, en {m.Ficha.MAX_PALABRAS} palabras o menos.",
                      "aprobada": "Sin esta marca, el sistema no la muestra."}


@admin.register(m.Ficha)
class FichaAdmin(admin.ModelAdmin):
    """Aquí una persona lee cada ficha, la corrige si hace falta y la aprueba. Se anota quién fue y cuándo."""

    form = FichaForm
    list_display = ("nombre", "lo_que_dice", "aprobada", "revisada_por", "revisada")
    list_filter = ("aprobada",)
    search_fields = ("nombre", *m.Ficha.TEXTOS)
    fields = ("nombre", *m.Ficha.TEXTOS, "fuente", "fuente_url", "abrir_la_fuente", "aprobada", "revisada_por", "revisada")
    readonly_fields = ("nombre", "abrir_la_fuente", "revisada_por", "revisada")
    actions = ["aprobar", "dejar_de_mostrar"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description="lo que dice")
    def lo_que_dice(self, ficha):
        return ficha.texto()

    @admin.display(description="revisar en la fuente")
    def abrir_la_fuente(self, ficha):
        return format_html('<a href="{}" target="_blank" rel="noopener">{}</a>', ficha.fuente_url, ficha.fuente)

    @staticmethod
    def _firma(request) -> dict:
        quien = request.user.get_full_name() or request.user.get_username()
        # Sin el correo: el nombre llega a fichas.yaml, que está en un repositorio público.
        return dict(revisada_por=quien.split("@")[0], revisada=timezone.now())

    def save_model(self, request, obj, form, change):
        for campo, valor in self._firma(request).items():
            setattr(obj, campo, valor)
        super().save_model(request, obj, form, change)

    @admin.action(description="Ya las leí y están bien: mostrarlas")
    def aprobar(self, request, queryset):
        n = queryset.update(aprobada=True, **self._firma(request))
        self.message_user(request, f"Fichas aprobadas: {n}. El sistema ya las muestra.")

    @admin.action(description="No están bien: dejar de mostrarlas")
    def dejar_de_mostrar(self, request, queryset):
        n = queryset.update(aprobada=False, **self._firma(request))
        self.message_user(request, f"Fichas que ya no se muestran: {n}. Sus textos siguen aquí.")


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


class RecomendacionEnLinea(admin.TabularInline):
    model = m.Recomendacion
    extra = 0
    can_delete = False
    readonly_fields = ("orden", "nombre", "tipo", "puntaje", "regla", "porque")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(m.CuerpoReconocido)
class CuerpoReconocidoAdmin(SoloLectura):
    list_display = ("analisis", "cuerpo", "visto", "certeza", "separacion", "x", "y")
    list_filter = ("cuerpo", "visto", "certeza")


@admin.register(m.Recomendacion)
class RecomendacionAdmin(SoloLectura):
    list_display = ("analisis", "orden", "nombre", "tipo", "puntaje", "regla", "porque")
    list_filter = ("tipo", "regla", "orden")
    search_fields = ("nombre",)


@admin.register(m.Analisis)
class AnalisisAdmin(admin.ModelAdmin):
    list_display = ("id", "creado", "modo", "reconocida", "estrellas_detectadas", "estrellas_reconocidas",
                    "fraccion_cielo", "calidad", "segundos")
    list_filter = ("reconocida", "modo", "calidad")
    inlines = [RecomendacionEnLinea, CuerpoReconocidoEnLinea, ConstelacionReconocidaEnLinea, EstrellaReconocidaEnLinea]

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
