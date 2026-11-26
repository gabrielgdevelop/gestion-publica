from typing import Any
from django.contrib.auth import authenticate
from rest_framework.exceptions import AuthenticationFailed
from apps.users.selectors.usuario_selectors import obtener_usuario_por_correo
from .sesion import construir_payload_sesion


def autenticar_por_correo(email: str, password: str) -> dict[str, Any]:
    user_obj = obtener_usuario_por_correo(email.strip().lower())
    if not user_obj:
        raise AuthenticationFailed("Correo o contraseña incorrectos.")

    user = authenticate(username=user_obj.username, password=password)
    if not user or not hasattr(user, "perfil"):
        raise AuthenticationFailed("Correo o contraseña incorrectos.")

    return construir_payload_sesion(user, user.perfil)