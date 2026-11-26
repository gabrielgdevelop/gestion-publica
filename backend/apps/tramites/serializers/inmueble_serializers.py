from rest_framework import serializers
from apps.tramites.models import Inmueble


class InmuebleSerializer(serializers.ModelSerializer):
    direccion = serializers.SerializerMethodField()
    propietario = serializers.CharField(source="propietario_perfil.nombre_mostrar", read_only=True)

    class Meta:
        model = Inmueble
        fields = [
            "id",
            "tipo_inmueble",
            "ficha_catastral",
            "matricula_registral",
            "area_terreno_m2",
            "area_construccion_m2",
            "propietario",
            "direccion",
            "creado_en",
        ]

    def get_direccion(self, obj: Inmueble) -> dict:
        d = obj.direccion
        return {
            "id": str(d.id),
            "estado": d.parroquia.municipio.estado.nombre,
            "municipio": d.parroquia.municipio.nombre,
            "parroquia": d.parroquia.nombre,
            "detalle": d.detalle,
            "punto_referencia": d.punto_referencia,
        }


class CrearInmuebleSerializer(serializers.Serializer):
    parroquia_id = serializers.UUIDField()
    detalle_direccion = serializers.CharField(max_length=255)
    punto_referencia = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    tipo_inmueble = serializers.ChoiceField(choices=Inmueble.TipoInmueble.choices)
    ficha_catastral = serializers.CharField(max_length=80, required=False, allow_blank=True, allow_null=True)
    matricula_registral = serializers.CharField(max_length=80, required=False, allow_blank=True, default="")
    area_terreno_m2 = serializers.DecimalField(max_digits=12, decimal_places=2, required=False, allow_null=True)
    area_construccion_m2 = serializers.DecimalField(max_digits=12, decimal_places=2, required=False, allow_null=True)
