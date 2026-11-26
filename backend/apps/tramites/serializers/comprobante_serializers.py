from rest_framework import serializers
from apps.tramites.models import ComprobantePrevalidacion, DocumentoPrevalidado


class DocumentoPrevalidadoSerializer(serializers.ModelSerializer):
    requisito_nombre = serializers.CharField(source="requisito.nombre", read_only=True)

    class Meta:
        model = DocumentoPrevalidado
        fields = ["id", "requisito_nombre", "nombre_original", "tamano_bytes", "sha256_hash", "creado_en"]


class ComprobanteSerializer(serializers.ModelSerializer):
    tramite_titulo = serializers.CharField(source="tipo_tramite.titulo", read_only=True)
    institucion_siglas = serializers.CharField(source="tipo_tramite.institucion.siglas", read_only=True)
    documentos = DocumentoPrevalidadoSerializer(many=True, read_only=True)

    class Meta:
        model = ComprobantePrevalidacion
        fields = [
            "id",
            "codigo_expediente",
            "tramite_titulo",
            "institucion_siglas",
            "version_tramite",
            "respuestas",
            "resumen_requisitos",
            "documentos",
            "verificado_en_taquilla",
            "creado_en",
        ]