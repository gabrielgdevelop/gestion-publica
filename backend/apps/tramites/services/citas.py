from datetime import date, timedelta

from django.db import transaction
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.core.services.notification_dispatcher import notificar_rol_institucional
from apps.instituciones.models import Sede
from apps.tramites.models import (
    AlertaAnticorrupcion,
    BloqueHorario,
    CitaTaquilla,
    EstadoCita,
    HistorialEstadosSolicitud,
    SeveridadAlerta,
    SolicitudTramite,
    TipoAlerta,
)
from apps.tramites.services.maquina_estados import transicionar_estado_solicitud
from apps.tramites.services.notificaciones_tramite import notificar_listo_para_acudir_sede
from apps.users.models import AsignacionFuncionario, Perfil

ESTADO_CITA_PENDIENTE_SUPERIOR = "PENDIENTE_SUPERIOR"
ROLES_SUPERIORES = {"JEFE_SEDE_DIRECTOR", "PRESIDENTE_INSTITUCION", "ADMIN_GLOBAL"}


def _estado_cita(codigo: str, nombre: str | None = None) -> EstadoCita:
    obj, _ = EstadoCita.objects.get_or_create(
        codigo=codigo,
        defaults={"nombre": nombre or codigo},
    )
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


def es_superior_institucional(perfil: Perfil, institucion_id: int) -> bool:
    if getattr(perfil.user, "is_superuser", False):
        return True
    return AsignacionFuncionario.objects.filter(
        perfil=perfil,
        activo=True,
        rol__codigo__in=ROLES_SUPERIORES,
        institucion_id=institucion_id,
    ).exists() or AsignacionFuncionario.objects.filter(
        perfil=perfil,
        activo=True,
        rol__codigo="ADMIN_GLOBAL",
    ).exists()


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
    nota_extra = (observacion_extra or "").strip()

    # Validación de gobernanza: toda cita > 1 año (365 días) propuesta por un funcionario
    # debe ser examinada y autorizada por su superior (Jefe de Sede / Presidente) antes de ejecutarse.
    supera_un_anio = fecha_cita > (date.today() + timedelta(days=365))
    if supera_un_anio and not es_superior_institucional(actor_perfil, sede.institucion_id):
        if not nota_extra:
            raise ValidationError(
                {
                    "detail": (
                        "Las citas con más de 1 año de espera deben incluir el motivo para "
                        "ser examinadas y autorizadas por tu superior."
                    )
                }
            )
        estado_pend = _estado_cita(
            ESTADO_CITA_PENDIENTE_SUPERIOR,
            "Pendiente de autorización de superior (> 1 año)",
        )
        if cita_existente:
            cita_existente.sede = sede
            cita_existente.fecha = fecha_cita
            cita_existente.bloque_horario = bloque_obj
            cita_existente.estado_cita = estado_pend
            cita_existente.save()
            cita = cita_existente
        else:
            cita = CitaTaquilla.objects.create(
                solicitud=solicitud,
                sede=sede,
                fecha=fecha_cita,
                bloque_horario=bloque_obj,
                estado_cita=estado_pend,
            )

        solicitud.sede_asignada = sede
        solicitud.save(update_fields=["sede_asignada", "actualizado_en"])

        nota_hist = (
            f"Cita propuesta > 1 año ({fecha_cita}, {bloque_obj.etiqueta} en {sede.nombre}) "
            f"en espera de autorización de superior. Motivo: {nota_extra}"
        )
        HistorialEstadosSolicitud.objects.create(
            solicitud=solicitud,
            estado_anterior=solicitud.estado_actual,
            estado_nuevo=solicitud.estado_actual,
            actor_perfil=actor_perfil,
            institucion=sede.institucion,
            observacion=nota_hist,
        )

        tipo_alerta, _ = TipoAlerta.objects.get_or_create(
            codigo="CITA_PLAZO_EXCESIVO",
            defaults={"nombre": "Cita propuesta mayor a 1 año pendiente de superior"},
        )
        sev_media, _ = SeveridadAlerta.objects.get_or_create(
            codigo=AlertaAnticorrupcion.Severidad.MEDIA,
            defaults={"nombre": "Media", "orden": 1},
        )
        AlertaAnticorrupcion.objects.create(
            tipo=tipo_alerta,
            severidad=sev_media,
            institucion=sede.institucion,
            solicitud=solicitud,
            actor_perfil=actor_perfil,
            resumen=(
                f"Funcionario {actor_perfil.nombre_mostrar} propuso cita para el {fecha_cita} "
                f"(> 1 año) en expediente {solicitud.codigo_expediente}."
            ),
            detalle={
                "fecha_propuesta": fecha_cita.isoformat(),
                "bloque_horario": bloque_obj.etiqueta,
                "sede": sede.nombre,
                "motivo": nota_extra,
            },
        )
        for rol_sup in ("JEFE_SEDE_DIRECTOR", "PRESIDENTE_INSTITUCION"):
            notificar_rol_institucional(
                institucion_id=sede.institucion_id,
                rol_codigo=rol_sup,
                plantilla="alerta_cita_mayor_un_anio",
                titulo=f"Autorización requerida: cita > 1 año · {solicitud.codigo_expediente}",
                cuerpo=(
                    f"El funcionario {actor_perfil.nombre_mostrar} propuso agendar el expediente "
                    f"{solicitud.codigo_expediente} para el {fecha_cita} ({bloque_obj.etiqueta} en {sede.nombre}), "
                    f"superando 1 año de espera.\nMotivo indicado: {nota_extra}\n\n"
                    "Ingresa al Backoffice para aprobar el motivo o corregir la fecha asignada al ciudadano."
                ),
                expediente_codigo=solicitud.codigo_expediente,
            )
        return cita

    if cita_existente:
        cita_existente.sede = sede
        cita_existente.fecha = fecha_cita
        cita_existente.bloque_horario = bloque_obj
        cita_existente.estado_cita = _estado_cita(CitaTaquilla.EstadoCita.REPROGRAMADA, "Reprogramada")
        cita_existente.save()
        cita = cita_existente
        nota = f"Cita reprogramada en {sede.nombre} para el {fecha_cita} ({bloque_obj.etiqueta})."
    else:
        cita = CitaTaquilla.objects.create(
            solicitud=solicitud,
            sede=sede,
            fecha=fecha_cita,
            bloque_horario=bloque_obj,
            estado_cita=_estado_cita(CitaTaquilla.EstadoCita.PROGRAMADA, "Programada"),
        )
        nota = f"Cita agendada en {sede.nombre} para el {fecha_cita} ({bloque_obj.etiqueta})."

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

    notificar_listo_para_acudir_sede(
        solicitud,
        sede=sede,
        fecha=fecha_cita,
        bloque_horario=bloque_obj.etiqueta,
        instrucciones=nota_extra,
        es_reprogramacion=bool(cita_existente),
    )

    return cita


