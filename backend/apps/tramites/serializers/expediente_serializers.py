from rest_framework import serializers
from apps.instituciones.serializers.institucion_serializers import SedeSerializer
from apps.tramites.models import (
    CitaTaquilla,
    DocumentoSolicitud,
    HistorialEstadosSolicitud,
    SolicitudTramite,
    VerificacionRegistro,
)
from .tramite_serializers import EstadoDocumentoSerializer, EstadoSolicitudSerializer


class DocumentoSolicitudSerializer(serializers.ModelSerializer):
    estado = EstadoDocumentoSerializer(read_only=True)
    requisito_id = serializers.IntegerField(source="requisito.id", read_only=True)
    requisito_nombre = serializers.CharField(source="requisito.nombre", read_only=True)
    requisito_descripcion = serializers.CharField(source="requisito.descripcion", read_only=True)
    tipo_recaudo = serializers.CharField(source="requisito.tipo_recaudo.nombre", read_only=True)
    formatos_permitidos = serializers.CharField(source="requisito.formatos_permitidos", read_only=True)
    tamano_max_mb = serializers.IntegerField(source="requisito.tamano_max_mb", read_only=True)
    institucion_emisora = serializers.SerializerMethodField()
    revisado_por = serializers.SerializerMethodField()
    nombre_original = serializers.CharField(read_only=True)
    tamano_bytes = serializers.IntegerField(read_only=True)
    sha256_hash = serializers.CharField(read_only=True)
    sello_hmac = serializers.CharField(read_only=True)
    algoritmo_hash = serializers.CharField(read_only=True)
    version_actual = serializers.IntegerField(read_only=True)

    class Meta:
        model = DocumentoSolicitud
        fields = [
            "id",
            "requisito_id",
            "requisito_nombre",
            "requisito_descripcion",
            "tipo_recaudo",
            "formatos_permitidos",
            "tamano_max_mb",
            "institucion_emisora",
            "estado",
            "nombre_original",
            "tamano_bytes",
            "sha256_hash",
            "sello_hmac",
            "algoritmo_hash",
            "version_actual",
            "fecha_emision_doc",
            "fecha_vencimiento_doc",
            "observacion_revision",
            "revisado_por",
            "actualizado_en",
        ]

    def get_institucion_emisora(self, obj: DocumentoSolicitud) -> str | None:
        return obj.requisito.institucion_emisora.siglas if obj.requisito.institucion_emisora else None

    def get_revisado_por(self, obj: DocumentoSolicitud) -> str | None:
        return obj.revisado_por_perfil.nombre_mostrar if obj.revisado_por_perfil else None


class HistorialEstadoSerializer(serializers.ModelSerializer):
    estado_anterior = EstadoSolicitudSerializer(read_only=True)
    estado_nuevo = EstadoSolicitudSerializer(read_only=True)
    actor_nombre = serializers.CharField(source="actor_perfil.nombre_mostrar", read_only=True)
    institucion_siglas = serializers.SerializerMethodField()

    class Meta:
        model = HistorialEstadosSolicitud
        fields = [
            "id",
            "estado_anterior",
            "estado_nuevo",
            "actor_nombre",
            "institucion_siglas",
            "observacion",
            "creado_en",
        ]

    def get_institucion_siglas(self, obj: HistorialEstadosSolicitud) -> str | None:
        return obj.institucion.siglas if obj.institucion else None


class CitaTaquillaSerializer(serializers.ModelSerializer):
    sede = SedeSerializer(read_only=True)
    estado_cita = serializers.CharField(source="estado_cita.codigo", read_only=True)
    bloque_horario = serializers.CharField(source="bloque_horario.etiqueta", read_only=True)
    atendido_por = serializers.SerializerMethodField()
    requiere_autorizacion_superior = serializers.SerializerMethodField()
    motivo_plazo_largo = serializers.SerializerMethodField()

    class Meta:
        model = CitaTaquilla
        fields = [
            "id",
            "sede",
            "fecha",
            "bloque_horario",
            "estado_cita",
            "atendido_por",
            "requiere_autorizacion_superior",
            "motivo_plazo_largo",
            "creado_en",
        ]

    def get_atendido_por(self, obj: CitaTaquilla) -> str | None:
        return obj.atendido_por_perfil.nombre_mostrar if obj.atendido_por_perfil else None

    def get_requiere_autorizacion_superior(self, obj: CitaTaquilla) -> bool:
        return obj.estado_cita.codigo == "PENDIENTE_SUPERIOR"

    def get_motivo_plazo_largo(self, obj: CitaTaquilla) -> str:
        if obj.estado_cita.codigo != "PENDIENTE_SUPERIOR":
            return ""
        hist = (
            obj.solicitud.historial_estados.filter(observacion__icontains="superior")
            .order_by("-creado_en")
            .first()
        )
        return hist.observacion if hist else ""


class VerificacionRegistroSerializer(serializers.ModelSerializer):
    tipo_verificacion = serializers.CharField(source="tipo_verificacion.codigo", read_only=True)
    resultado = serializers.CharField(source="resultado.codigo", read_only=True)
    institucion_siglas = serializers.SerializerMethodField()
    verificado_por = serializers.SerializerMethodField()

    class Meta:
        model = VerificacionRegistro
        fields = [
            "id",
            "tipo_verificacion",
            "resultado",
            "institucion_siglas",
            "verificado_por",
            "codigo_verificacion",
            "sello_hmac",
            "observacion",
            "vigente_hasta",
            "creado_en",
        ]

    def get_institucion_siglas(self, obj: VerificacionRegistro) -> str | None:
        return obj.institucion_verificadora.siglas if obj.institucion_verificadora else None

    def get_verificado_por(self, obj: VerificacionRegistro) -> str | None:
        return obj.verificado_por_perfil.nombre_mostrar if obj.verificado_por_perfil else None


