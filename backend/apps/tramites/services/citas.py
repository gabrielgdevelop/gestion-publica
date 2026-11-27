from datetime import date

from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.instituciones.models import Sede
from apps.tramites.models import (
    CitaTaquilla,
    EstadoCita,
    HistorialEstadosSolicitud,
    SolicitudTramite,
)
from apps.tramites.services.maquina_estados import transicionar_estado_solicitud
from apps.users.models import Perfil


def _estado_cita(codigo: str) -> EstadoCita:
    obj, _ = EstadoCita.objects.get_or_create(codigo=codigo, defaults={"nombre": codigo})
    return obj


@transaction.atomic
def agendar_cita_taquilla(
    solicitud: SolicitudTramite,
    sede_id: str,
    fecha_cita: date,
    bloque_horario: str,
    actor_perfil: Perfil,
) -> CitaTaquilla:
    if solicitud.estado_actual.codigo not in ("PREVALIDADA_QR", "CITA_AGENDADA"):
        raise ValidationError(
            {
                "detail": (
                    "Solo puedes agendar cita cuando tu expediente esté pre-validado (PREVALIDADA_QR)."
                )
            }
        )

    try:
        sede = Sede.objects.get(
            id=sede_id,
            institucion=solicitud.tipo_tramite.institucion,
            activa=True,
        )
    except Sede.DoesNotExist:
        raise ValidationError(
            {"detail": "La sede seleccionada no pertenece a la institución del trámite o está inactiva."}
        )

    citas_dia = (
        CitaTaquilla.objects.filter(
            sede=sede,
            fecha=fecha_cita,
            estado_cita__codigo=CitaTaquilla.EstadoCita.PROGRAMADA,
        )
        .exclude(solicitud=solicitud)
        .count()
    )

    if citas_dia >= sede.capacidad_diaria_citas:
        raise ValidationError({"detail": "La sede alcanzó su capacidad diaria de citas para esa fecha."})

    cita_existente = getattr(solicitud, "cita_taquilla", None)
    if cita_existente:
        cita_existente.sede = sede
        cita_existente.fecha = fecha_cita
        cita_existente.bloque_horario = bloque_horario
        cita_existente.estado_cita = _estado_cita(CitaTaquilla.EstadoCita.REPROGRAMADA)
        cita_existente.save()
        cita = cita_existente
        nota = f"Cita reprogramada en {sede.nombre} para el {fecha_cita} ({bloque_horario})."
    else:
        cita = CitaTaquilla.objects.create(
            solicitud=solicitud,
            sede=sede,
            fecha=fecha_cita,
            bloque_horario=bloque_horario,
            estado_cita=_estado_cita(CitaTaquilla.EstadoCita.PROGRAMADA),
        )
        nota = f"Cita agendada en {sede.nombre} para el {fecha_cita} ({bloque_horario})."

    solicitud.sede_asignada = sede
    solicitud.save(update_fields=["sede_asignada", "actualizado_en"])

    if solicitud.estado_actual.codigo == "PREVALIDADA_QR":
        transicionar_estado_solicitud(
            solicitud,
            "CITA_AGENDADA",
            actor_perfil,
            institucion=sede.institucion,
            observacion=nota,
        )
    else:
        HistorialEstadosSolicitud.objects.create(
            solicitud=solicitud,
            estado_anterior=solicitud.estado_actual,
            estado_nuevo=solicitud.estado_actual,
            actor_perfil=actor_perfil,
            institucion=sede.institucion,
            observacion=nota,
        )

    return cita