@transaction.atomic
def resolver_autorizacion_superior_cita(
    *,
    solicitud: SolicitudTramite,
    superior_perfil: Perfil,
    aprobar: bool,
    nueva_fecha: date | None = None,
    nuevo_bloque_horario: str = "",
    observacion: str = "",
) -> CitaTaquilla:
    """El superior (Jefe de Sede / Presidente) examina una cita > 1 año:
    - Si es afirmativo (`aprobar=True`), ejecuta la cita propuesta y notifica al ciudadano.
    - Si es negativo (`aprobar=False`), exige `nueva_fecha` (corregida) y asigna esa nueva fecha al ciudadano.
    """
    inst = solicitud.tipo_tramite.institucion
    if not es_superior_institucional(superior_perfil, inst.id):
        raise PermissionDenied(
            "Solo un superior (Jefe de Sede, Director o Presidente de la institución) puede autorizar o corregir citas mayores a 1 año."
        )

    cita = getattr(solicitud, "cita_taquilla", None)
    if not cita or cita.estado_cita.codigo != ESTADO_CITA_PENDIENTE_SUPERIOR:
        raise ValidationError(
            {"detail": "Este expediente no tiene una cita pendiente de autorización por superior."}
        )

    obs = (observacion or "").strip()

    if aprobar:
        cita.estado_cita = _estado_cita(CitaTaquilla.EstadoCita.PROGRAMADA, "Programada")
        cita.save(update_fields=["estado_cita", "actualizado_en"])
        nota = (
            f"Superior ({superior_perfil.nombre_mostrar}) autorizó cita > 1 año para el "
            f"{cita.fecha} ({cita.bloque_horario.etiqueta} en {cita.sede.nombre})."
        )
        if obs:
            nota = f"{nota} {obs}"
    else:
        if not nueva_fecha:
            raise ValidationError(
                {"detail": "Al rechazar el plazo mayor a 1 año debes indicar la nueva fecha asignada al ciudadano."}
            )
        if nueva_fecha < date.today():
            raise ValidationError({"detail": "La nueva fecha corregida no puede ser anterior a hoy."})
        if nueva_fecha > (date.today() + timedelta(days=365)):
            raise ValidationError(
                {"detail": "La fecha corregida por el superior debe estar dentro del plazo de 1 año."}
            )
        fecha_anterior = cita.fecha
        cita.fecha = nueva_fecha
        if nuevo_bloque_horario.strip():
            cita.bloque_horario = _resolver_bloque_horario(nuevo_bloque_horario)
        cita.estado_cita = _estado_cita(CitaTaquilla.EstadoCita.REPROGRAMADA, "Reprogramada")
        cita.save(update_fields=["fecha", "bloque_horario", "estado_cita", "actualizado_en"])
        nota = (
            f"Superior ({superior_perfil.nombre_mostrar}) rechazó la fecha > 1 año ({fecha_anterior}) "
            f"y corrigió la cita al {cita.fecha} ({cita.bloque_horario.etiqueta} en {cita.sede.nombre})."
        )
        if obs:
            nota = f"{nota} {obs}"

    if solicitud.estado_actual.codigo in ("PREVALIDADA_QR", "PREVALIDADO_QR"):
        transicionar_estado_solicitud(
            solicitud,
            "CITA_AGENDADA",
            superior_perfil,
            institucion=inst,
            observacion=nota,
        )
    else:
        HistorialEstadosSolicitud.objects.create(
            solicitud=solicitud,
            estado_anterior=solicitud.estado_actual,
            estado_nuevo=solicitud.estado_actual,
            actor_perfil=superior_perfil,
            institucion=inst,
            observacion=nota,
        )

    notificar_listo_para_acudir_sede(
        solicitud,
        sede=cita.sede,
        fecha=cita.fecha,
        bloque_horario=cita.bloque_horario.etiqueta,
        instrucciones=obs,
        es_reprogramacion=not aprobar,
    )
    return cita