class SolicitudTramiteSerializer(serializers.ModelSerializer):
    tramite_titulo = serializers.CharField(source="tipo_tramite.titulo", read_only=True)
    tramite_slug = serializers.CharField(source="tipo_tramite.slug", read_only=True)
    tramite_canal = serializers.CharField(source="tipo_tramite.canal.nombre", read_only=True)
    tramite_monto_usd = serializers.DecimalField(
        source="tipo_tramite.monto_base_usd",
        max_digits=10,
        decimal_places=2,
        read_only=True,
    )
    institucion = serializers.CharField(source="tipo_tramite.institucion.siglas", read_only=True)
    tipo_entidad = serializers.CharField(source="tipo_tramite.institucion.tipo_entidad.codigo", read_only=True)
    solicitante = serializers.SerializerMethodField()
    estado_actual = EstadoSolicitudSerializer(read_only=True)
    sede_asignada = SedeSerializer(read_only=True)
    documentos = DocumentoSolicitudSerializer(many=True, read_only=True)
    historial_estados = HistorialEstadoSerializer(many=True, read_only=True)
    verificaciones = VerificacionRegistroSerializer(many=True, read_only=True)
    cita_taquilla = serializers.SerializerMethodField()
    instruccion_institucional = serializers.SerializerMethodField()
    pago_movil = serializers.SerializerMethodField()

    class Meta:
        model = SolicitudTramite
        fields = [
            "id",
            "codigo_expediente",
            "qr_token_hash",
            "tramite_titulo",
            "tramite_slug",
            "tramite_canal",
            "tramite_monto_usd",
            "institucion",
            "tipo_entidad",
            "version_tramite",
            "solicitante",
            "estado_actual",
            "sede_asignada",
            "respuestas_reglas",
            "documentos",
            "historial_estados",
            "verificaciones",
            "cita_taquilla",
            "instruccion_institucional",
            "pago_movil",
            "creado_en",
            "actualizado_en",
        ]

    def get_instruccion_institucional(self, obj: SolicitudTramite) -> str | None:
        ultimo = (
            obj.historial_estados.filter(institucion__isnull=False)
            .exclude(observacion="")
            .order_by("-creado_en")
            .first()
        )
        return ultimo.observacion if ultimo else None

    def get_pago_movil(self, obj: SolicitudTramite) -> dict | None:
        from apps.pagos.models import OrdenPago, ReportePagoMovil

        orden = (
            OrdenPago.objects.select_related("estado")
            .filter(solicitud=obj)
            .order_by("-creado_en")
            .first()
        )
        if not orden:
            return None
        reporte = (
            ReportePagoMovil.objects.select_related("banco_emisor")
            .filter(orden_pago=orden)
            .order_by("-creado_en")
            .first()
        )
        return {
            "codigo_orden": orden.codigo_orden,
            "estado_orden": orden.estado.codigo,
            "monto_usd": str(orden.monto_usd),
            "monto_bs": str(orden.monto_bs),
            "tasa_bcv": str(orden.tasa_bcv_congelada),
            "reporte_id": reporte.id if reporte else None,
            "banco_emisor_codigo": reporte.banco_emisor.codigo if reporte else None,
            "telefono_emisor": reporte.telefono_emisor if reporte else None,
            "cedula_titular": reporte.cedula_titular if reporte else None,
            "numero_referencia": reporte.numero_referencia if reporte else None,
            "fecha_pago": reporte.fecha_pago.isoformat() if reporte and reporte.fecha_pago else None,
            "tiene_captura": bool(reporte and reporte.captura_comprobante),
            "captura_nombre": reporte.captura_comprobante.name.split("/")[-1]
            if reporte and reporte.captura_comprobante
            else None,
            "conciliado": bool(reporte.conciliado) if reporte else False,
            "motivo_rechazo": reporte.motivo_rechazo if reporte else "",
        }

    def get_solicitante(self, obj: SolicitudTramite) -> dict:
        p = obj.solicitante_perfil
        return {
            "uuid": str(p.id),
            "nombre": p.nombre_mostrar,
            "documento": p.documento_formateado,
            "tipo_persona": p.tipo_persona,
        }

    def get_cita_taquilla(self, obj: SolicitudTramite) -> dict | None:
        cita = getattr(obj, "cita_taquilla", None)
        return CitaTaquillaSerializer(cita).data if cita else None


class CrearSolicitudSerializer(serializers.Serializer):
    respuestas_reglas = serializers.DictField(child=serializers.CharField(), required=False, default=dict)
    sede_asignada_id = serializers.IntegerField(required=False, allow_null=True)


class AgendarCitaSerializer(serializers.Serializer):
    sede_id = serializers.IntegerField()
    fecha = serializers.DateField()
    bloque_horario = serializers.CharField(max_length=40)

    def validate_fecha(self, value):
        from datetime import date
        if value < date.today():
            raise serializers.ValidationError("La fecha de la cita no puede ser anterior a hoy.")
        if value.year > date.today().year + 5:
            raise serializers.ValidationError(
                f"Ingresa una fecha válida de 4 dígitos (hasta {date.today().year + 5})."
            )
        return value


class RevisarDocumentoBackofficeSerializer(serializers.Serializer):
    estado_codigo = serializers.ChoiceField(
        choices=["EN_REVISION", "APROBADO", "RECHAZADO", "VENCIDO"]
    )
    observacion = serializers.CharField(required=False, allow_blank=True, default="")


class TransicionEstadoBackofficeSerializer(serializers.Serializer):
    estado_codigo = serializers.CharField(max_length=40)
    observacion = serializers.CharField(required=False, allow_blank=True, default="")
