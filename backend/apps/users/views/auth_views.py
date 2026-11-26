from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response

from apps.core.services.auditoria import registrar_auditoria
from apps.core.throttles import AuthBurstThrottle
from apps.users.selectors.usuario_selectors import listar_tipos_documento_activos
from apps.users.serializers.auth_serializers import (
    ConfirmarRegistroSerializer,
    IniciarRegistroSerializer,
    LoginEmailSerializer,
    TipoDocumentoSerializer,
)
from apps.users.services.login import autenticar_por_correo
from apps.users.services.registro import confirmar_registro_otp, iniciar_registro_otp


@api_view(["GET"])
@permission_classes([AllowAny])
def get_tipos_documento(request: Request) -> Response:
    tipos = listar_tipos_documento_activos()
    return Response(TipoDocumentoSerializer(tipos, many=True).data)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AuthBurstThrottle])
def post_iniciar_registro(request: Request) -> Response:
    serializer = IniciarRegistroSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    email = iniciar_registro_otp(serializer.validated_data)
    registrar_auditoria(request, "REGISTRO_OTP_INICIADO", "Perfil", detalle={"email": email})
    return Response({"detail": "Código enviado.", "email": email})


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AuthBurstThrottle])
def post_confirmar_registro(request: Request) -> Response:
    serializer = ConfirmarRegistroSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    payload = confirmar_registro_otp(email=data["email"], codigo=data["codigo"])
    registrar_auditoria(request, "REGISTRO_COMPLETADO", "Perfil", entidad_id=payload["usuario"]["uuid"])
    return Response(payload, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AuthBurstThrottle])
def post_login(request: Request) -> Response:
    serializer = LoginEmailSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    payload = autenticar_por_correo(email=data["email"], password=data["password"])
    registrar_auditoria(request, "LOGIN_EXITOSO", "Perfil", entidad_id=payload["usuario"]["uuid"])
    return Response(payload)