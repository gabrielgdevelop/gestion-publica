from typing import Any
from django.contrib.auth.models import User
from rest_framework_simplejwt.tokens import RefreshToken
from apps.users.models import Perfil
from apps.users.selectors.usuario_selectors import listar_asignaciones_activas_perfil


def serializar_usuario_sesion(user: User, perfil: Perfil) -> dict[str, Any]:
    direccion = perfil.direccion
    asignaciones_qs = list(listar_asignaciones_activas_perfil(perfil))

    asignaciones_serializadas: list[dict[str, Any]] = []
    for asig in asignaciones_qs:
        sede_payload = None
        if asig.sede:
            sede_payload = {
                "id": str(asig.sede.id),
                "nombre": asig.sede.nombre,
                "municipio": asig.sede.direccion.parroquia.municipio.nombre,
                "estado": asig.sede.direccion.parroquia.municipio.estado.nombre,
            }
        asignaciones_serializadas.append(
            {
                "id": str(asig.id),
                "codigo_empleado": asig.codigo_empleado,
                "institucion": {
                    "id": str(asig.institucion.id),
                    "siglas": asig.institucion.siglas,
                    "nombre": asig.institucion.nombre,
                    "tipo_entidad": {
                        "id": str(asig.institucion.tipo_entidad.id),
                        "codigo": asig.institucion.tipo_entidad.codigo,
                        "nombre": asig.institucion.tipo_entidad.nombre,
                    },
                },
                "sede": sede_payload,
                "rol": {
                    "id": str(asig.rol.id),
                    "codigo": asig.rol.codigo,
                    "nombre": asig.rol.nombre,
                    "puede_aprobar_docs": asig.rol.puede_aprobar_docs,
                    "puede_emitir_resolucion": asig.rol.puede_emitir_resolucion,
                    "puede_versionar_tramites": asig.rol.puede_versionar_tramites,
                },
            }
        )

    es_funcionario = bool(asignaciones_serializadas) or user.is_superuser
    if es_funcionario:
        rol_contexto = "FUNCIONARIO"
    elif perfil.tipo_persona == Perfil.TipoPersona.ORGANIZACION:
        rol_contexto = "ORGANIZACION"
    else:
        rol_contexto = "CIUDADANO"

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
        "direccion": (
            {
                "id": str(direccion.id),
                "estado": direccion.parroquia.municipio.estado.nombre,
                "municipio": direccion.parroquia.municipio.nombre,
                "parroquia": direccion.parroquia.nombre,
                "detalle": direccion.detalle,
                "punto_referencia": direccion.punto_referencia,
            }
            if direccion
            else None
        ),
        "es_funcionario": es_funcionario,
        "asignaciones": asignaciones_serializadas,
    }


def construir_payload_sesion(user: User, perfil: Perfil) -> dict[str, Any]:
    refresh = RefreshToken.for_user(user)
    usuario_payload = serializar_usuario_sesion(user, perfil)

    refresh["perfil_uuid"] = usuario_payload["uuid"]
    refresh["rol_contexto"] = usuario_payload["rol_contexto"]
    refresh["instituciones"] = [
        a["institucion"]["siglas"] for a in usuario_payload["asignaciones"]
    ]
    refresh["tipos_entidad"] = sorted(
        {a["institucion"]["tipo_entidad"]["codigo"] for a in usuario_payload["asignaciones"]}
    )
    refresh["roles"] = [a["rol"]["codigo"] for a in usuario_payload["asignaciones"]]

    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "usuario": usuario_payload,
    }
