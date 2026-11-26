from rest_framework import serializers
from apps.instituciones.models import Institucion, Sede, TipoEntidad


class TipoEntidadSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoEntidad
        fields = ["id", "codigo", "nombre", "descripcion"]


class InstitucionSerializer(serializers.ModelSerializer):
    tipo_entidad = TipoEntidadSerializer(read_only=True)

    class Meta:
        model = Institucion
        fields = ["id", "siglas", "nombre", "soporta_interoperabilidad", "tipo_entidad"]


class SedeSerializer(serializers.ModelSerializer):
    institucion_siglas = serializers.CharField(source="institucion.siglas", read_only=True)
    direccion = serializers.SerializerMethodField()

    class Meta:
        model = Sede
        fields = [
            "id",
            "nombre",
            "institucion_siglas",
            "horario_atencion",
            "capacidad_diaria_citas",
            "activa",
            "direccion",
        ]

    def get_direccion(self, obj: Sede) -> dict:
        d = obj.direccion
        return {
            "id": str(d.id),
            "estado": d.parroquia.municipio.estado.nombre,
            "municipio": d.parroquia.municipio.nombre,
            "parroquia": d.parroquia.nombre,
            "detalle": d.detalle,
            "punto_referencia": d.punto_referencia,
        }
