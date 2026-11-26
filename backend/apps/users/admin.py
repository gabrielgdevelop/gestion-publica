from django.contrib import admin
from apps.users.models import (
    AsignacionFuncionario,
    Direccion,
    Estado,
    Municipio,
    Parroquia,
    Perfil,
    RolFuncionario,
    TipoDocumentoIdentidad,
)


@admin.register(TipoDocumentoIdentidad)
class TipoDocumentoIdentidadAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre", "aplica_a", "regex_validacion", "activo")
    list_filter = ("aplica_a", "activo")


@admin.register(Estado)
class EstadoAdmin(admin.ModelAdmin):
    list_display = ("nombre",)
    search_fields = ("nombre",)


@admin.register(Municipio)
class MunicipioAdmin(admin.ModelAdmin):
    list_display = ("nombre", "estado")
    list_filter = ("estado",)
    search_fields = ("nombre",)


@admin.register(Parroquia)
class ParroquiaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "municipio")
    list_filter = ("municipio__estado",)
    search_fields = ("nombre",)


@admin.register(Direccion)
class DireccionAdmin(admin.ModelAdmin):
    list_display = ("parroquia", "detalle", "punto_referencia")
    search_fields = ("detalle", "punto_referencia")


@admin.register(Perfil)
class PerfilAdmin(admin.ModelAdmin):
    list_display = ("documento_formateado", "nombre_mostrar", "tipo_persona", "telefono")
    list_filter = ("tipo_persona", "tipo_documento")
    search_fields = ("numero_documento", "nombres", "apellidos", "nombre_organizacion")


@admin.register(RolFuncionario)
class RolFuncionarioAdmin(admin.ModelAdmin):
    list_display = (
        "codigo",
        "nombre",
        "puede_aprobar_docs",
        "puede_emitir_resolucion",
        "puede_versionar_tramites",
    )


@admin.register(AsignacionFuncionario)
class AsignacionFuncionarioAdmin(admin.ModelAdmin):
    list_display = ("perfil", "institucion", "sede", "rol", "codigo_empleado", "activo")
    list_filter = ("activo", "institucion", "rol")
    search_fields = ("perfil__numero_documento", "codigo_empleado", "institucion__siglas")
