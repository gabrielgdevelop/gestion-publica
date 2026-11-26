from typing import Any
from rest_framework import serializers
from apps.users.models import Perfil, TipoDocumento


class TipoDocumentoSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoDocumento
        fields = ["id", "codigo", "nombre"]


class DireccionInputSerializer(serializers.Serializer):
    parroquia_id = serializers.UUIDField()
    detalle = serializers.CharField(max_length=255)


class IniciarRegistroSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(min_length=8, write_only=True)
    tipo_persona = serializers.ChoiceField(choices=Perfil.TipoPersona.choices)
    tipo_documento_id = serializers.UUIDField()
    numero_documento = serializers.RegexField(regex=r"^\d{6,15}$")

    nombres = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    apellidos = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    nombre_organizacion = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    firma_personal = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")

    direccion = DireccionInputSerializer()

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        tipo = attrs["tipo_persona"]
        if tipo == Perfil.TipoPersona.NATURAL:
            if not attrs.get("nombres", "").strip() or not attrs.get("apellidos", "").strip():
                raise serializers.ValidationError({"detail": "Ingresa tus nombres y apellidos."})
        elif tipo == Perfil.TipoPersona.ORGANIZACION:
            if not attrs.get("nombre_organizacion", "").strip() or not attrs.get("firma_personal", "").strip():
                raise serializers.ValidationError(
                    {"detail": "Ingresa el nombre de la organización y su firma personal."}
                )
        return attrs


class ConfirmarRegistroSerializer(serializers.Serializer):
    email = serializers.EmailField()
    codigo = serializers.RegexField(regex=r"^\d{6}$")


class LoginEmailSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)