from django.contrib.auth.models import User
from django.db import transaction
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.instituciones.models import Institucion
from apps.tramites.models import CitaTaquilla, DocumentoSolicitud, SolicitudTramite
from apps.tramites.selectors.expediente_selectors import (
    es_admin_global,
    obtener_asignaciones_funcionario,
)
from apps.tramites.services.expedientes import (
    evaluar_promocion_prevalidada,
    obtener_estado_documento,
)
from apps.tramites.services.maquina_estados import transicionar_estado_solicitud
from apps.users.models import Perfil


def _verificar_alcance_institucional(user: User, institucion_objetivo: Institucion) -> Perfil:
    perfil = getattr(user, "perfil", None)
    if not perfil:
        raise PermissionDenied("Tu cuenta no posee un perfil ciudadano/funcionario asociado.")

    asignaciones = list(obtener_asignaciones_funcionario(user))
    if es_admin_global(user, asignaciones):
        return perfil

    if not any(a.institucion_id == institucion_objetivo.id for a in asignaciones):
        raise PermissionDenied(
            f"No tienes asignación activa para operar expedientes de {institucion_objetivo.siglas}."
        )
    return perfil


@transaction.atomic
def revisar_documento_backoffice(
    user: User,
    documento: DocumentoSolicitud,
    estado_codigo: str,
    observacion: str = "",
) -> DocumentoSolicitud:
    solicitud = documento.solicitud
    actor_perfil = _verificar_alcance_institucional(user, solicitud.tipo_tramite.institucion)

    if estado_codigo in ("RECHAZADO", "VENCIDO") and not observacion.strip():
        raise ValidationError(
            {"detail": "Debes indicar una observación explicando el motivo del rechazo o vencimiento."}
        )

    nuevo_estado_doc = obtener_estado_documento(estado_codigo)
    documento.estado = nuevo_estado_doc
    documento.observacion_revision = observacion.strip()
    documento.revisado_por_perfil = actor_perfil
    documento.save(
        update_fields=["estado", "observacion_revision", "revisado_por_perfil", "actualizado_en"]
    )

    if estado_codigo in ("RECHAZADO", "VENCIDO"):
        if solicitud.estado_actual.codigo in ("EN_REVISION_DOCS", "PREVALIDADA_QR", "EN_TAQUILLA"):
            transicionar_estado_solicitud(
                solicitud,
                "OBSERVADA",
                actor_perfil,
                institucion=solicitud.tipo_tramite.institucion,
                observacion=f"Documento '{documento.requisito.nombre}' marcado como {estado_codigo}: {observacion.strip()}",
            )
    elif estado_codigo == "APROBADO":
        evaluar_promocion_prevalidada(solicitud, actor_perfil)

    return documento


@transaction.atomic
def cambiar_estado_expediente_backoffice(
    user: User,
    solicitud: SolicitudTramite,
    estado_codigo: str,
    observacion: str = "",
) -> SolicitudTramite:
    actor_perfil = _verificar_alcance_institucional(user, solicitud.tipo_tramite.institucion)

    solicitud = transicionar_estado_solicitud(
        solicitud,
        estado_codigo,
        actor_perfil,
        institucion=solicitud.tipo_tramite.institucion,
        observacion=observacion.strip() or f"Cambio de estado ejecutado por funcionario a {estado_codigo}.",
    )

    if estado_codigo == "EN_TAQUILLA":
        cita = getattr(solicitud, "cita_taquilla", None)
        if cita and cita.estado_cita != CitaTaquilla.EstadoCita.ATENDIDA:
            cita.estado_cita = CitaTaquilla.EstadoCita.ATENDIDA
            cita.atendido_por_perfil = actor_perfil
            cita.save(update_fields=["estado_cita", "atendido_por_perfil", "actualizado_en"])

    return solicitud
