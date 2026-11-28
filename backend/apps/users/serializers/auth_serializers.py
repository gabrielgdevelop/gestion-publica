from typing import Any
from rest_framework import serializers
from apps.users.models import Perfil, RolFuncionario, TipoDocumentoIdentidad


class TipoDocumentoSerializer(serializers.ModelSerializer):
    aplica_a = serializers.CharField(source="tipo_persona.codigo", read_only=True)
    tipo_persona = serializers.CharField(source="tipo_persona.codigo", read_only=True)

    class Meta:
        model = TipoDocumentoIdentidad
        fields = ["id", "codigo", "nombre", "regex_validacion", "aplica_a", "tipo_persona"]


class RolFuncionarioSerializer(serializers.ModelSerializer):
    permisos = serializers.SerializerMethodField()
    puede_aprobar_docs = serializers.BooleanField(read_only=True)
    puede_emitir_resolucion = serializers.BooleanField(read_only=True)
    puede_versionar_tramites = serializers.BooleanField(read_only=True)

    class Meta:
        model = RolFuncionario
        fields = [
            "id",
            "codigo",
            "nombre",
            "descripcion",
            "permisos",
            "puede_aprobar_docs",
            "puede_emitir_resolucion",
            "puede_versionar_tramites",
        ]

    def get_permisos(self, obj: RolFuncionario) -> list[str]:
        return sorted(obj.codigos_permisos)


class DireccionInputSerializer(serializers.Serializer):
    parroquia_id = serializers.IntegerField()
    detalle = serializers.CharField(max_length=255)
    punto_referencia = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")


class IniciarRegistroSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(min_length=8, write_only=True)
    tipo_persona = serializers.ChoiceField(
        choices=[("NATURAL", "Persona Natural"), ("ORGANIZACION", "Organización")]
    )
    tipo_documento_id = serializers.IntegerField()
    numero_documento = serializers.CharField(max_length=20)
    telefono = serializers.CharField(max_length=30, required=False, allow_blank=True, default="")

    nombres = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    apellidos = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    nombre_organizacion = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    firma_personal = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    fecha_nacimiento = serializers.DateField(required=False, allow_null=True, default=None)
    sexo = serializers.ChoiceField(
        choices=[("M", "Masculino"), ("F", "Femenino")],
        required=False,
        allow_blank=True,
        allow_null=True,
        default="",
    )
    rif = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")
    identidad_verificada_ocr = serializers.BooleanField(required=False, default=False)

    direccion = DireccionInputSerializer(required=False, allow_null=True, default=None)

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


class ActualizarPerfilSerializer(serializers.Serializer):
    nombres = serializers.CharField(max_length=150, required=False, allow_blank=True)
    apellidos = serializers.CharField(max_length=150, required=False, allow_blank=True)
    nombre_organizacion = serializers.CharField(max_length=150, required=False, allow_blank=True)
    firma_personal = serializers.CharField(max_length=150, required=False, allow_blank=True)
    telefono = serializers.CharField(max_length=30, required=False, allow_blank=True)
    fecha_nacimiento = serializers.DateField(required=False, allow_null=True)
    sexo = serializers.ChoiceField(
        choices=[("M", "Masculino"), ("F", "Femenino")],
        required=False,
        allow_blank=True,
        allow_null=True,
    )
    rif = serializers.CharField(max_length=20, required=False, allow_blank=True)


class CambiarCorreoSerializer(serializers.Serializer):
    password_actual = serializers.CharField(write_only=True)
    nuevo_email = serializers.EmailField()


class ConfirmarCambioCorreoSerializer(serializers.Serializer):
    codigo = serializers.RegexField(regex=r"^\d{6}$")


class CambiarPasswordSerializer(serializers.Serializer):
    password_actual = serializers.CharField(write_only=True)
    nueva_password = serializers.CharField(min_length=8, write_only=True)
