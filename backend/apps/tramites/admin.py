from django.contrib import admin
from apps.tramites.models import (
    CampoRecaudo,
    CategoriaTramite,
    CitaTaquilla,
    ConceptoPago,
    DocumentoSolicitud,
    EstadoDocumento,
    EstadoSolicitud,
    HistorialEstadosSolicitud,
    OpcionRegla,
    ReglaCondicional,
    Requisito,
    SolicitudTramite,
    TipoRecaudo,
    TipoTramite,
    TramiteRequisito,
    ValorCampoDocumento,
    VerificacionRegistro,
)


@admin.register(CategoriaTramite)
class CategoriaTramiteAdmin(admin.ModelAdmin):
    list_display = ("nombre", "slug", "icono")


@admin.register(TipoRecaudo)
class TipoRecaudoAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre", "vigencia_dias", "requiere_vencimiento")


@admin.register(Requisito)
class RequisitoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "tipo_recaudo", "institucion_emisora", "formatos_permitidos", "tamano_max_mb")
    list_filter = ("tipo_recaudo", "institucion_emisora")
    search_fields = ("nombre",)


@admin.register(TipoTramite)
class TipoTramiteAdmin(admin.ModelAdmin):
    list_display = ("titulo", "institucion", "categoria", "version", "requiere_cita", "activo")
    list_filter = ("institucion", "categoria", "activo")
    search_fields = ("titulo", "slug")


@admin.register(ReglaCondicional)
class ReglaCondicionalAdmin(admin.ModelAdmin):
    list_display = ("tipo_tramite", "clave", "pregunta", "orden")
    list_filter = ("tipo_tramite",)


@admin.register(OpcionRegla)
class OpcionReglaAdmin(admin.ModelAdmin):
    list_display = ("regla", "valor", "etiqueta", "orden")


@admin.register(TramiteRequisito)
class TramiteRequisitoAdmin(admin.ModelAdmin):
    list_display = ("tipo_tramite", "requisito", "opcion_activadora", "es_obligatorio")
    list_filter = ("tipo_tramite", "es_obligatorio")


@admin.register(ConceptoPago)
class ConceptoPagoAdmin(admin.ModelAdmin):
    list_display = ("tipo_tramite", "codigo", "nombre", "monto", "moneda", "es_exoneracion")
    list_filter = ("tipo_tramite", "es_exoneracion")


@admin.register(EstadoSolicitud)
class EstadoSolicitudAdmin(admin.ModelAdmin):
    list_display = ("orden", "codigo", "nombre", "color_ui", "es_estado_final")


@admin.register(EstadoDocumento)
class EstadoDocumentoAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre")


# [FASE 2] InmuebleAdmin comentado temporalmente en modelo base SAIME/SAREN/SENIAT


@admin.register(SolicitudTramite)
class SolicitudTramiteAdmin(admin.ModelAdmin):
    list_display = ("codigo_expediente", "tipo_tramite", "solicitante_perfil", "estado_actual", "creado_en")
    list_filter = ("estado_actual", "tipo_tramite__institucion")
    search_fields = ("codigo_expediente", "solicitante_perfil__numero_documento")


@admin.register(DocumentoSolicitud)
class DocumentoSolicitudAdmin(admin.ModelAdmin):
    list_display = ("solicitud", "requisito", "estado", "revisado_por_perfil", "actualizado_en")
    list_filter = ("estado",)


@admin.register(HistorialEstadosSolicitud)
class HistorialEstadosSolicitudAdmin(admin.ModelAdmin):
    list_display = ("solicitud", "estado_anterior", "estado_nuevo", "actor_perfil", "institucion", "creado_en")
    readonly_fields = ("id", "solicitud", "estado_anterior", "estado_nuevo", "actor_perfil", "institucion", "observacion", "creado_en")

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CitaTaquilla)
class CitaTaquillaAdmin(admin.ModelAdmin):
    list_display = ("solicitud", "sede", "fecha", "bloque_horario", "estado_cita", "atendido_por_perfil")
    list_filter = ("estado_cita", "sede")


@admin.register(CampoRecaudo)
class CampoRecaudoAdmin(admin.ModelAdmin):
    list_display = ("tipo_recaudo", "clave", "etiqueta", "tipo_dato", "requerido", "orden")
    list_filter = ("tipo_recaudo", "tipo_dato", "requerido")


@admin.register(ValorCampoDocumento)
class ValorCampoDocumentoAdmin(admin.ModelAdmin):
    list_display = ("documento", "campo", "valor")


@admin.register(VerificacionRegistro)
class VerificacionRegistroAdmin(admin.ModelAdmin):
    list_display = (
        "codigo_verificacion",
        "tipo_verificacion",
        "resultado",
        "institucion_verificadora",
        "verificado_por_perfil",
        "creado_en",
    )
    list_filter = ("tipo_verificacion", "resultado", "institucion_verificadora")
    search_fields = ("codigo_verificacion", "solicitud__codigo_expediente")
    readonly_fields = ("id", "sello_hmac", "creado_en")
