from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.core.services.auditoria import registrar_auditoria
from apps.users.selectors.usuario_selectors import obtener_perfil_por_user
from apps.users.serializers.auth_serializers import (
    ActualizarPerfilSerializer,
    CambiarCorreoSerializer,
    CambiarPasswordSerializer,
)
from apps.users.services.cuenta import (
    actualizar_datos_perfil,
    cambiar_correo_cuenta,
    cambiar_password_cuenta,
)
from apps.users.services.sesion import serializar_usuario_sesion


@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def patch_mi_perfil(request: Request) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    if not perfil:
        return Response({"detail": "Perfil no encontrado."}, status=status.HTTP_404_NOT_FOUND)

    serializer = ActualizarPerfilSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    perfil_actualizado = actualizar_datos_perfil(request.user, perfil, serializer.validated_data)

    registrar_auditoria(request, "PERFIL_ACTUALIZADO", "Perfil", entidad_id=perfil_actualizado.id)
    perfil_refrescado = obtener_perfil_por_user(request.user)
    return Response(
        {"usuario": serializar_usuario_sesion(request.user, perfil_refrescado or perfil_actualizado)}
    )


@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def patch_cambiar_correo(request: Request) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    if not perfil:
        return Response({"detail": "Perfil no encontrado."}, status=status.HTTP_404_NOT_FOUND)

    serializer = CambiarCorreoSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    user = cambiar_correo_cuenta(
        request.user,
        password_actual=data["password_actual"],
        nuevo_email=data["nuevo_email"],
    )
    registrar_auditoria(request, "CORREO_ACTUALIZADO", "Perfil", entidad_id=perfil.id)
    return Response({"usuario": serializar_usuario_sesion(user, perfil)})


@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def patch_cambiar_password(request: Request) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    if not perfil:
        return Response({"detail": "Perfil no encontrado."}, status=status.HTTP_404_NOT_FOUND)

    serializer = CambiarPasswordSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    cambiar_password_cuenta(
        request.user,
        password_actual=data["password_actual"],
        nueva_password=data["nueva_password"],
    )
    registrar_auditoria(request, "CONTRASENA_ACTUALIZADA", "Perfil", entidad_id=perfil.id)
    return Response({"detail": "Tu contraseña ha sido actualizada correctamente."})
