from rest_framework import serializers
from apps.instituciones.serializers.institucion_serializers import InstitucionSerializer
from apps.tramites.models import (
    CategoriaTramite,
    ConceptoPago,
    EstadoDocumento,
    EstadoSolicitud,
    OpcionRegla,
    ReglaCondicional,
    TipoTramite,
)


class CategoriaTramiteSerializer(serializers.ModelSerializer):
    class Meta:
        model = CategoriaTramite
        fields = ["id", "nombre", "slug", "icono"]


class EstadoSolicitudSerializer(serializers.ModelSerializer):
    class Meta:
        model = EstadoSolicitud
        fields = ["id", "codigo", "nombre", "color_ui", "es_estado_final", "orden"]


class EstadoDocumentoSerializer(serializers.ModelSerializer):
    class Meta:
        model = EstadoDocumento
        fields = ["id", "codigo", "nombre"]


class TramiteResumenSerializer(serializers.ModelSerializer):
    institucion = InstitucionSerializer(read_only=True)
    descripcionCorta = serializers.CharField(source="descripcion_corta")
    categoria = serializers.CharField(source="categoria.nombre")
    categoria_slug = serializers.CharField(source="categoria.slug")
    tiempo_estimado = serializers.CharField(source="tiempo_estimado.nombre", read_only=True)
    costo_base = serializers.CharField(read_only=True)
    moneda_base = serializers.CharField(source="moneda_base.codigo", read_only=True)

    class Meta:
        model = TipoTramite
        fields = [
            "id",
            "slug",
            "titulo",
            "descripcionCorta",
            "categoria",
            "categoria_slug",
            "institucion",
            "tiempo_estimado",
            "monto_base_usd",
            "moneda_base",
            "costo_base",
            "requiere_cita",
            "version",
        ]


class OpcionReglaSerializer(serializers.ModelSerializer):
    class Meta:
        model = OpcionRegla
        fields = ["id", "valor", "etiqueta", "orden"]


class ReglaCondicionalSerializer(serializers.ModelSerializer):
    opciones = OpcionReglaSerializer(many=True, read_only=True)

    class Meta:
        model = ReglaCondicional
        fields = ["id", "clave", "pregunta", "orden", "opciones"]


class ConceptoPagoSerializer(serializers.ModelSerializer):
    opcion_activadora_id = serializers.IntegerField(read_only=True)
    moneda = serializers.CharField(source="moneda.codigo", read_only=True)

    class Meta:
        model = ConceptoPago
        fields = ["id", "codigo", "nombre", "monto", "moneda", "es_exoneracion", "opcion_activadora_id"]


class TramiteDetalleSerializer(serializers.ModelSerializer):
    institucion = InstitucionSerializer(read_only=True)
    categoria = CategoriaTramiteSerializer(read_only=True)
    reglas = ReglaCondicionalSerializer(many=True, read_only=True)
    conceptos_pago = ConceptoPagoSerializer(many=True, read_only=True)
    canal = serializers.CharField(source="canal.nombre", read_only=True)
    vigencia = serializers.CharField(source="vigencia.nombre", read_only=True)
    tiempo_estimado = serializers.CharField(source="tiempo_estimado.nombre", read_only=True)
    moneda_base = serializers.CharField(source="moneda_base.codigo", read_only=True)
    costo_base = serializers.CharField(read_only=True)

    class Meta:
        model = TipoTramite
        fields = [
            "id",
            "slug",
            "titulo",
            "descripcion_corta",
            "categoria",
            "institucion",
            "tiempo_estimado",
            "monto_base_usd",
            "moneda_base",
            "costo_base",
            "vigencia",
            "canal",
            "requiere_cita",
            "version",
            "reglas",
            "conceptos_pago",
        ]
