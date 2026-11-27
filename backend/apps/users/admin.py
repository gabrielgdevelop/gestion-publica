from django.contrib import admin
from apps.users.models import (
    AsignacionFuncionario,
    Direccion,
    Estado,
    Municipio,
    Parroquia,
    Perfil,
    PerfilDireccion,
    PerfilRegistroFiscal,
    Permiso,
    RegistroFiscal,
    RolFuncionario,
    RolPermiso,
    Sexo,
    TipoDocumentoIdentidad,
    TipoPersona,
)


@admin.register(TipoPersona)
class TipoPersonaAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre")


@admin.register(Sexo)
class SexoAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre")


@admin.register(TipoDocumentoIdentidad)
class TipoDocumentoIdentidadAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre", "tipo_persona", "regex_validacion", "activo")
    list_filter = ("tipo_persona", "activo")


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
    list_filter = ("tipo_documento__tipo_persona", "tipo_documento")
    search_fields = ("numero_documento", "denominacion_principal", "denominacion_secundaria")


@admin.register(RegistroFiscal)
class RegistroFiscalAdmin(admin.ModelAdmin):
    list_display = ("rif_formateado", "tipo_documento", "numero_rif", "verificado_seniat")
    list_filter = ("tipo_documento", "verificado_seniat")
    search_fields = ("numero_rif",)


@admin.register(PerfilRegistroFiscal)
class PerfilRegistroFiscalAdmin(admin.ModelAdmin):
    list_display = ("perfil", "registro_fiscal", "es_principal", "activo")
    list_filter = ("es_principal", "activo")


@admin.register(PerfilDireccion)
class PerfilDireccionAdmin(admin.ModelAdmin):
    list_display = ("perfil", "direccion", "es_principal", "activo")
    list_filter = ("es_principal", "activo")


@admin.register(Permiso)
class PermisoAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre")


@admin.register(RolFuncionario)
class RolFuncionarioAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre")


@admin.register(RolPermiso)
class RolPermisoAdmin(admin.ModelAdmin):
    list_display = ("rol", "permiso")
    list_filter = ("rol", "permiso")


@admin.register(AsignacionFuncionario)
class AsignacionFuncionarioAdmin(admin.ModelAdmin):
    list_display = ("perfil", "institucion", "sede", "rol", "codigo_empleado", "activo")
    list_filter = ("activo", "institucion", "rol")
    search_fields = ("perfil__numero_documento", "codigo_empleado", "institucion__siglas")
