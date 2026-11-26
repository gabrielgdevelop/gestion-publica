from typing import Any
from django.contrib.auth.models import User
from rest_framework_simplejwt.tokens import RefreshToken
from apps.users.models import Perfil


def construir_payload_sesion(user: User, perfil: Perfil) -> dict[str, Any]:
    refresh = RefreshToken.for_user(user)
    direccion = perfil.direccion

    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "usuario": {
            "uuid": str(perfil.id),
            "email": user.email,
            "tipo_persona": perfil.tipo_persona,
            "nombre_mostrar": perfil.nombre_mostrar,
            "nombres": perfil.nombres,
            "apellidos": perfil.apellidos,
            "nombre_organizacion": perfil.nombre_organizacion,
            "firma_personal": perfil.firma_personal,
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
            },
            "es_funcionario": user.is_staff,
        },
    }