from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.core.services.auditoria import registrar_auditoria
from apps.core.throttles import AuthBurstThrottle
from apps.users.selectors.usuario_selectors import (
    listar_roles_funcionario,
    listar_tipos_documento_activos,
    obtener_perfil_por_user,
)
from apps.users.serializers.auth_serializers import (
    ConfirmarRegistroSerializer,
    IniciarRegistroSerializer,
    LoginEmailSerializer,
    RolFuncionarioSerializer,
    TipoDocumentoSerializer,
)
from apps.users.services.login import autenticar_por_correo
from apps.users.services.registro import confirmar_registro_otp, iniciar_registro_otp
from apps.users.services.sesion import serializar_usuario_sesion


@api_view(["GET"])
@permission_classes([AllowAny])
def get_tipos_documento(request: Request) -> Response:
    tipo_persona = request.query_params.get("tipo_persona")
    tipos = listar_tipos_documento_activos(tipo_persona=tipo_persona)
    return Response(TipoDocumentoSerializer(tipos, many=True).data)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_roles_funcionario(request: Request) -> Response:
    return Response(RolFuncionarioSerializer(listar_roles_funcionario(), many=True).data)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AuthBurstThrottle])
def post_iniciar_registro(request: Request) -> Response:
    serializer = IniciarRegistroSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    resultado = iniciar_registro_otp(serializer.validated_data)
    registrar_auditoria(request, "REGISTRO_OTP_INICIADO", "Perfil", detalle={"email": resultado["email"]})
    payload = {
        "detail": (
            "Código enviado a tu correo electrónico."
            if resultado["enviado_por_correo"]
            else "Código generado en modo local (sin servidor SMTP configurado)."
        ),
        "email": resultado["email"],
        "enviado_por_correo": resultado["enviado_por_correo"],
    }
    if "codigo_verificacion_local" in resultado:
        payload["codigo_verificacion_local"] = resultado["codigo_verificacion_local"]
    return Response(payload)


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


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_mi_sesion(request: Request) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    if not perfil:
        return Response({"detail": "Perfil no encontrado."}, status=status.HTTP_404_NOT_FOUND)
    return Response({"usuario": serializar_usuario_sesion(request.user, perfil)})
