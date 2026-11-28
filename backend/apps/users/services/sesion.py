from typing import Any
from django.contrib.auth.models import User
from rest_framework_simplejwt.tokens import RefreshToken
from apps.users.models import Perfil
from apps.users.selectors.usuario_selectors import listar_asignaciones_activas_perfil


def serializar_usuario_sesion(
    user: User,
    perfil: Perfil,
    active_scope: str | None = None,
) -> dict[str, Any]:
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
                    "permisos": sorted(asig.rol.codigos_permisos),
                    "puede_aprobar_docs": asig.rol.puede_aprobar_docs,
                    "puede_emitir_resolucion": asig.rol.puede_emitir_resolucion,
                    "puede_versionar_tramites": asig.rol.puede_versionar_tramites,
                    "puede_autogestion_ejecutiva": asig.rol.puede_autogestion_ejecutiva,
                    "solo_lectura_auditoria": asig.rol.solo_lectura_auditoria,
                    "es_ministro_master": asig.rol.es_ministro_master,
                },
            }
        )

    es_funcionario = bool(asignaciones_serializadas) or user.is_superuser
    if active_scope:
        scope_final = active_scope
    elif asignaciones_serializadas:
        primera = asignaciones_serializadas[0]
        scope_final = f"FUNCIONARIO:{primera['institucion']['siglas']}:{primera['rol']['codigo']}"
    elif perfil.tipo_persona == Perfil.TipoPersona.ORGANIZACION:
        scope_final = "REPRESENTANTE_ORG"
    else:
        scope_final = "CIUDADANO"

    rol_contexto = "CIUDADANO" if scope_final == "CIUDADANO" else (
        "ORGANIZACION" if scope_final == "REPRESENTANTE_ORG" else "FUNCIONARIO"
    )

    return {
        "id": perfil.id,
        "uuid": str(perfil.id),
        "email": user.email,
        "tipo_persona": perfil.tipo_persona,
        "rol_contexto": rol_contexto,
        "active_scope": scope_final,
        "nombre_mostrar": perfil.nombre_mostrar,
        "denominacion_principal": perfil.denominacion_principal,
        "denominacion_secundaria": perfil.denominacion_secundaria,
        "nombres": perfil.nombres,
        "apellidos": perfil.apellidos,
        "nombre_organizacion": perfil.nombre_organizacion,
        "firma_personal": perfil.firma_personal,
        "telefono": perfil.telefono,
        "rif": perfil.rif,
        "fecha_nacimiento": perfil.fecha_nacimiento.isoformat() if perfil.fecha_nacimiento else None,
        "sexo": perfil.sexo_codigo,
        "edad": perfil.edad,
        "rango_edad_legal": perfil.rango_edad_legal,
        "es_adulto_mayor": perfil.es_adulto_mayor,
        "identidad_verificada_ocr": perfil.identidad_verificada_ocr,
        "tipo_documento": {
            "id": str(perfil.tipo_documento.id),
            "codigo": perfil.tipo_documento.codigo,
            "nombre": perfil.tipo_documento.nombre,
            "tipo_persona": perfil.tipo_documento.tipo_persona.codigo,
        },
        "numero_documento": perfil.numero_documento,
        "documento_formateado": perfil.documento_formateado,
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


def construir_payload_sesion(
    user: User,
    perfil: Perfil,
    active_scope: str | None = None,
) -> dict[str, Any]:
    refresh = RefreshToken.for_user(user)
    usuario_payload = serializar_usuario_sesion(user, perfil, active_scope=active_scope)

    refresh["perfil_uuid"] = usuario_payload["uuid"]
    refresh["rol_contexto"] = usuario_payload["rol_contexto"]
    refresh["active_scope"] = usuario_payload["active_scope"]
    refresh["instituciones"] = [
        a["institucion"]["siglas"] for a in usuario_payload["asignaciones"]
    ]
    refresh["tipos_entidad"] = sorted(
        {a["institucion"]["tipo_entidad"]["codigo"] for a in usuario_payload["asignaciones"]}
    )
    refresh["roles"] = [a["rol"]["codigo"] for a in usuario_payload["asignaciones"]]

    if usuario_payload["active_scope"].startswith("FUNCIONARIO:"):
        partes = usuario_payload["active_scope"].split(":")
        siglas_activa = partes[1] if len(partes) > 1 else ""
        rol_activo = partes[2] if len(partes) > 2 else ""
        for a in usuario_payload["asignaciones"]:
            if a["institucion"]["siglas"] == siglas_activa:
                refresh["institucion_activa_id"] = int(a["institucion"]["id"])
                refresh["institucion_activa_siglas"] = siglas_activa
                refresh["rol_activo"] = rol_activo or a["rol"]["codigo"]
                break

    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "usuario": usuario_payload,
    }
