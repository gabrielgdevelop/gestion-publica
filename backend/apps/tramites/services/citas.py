from datetime import date

from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.core.services.notification_dispatcher import enviar_notificacion
from apps.instituciones.models import Sede
from apps.tramites.models import (
    BloqueHorario,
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


def _resolver_bloque_horario(valor: str) -> BloqueHorario:
    texto = str(valor or "").strip()
    bloque = (
        BloqueHorario.objects.filter(etiqueta__iexact=texto).first()
        or BloqueHorario.objects.filter(codigo__iexact=texto).first()
    )
    if bloque:
        return bloque
    cod = "".join(ch for ch in texto.upper() if ch.isalnum() or ch == "_")[:20] or "BLOQUE_CUSTOM"
    obj, _ = BloqueHorario.objects.get_or_create(
        codigo=cod, defaults={"etiqueta": texto or "08:00 - 09:00", "orden": 99}
    )
    return obj


@transaction.atomic
def agendar_cita_taquilla(
    solicitud: SolicitudTramite,
    sede_id: str,
    fecha_cita: date,
    bloque_horario: str,
    actor_perfil: Perfil,
    observacion_extra: str = "",
) -> CitaTaquilla:
    if solicitud.estado_actual.codigo not in ("PREVALIDADA_QR", "PREVALIDADO_QR", "CITA_AGENDADA"):
        raise ValidationError(
            {
                "detail": (
                    "Solo se puede asignar cita cuando el expediente está pre-validado (PREVALIDADA_QR) o con cita por reprogramar."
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

    bloque_obj = _resolver_bloque_horario(bloque_horario)
    cita_existente = getattr(solicitud, "cita_taquilla", None)
    if cita_existente:
        cita_existente.sede = sede
        cita_existente.fecha = fecha_cita
        cita_existente.bloque_horario = bloque_obj
        cita_existente.estado_cita = _estado_cita(CitaTaquilla.EstadoCita.REPROGRAMADA)
        cita_existente.save()
        cita = cita_existente
        nota = f"Cita reprogramada en {sede.nombre} para el {fecha_cita} ({bloque_obj.etiqueta})."
    else:
        cita = CitaTaquilla.objects.create(
            solicitud=solicitud,
            sede=sede,
            fecha=fecha_cita,
            bloque_horario=bloque_obj,
            estado_cita=_estado_cita(CitaTaquilla.EstadoCita.PROGRAMADA),
        )
        nota = f"Cita agendada en {sede.nombre} para el {fecha_cita} ({bloque_obj.etiqueta})."

    nota_extra = (observacion_extra or "").strip()
    nota_completa = f"{nota} {nota_extra}".strip() if nota_extra else nota

    solicitud.sede_asignada = sede
    solicitud.save(update_fields=["sede_asignada", "actualizado_en"])

    if solicitud.estado_actual.codigo in ("PREVALIDADA_QR", "PREVALIDADO_QR"):
        transicionar_estado_solicitud(
            solicitud,
            "CITA_AGENDADA",
            actor_perfil,
            institucion=sede.institucion,
            observacion=nota_completa,
        )
    else:
        HistorialEstadosSolicitud.objects.create(
            solicitud=solicitud,
            estado_anterior=solicitud.estado_actual,
            estado_nuevo=solicitud.estado_actual,
            actor_perfil=actor_perfil,
            institucion=sede.institucion,
            observacion=nota_completa,
        )

    if solicitud.solicitante_perfil.user.email:
        try:
            enviar_notificacion(
                plantilla="cita_asignada",
                destinatario=solicitud.solicitante_perfil.user.email,
                titulo=f"Cita presencial asignada · {solicitud.codigo_expediente}",
                cuerpo=(
                    f"{sede.institucion.siglas} te asignó cita presencial en {sede.nombre} "
                    f"el {fecha_cita} en el horario {bloque_obj.etiqueta}."
                    + (f" Instrucciones: {nota_extra}" if nota_extra else "")
                ),
                codigo_destacado=solicitud.codigo_expediente,
                expediente_codigo=solicitud.codigo_expediente,
                institucion_origen_id=sede.institucion_id,
            )
        except Exception:
            pass

    return cita
