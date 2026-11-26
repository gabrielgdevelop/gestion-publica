from django.contrib import admin
from apps.instituciones.models import Institucion, Sede, TipoEntidad


@admin.register(TipoEntidad)
class TipoEntidadAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre")
    search_fields = ("codigo", "nombre")


@admin.register(Institucion)
class InstitucionAdmin(admin.ModelAdmin):
    list_display = ("siglas", "nombre", "tipo_entidad", "soporta_interoperabilidad")
    list_filter = ("tipo_entidad", "soporta_interoperabilidad")
    search_fields = ("siglas", "nombre")


@admin.register(Sede)
class SedeAdmin(admin.ModelAdmin):
    list_display = ("nombre", "institucion", "capacidad_diaria_citas", "activa")
    list_filter = ("institucion", "activa")
    search_fields = ("nombre", "institucion__siglas")
