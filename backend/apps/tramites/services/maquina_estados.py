from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.instituciones.models import Institucion
from apps.tramites.models import (
    EstadoSolicitud,
    HistorialEstadosSolicitud,
    SolicitudTramite,
)
from apps.users.models import Perfil

TRANSICIONES_VALIDAS: dict[str, set[str]] = {
    "BORRADOR": {"PENDIENTE_PAGO", "EN_REVISION", "EN_REVISION_DOCS", "PREVALIDADA_QR", "PREVALIDADO_QR", "RECHAZADA", "RECHAZADO"},
    "PENDIENTE_PAGO": {"EN_REVISION", "EN_REVISION_DOCS", "RECHAZADA", "RECHAZADO"},
    "EN_REVISION": {"OBSERVADA", "SUBSANACION_REQUERIDA", "PREVALIDADA_QR", "PREVALIDADO_QR", "APROBADO", "APROBADA", "RECHAZADA", "RECHAZADO"},
    "EN_REVISION_DOCS": {"OBSERVADA", "SUBSANACION_REQUERIDA", "PREVALIDADA_QR", "PREVALIDADO_QR", "APROBADO", "APROBADA", "RECHAZADA", "RECHAZADO"},
    "OBSERVADA": {"EN_REVISION", "EN_REVISION_DOCS", "PREVALIDADA_QR", "PREVALIDADO_QR", "RECHAZADA", "RECHAZADO"},
    "SUBSANACION_REQUERIDA": {"EN_REVISION", "EN_REVISION_DOCS", "PREVALIDADA_QR", "PREVALIDADO_QR", "RECHAZADA", "RECHAZADO"},
    "PREVALIDADA_QR": {"CITA_AGENDADA", "EN_TAQUILLA", "OBSERVADA", "APROBADO", "APROBADA", "RECHAZADA", "RECHAZADO"},
    "PREVALIDADO_QR": {"CITA_AGENDADA", "EN_TAQUILLA", "OBSERVADA", "APROBADO", "APROBADA", "RECHAZADA", "RECHAZADO"},
    "CITA_AGENDADA": {"EN_TAQUILLA", "PREVALIDADA_QR", "APROBADO", "APROBADA", "RECHAZADA", "RECHAZADO"},
    "EN_TAQUILLA": {"APROBADO", "APROBADA", "OBSERVADA", "RECHAZADA", "RECHAZADO"},
    "APROBADO": {"FINALIZADO", "FINALIZADA"},
    "APROBADA": {"FINALIZADO", "FINALIZADA"},
    "RECHAZADA": set(),
    "RECHAZADO": set(),
    "FINALIZADA": set(),
    "FINALIZADO": set(),
}


def obtener_estado_solicitud(codigo: str) -> EstadoSolicitud:
    try:
        return EstadoSolicitud.objects.get(codigo=codigo)
    except EstadoSolicitud.DoesNotExist:
        raise ValidationError({"detail": f"Estado de solicitud '{codigo}' no configurado en el catálogo."})


@transaction.atomic
def transicionar_estado_solicitud(
    solicitud: SolicitudTramite,
    codigo_estado_nuevo: str,
    actor_perfil: Perfil,
    *,
    institucion: Institucion | None = None,
    observacion: str = "",
) -> SolicitudTramite:
    estado_actual = solicitud.estado_actual
    if estado_actual.es_estado_final:
        raise ValidationError(
            {"detail": f"El expediente ya se encuentra en estado final ({estado_actual.nombre})."}
        )

    if estado_actual.codigo == codigo_estado_nuevo:
        return solicitud

    permitidos = TRANSICIONES_VALIDAS.get(estado_actual.codigo, set())
    if codigo_estado_nuevo not in permitidos:
        raise ValidationError(
            {
                "detail": (
                    f"Transición no permitida de '{estado_actual.codigo}' a '{codigo_estado_nuevo}'."
                )
            }
        )

    estado_nuevo = obtener_estado_solicitud(codigo_estado_nuevo)
    solicitud.estado_actual = estado_nuevo
    solicitud.save(update_fields=["estado_actual", "actualizado_en"])

    HistorialEstadosSolicitud.objects.create(
        solicitud=solicitud,
        estado_anterior=estado_actual,
        estado_nuevo=estado_nuevo,
        actor_perfil=actor_perfil,
        institucion=institucion,
        observacion=observacion,
    )
    return solicitud
