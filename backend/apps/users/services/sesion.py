from typing import Any
from django.contrib.auth.models import User
from rest_framework_simplejwt.tokens import RefreshToken
from apps.users.models import Perfil


def serializar_usuario_sesion(user: User, perfil: Perfil) -> dict[str, Any]:
    direccion = perfil.direccion
    rol_contexto = (
        "CIUDADANO"
        if perfil.tipo_persona == Perfil.TipoPersona.NATURAL
        else "ORGANIZACION"
    )

    return {
        "uuid": str(perfil.id),
        "email": user.email,
        "tipo_persona": perfil.tipo_persona,
        "rol_contexto": rol_contexto,
        "nombre_mostrar": perfil.nombre_mostrar,
        "nombres": perfil.nombres,
        "apellidos": perfil.apellidos,
        "nombre_organizacion": perfil.nombre_organizacion,
        "firma_personal": perfil.firma_personal,
        "telefono": perfil.telefono,
        "tipo_documento": {
            "id": str(perfil.tipo_documento.id),
            "codigo": perfil.tipo_documento.codigo,
            "nombre": perfil.tipo_documento.nombre,
        },
        "numero_documento": perfil.numero_documento,
        "direccion": {
            "id": str(direccion.id),
            "estado": direccion.parroquia.municipio.estado.nombre,
            "municipio": direccion.parroquia.municipio.nombre,
            "parroquia": direccion.parroquia.nombre,
            "detalle": direccion.detalle,
            "punto_referencia": direccion.punto_referencia,
        },
        "es_funcionario": user.is_staff,
        "asignaciones": [],
    }


def construir_payload_sesion(user: User, perfil: Perfil) -> dict[str, Any]:
    refresh = RefreshToken.for_user(user)
    usuario_payload = serializar_usuario_sesion(user, perfil)

    refresh["perfil_uuid"] = usuario_payload["uuid"]
    refresh["rol_contexto"] = usuario_payload["rol_contexto"]

    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "usuario": usuario_payload,
    }
