from rest_framework import serializers
from apps.tramites.models import Institucion, OpcionRegla, ReglaCondicional, TipoTramite


class InstitucionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Institucion
        fields = ["id", "siglas", "nombre"]


class TramiteResumenSerializer(serializers.ModelSerializer):
    institucion = InstitucionSerializer(read_only=True)
    descripcionCorta = serializers.CharField(source="descripcion_corta")
    categoria = serializers.CharField(source="categoria.nombre")

    class Meta:
        model = TipoTramite
        fields = ["id", "slug", "titulo", "descripcionCorta", "categoria", "institucion", "version"]


class OpcionReglaSerializer(serializers.ModelSerializer):
    class Meta:
        model = OpcionRegla
        fields = ["id", "valor", "etiqueta", "orden"]


class ReglaCondicionalSerializer(serializers.ModelSerializer):
    opciones = OpcionReglaSerializer(many=True, read_only=True)

    class Meta:
        model = ReglaCondicional
        fields = ["id", "clave", "pregunta", "orden", "opciones"]


class TramiteDetalleSerializer(serializers.ModelSerializer):
    institucion = InstitucionSerializer(read_only=True)
    categoria = serializers.CharField(source="categoria.nombre")
    reglas = ReglaCondicionalSerializer(many=True, read_only=True)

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
            "costo",
            "vigencia",
            "canal",
            "ubicacion_oficinas",
            "version",
            "reglas",
        ]