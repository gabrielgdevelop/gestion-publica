"""Vistas públicas para Recuperación de Contraseña y Recuperación de Cuenta."""

from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
    throttle_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response

from apps.core.services.auditoria import registrar_auditoria
from apps.core.throttles import AuthBurstThrottle
from apps.users.authentication import adjuntar_cookies_sesion
from apps.users.services.recuperacion import (
    buscar_cuenta_para_recuperar,
    completar_recuperacion_cuenta,
    confirmar_recuperacion_clave,
    solicitar_recuperacion_clave,
    verificar_acceso_recuperacion,
)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([AuthBurstThrottle])
def post_solicitar_recuperacion_clave(request: Request) -> Response:
    email = str(request.data.get("email") or "").strip()
    resultado = solicitar_recuperacion_clave(email)
    registrar_auditoria(request, "PASSWORD_RESET_OTP_ENVIADO", "User", detalle={"email": resultado["email"]})
    return Response(resultado)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([AuthBurstThrottle])
def post_confirmar_recuperacion_clave(request: Request) -> Response:
    resultado = confirmar_recuperacion_clave(
        email=str(request.data.get("email") or ""),
        codigo=str(request.data.get("codigo") or ""),
        nueva_password=str(request.data.get("nueva_password") or ""),
        confirmar_password=str(request.data.get("confirmar_password") or ""),
    )
    registrar_auditoria(
        request,
        "PASSWORD_RESET_COMPLETADO",
        "User",
        detalle={"email": str(request.data.get("email") or "").strip().lower()},
    )
    return Response(resultado)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([AuthBurstThrottle])
def post_buscar_cuenta_recuperacion(request: Request) -> Response:
    email = str(request.data.get("email") or "").strip()
    resultado = buscar_cuenta_para_recuperar(email)
    return Response(resultado)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([AuthBurstThrottle])
def post_verificar_recuperacion_cuenta(request: Request) -> Response:
    email = str(request.data.get("email") or "").strip()
    metodo = str(request.data.get("metodo") or "").strip().lower()
    telefono = str(request.data.get("telefono") or "").strip()
    ultima_password = str(request.data.get("ultima_password") or "")
    resultado = verificar_acceso_recuperacion(
        email=email,
        metodo=metodo,
        telefono=telefono,
        ultima_password=ultima_password,
    )
    registrar_auditoria(
        request,
        "ACCOUNT_RECOVERY_VERIFICADA",
        "User",
        detalle={"email": resultado["email"], "metodo": metodo},
    )
    return Response(resultado)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([AuthBurstThrottle])
def post_completar_recuperacion_cuenta(request: Request) -> Response:
    payload = completar_recuperacion_cuenta(
        email=str(request.data.get("email") or ""),
        codigo=str(request.data.get("codigo") or ""),
        nueva_password=str(request.data.get("nueva_password") or ""),
        confirmar_password=str(request.data.get("confirmar_password") or ""),
    )
    registrar_auditoria(
        request,
        "ACCOUNT_RECOVERY_COMPLETADA",
        "Perfil",
        entidad_id=payload["usuario"]["uuid"],
    )
    resp = Response({"usuario": payload["usuario"], "access": payload["access"]})
    return adjuntar_cookies_sesion(resp, payload["access"], payload["refresh"])
