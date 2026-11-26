from typing import Any
from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.instituciones.selectors.institucion_selectors import obtener_institucion_por_siglas
from apps.interoperabilidad.adapters.registry import obtener_adaptador
from apps.tramites.models import SolicitudTramite, VerificacionRegistro
from apps.tramites.services.expedientes import (
    evaluar_promocion_prevalidada,
    obtener_estado_documento,
)
from apps.tramites.services.verificaciones import registrar_verificacion
from apps.users.models import Perfil


def consultar_ente_individual(siglas: str, perfil: Perfil) -> dict[str, Any]:
    institucion = obtener_institucion_por_siglas(siglas)
    if not institucion:
        raise ValidationError({"detail": f"La institución '{siglas}' no está registrada."})

    if not institucion.soporta_interoperabilidad:
        raise ValidationError(
            {"detail": f"La institución {institucion.siglas} no tiene consulta automática habilitada."}
        )

    adaptador = obtener_adaptador(institucion.siglas)
    if not adaptador:
        raise ValidationError(
            {"detail": f"No existe adaptador configurado para {institucion.siglas}."}
        )

    resultado = adaptador.consultar(perfil)
    return {
        "institucion": {
            "id": str(institucion.id),
            "siglas": institucion.siglas,
            "nombre": institucion.nombre,
            "tipo_entidad": institucion.tipo_entidad.codigo,
        },
        "resultado": resultado.to_dict(),
    }


@transaction.atomic
def ejecutar_cruce_once_only_solicitud(
    solicitud: SolicitudTramite,
    actor_perfil: Perfil,
) -> dict[str, Any]:
    estado_exonerado = obtener_estado_documento("EXONERADO_INTEROPERABILIDAD")

    documentos = list(
        solicitud.documentos.select_related(
            "requisito__institucion_emisora__tipo_entidad",
            "estado",
        ).all()
    )

    resultados: list[dict[str, Any]] = []
    exonerados_count = 0
    pendientes_carga_count = 0

    for doc in documentos:
        emisora = doc.requisito.institucion_emisora

        if doc.estado.codigo == "EXONERADO_INTEROPERABILIDAD":
            exonerados_count += 1
            resultados.append(
                {
                    "documento_id": str(doc.id),
                    "requisito": doc.requisito.nombre,
                    "ente_emisor": emisora.siglas if emisora else None,
                    "estado": doc.estado.codigo,
                    "exonerado": True,
                    "mensaje": doc.observacion_revision or "Ya validado con el ente emisor.",
                }
            )
            continue

        if not emisora or not emisora.soporta_interoperabilidad:
            if doc.estado.codigo == "PENDIENTE":
                pendientes_carga_count += 1
            resultados.append(
                {
                    "documento_id": str(doc.id),
                    "requisito": doc.requisito.nombre,
                    "ente_emisor": emisora.siglas if emisora else None,
                    "estado": doc.estado.codigo,
                    "exonerado": False,
                    "mensaje": "Requiere carga digital segura por el solicitante.",
                }
            )
            continue

        adaptador = obtener_adaptador(emisora.siglas)
        if not adaptador:
            pendientes_carga_count += 1
            resultados.append(
                {
                    "documento_id": str(doc.id),
                    "requisito": doc.requisito.nombre,
                    "ente_emisor": emisora.siglas,
                    "estado": doc.estado.codigo,
                    "exonerado": False,
                    "mensaje": f"Servicio de {emisora.siglas} temporalmente no disponible.",
                }
            )
            continue

        res = adaptador.consultar(solicitud.solicitante_perfil)
        if res.verificado and res.vigente:
            doc.estado = estado_exonerado
            doc.fecha_emision_doc = res.fecha_emision
            doc.fecha_vencimiento_doc = res.fecha_vencimiento
            doc.observacion_revision = f"[{res.codigo_verificacion}] {res.mensaje}"
            doc.save(
                update_fields=[
                    "estado",
                    "fecha_emision_doc",
                    "fecha_vencimiento_doc",
                    "observacion_revision",
                    "actualizado_en",
                ]
            )
            registrar_verificacion(
                solicitud=solicitud,
                documento=doc,
                tipo_verificacion=VerificacionRegistro.TipoVerificacion.CRUCE_ENTE_EMISOR,
                resultado=VerificacionRegistro.ResultadoVerificacion.VALIDA,
                institucion_verificadora=emisora,
                verificado_por_perfil=actor_perfil,
                codigo_verificacion=res.codigo_verificacion,
                observacion=res.mensaje,
                evidencia=res.datos,
                vigente_hasta=res.fecha_vencimiento,
            )
            exonerados_count += 1
            resultados.append(
                {
                    "documento_id": str(doc.id),
                    "requisito": doc.requisito.nombre,
                    "ente_emisor": emisora.siglas,
                    "estado": estado_exonerado.codigo,
                    "exonerado": True,
                    "codigo_verificacion": res.codigo_verificacion,
                    "mensaje": res.mensaje,
                    "datos": res.datos,
                }
            )
        else:
            pendientes_carga_count += 1
            resultados.append(
                {
                    "documento_id": str(doc.id),
                    "requisito": doc.requisito.nombre,
                    "ente_emisor": emisora.siglas,
                    "estado": doc.estado.codigo,
                    "exonerado": False,
                    "codigo_verificacion": res.codigo_verificacion,
                    "mensaje": res.mensaje,
                }
            )

    evaluar_promocion_prevalidada(solicitud, actor_perfil)
    solicitud.refresh_from_db()

    return {
        "solicitud_id": str(solicitud.id),
        "codigo_expediente": solicitud.codigo_expediente,
        "estado_actual": solicitud.estado_actual.codigo,
        "total_requisitos": len(documentos),
        "exonerados_interoperabilidad": exonerados_count,
        "pendientes_por_adjuntar": pendientes_carga_count,
        "detalle": resultados,
    }
