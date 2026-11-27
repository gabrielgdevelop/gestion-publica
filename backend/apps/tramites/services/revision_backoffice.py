from django.contrib.auth.models import User
from django.db import transaction
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.core.services.notification_dispatcher import enviar_notificacion
from apps.instituciones.models import Institucion
from apps.tramites.models import (
    CitaTaquilla,
    DocumentoSolicitud,
    SolicitudTramite,
    VerificacionRegistro,
)
from apps.tramites.selectors.expediente_selectors import (
    es_admin_global,
    obtener_asignaciones_funcionario,
)
from apps.tramites.services.expedientes import (
    evaluar_promocion_prevalidada,
    obtener_estado_documento,
)
from apps.tramites.services.maquina_estados import transicionar_estado_solicitud
from apps.tramites.services.verificaciones import registrar_verificacion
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

    mapa_resultado = {
        "APROBADO": VerificacionRegistro.ResultadoVerificacion.VALIDA,
        "EN_REVISION": VerificacionRegistro.ResultadoVerificacion.OBSERVADA,
        "RECHAZADO": VerificacionRegistro.ResultadoVerificacion.RECHAZADA,
        "VENCIDO": VerificacionRegistro.ResultadoVerificacion.EXPIRADA,
    }
    registrar_verificacion(
        solicitud=solicitud,
        documento=documento,
        tipo_verificacion=VerificacionRegistro.TipoVerificacion.AUDITORIA_DOCUMENTAL,
        resultado=mapa_resultado.get(estado_codigo, VerificacionRegistro.ResultadoVerificacion.OBSERVADA),
        institucion_verificadora=solicitud.tipo_tramite.institucion,
        verificado_por_perfil=actor_perfil,
        observacion=observacion.strip() or f"Revisión documental: {estado_codigo}",
        evidencia={
            "requisito": documento.requisito.nombre,
            "algoritmo_hash": documento.algoritmo_hash,
            "digest": documento.sha256_hash,
        },
    )

    if estado_codigo in ("RECHAZADO", "VENCIDO"):
        if solicitud.estado_actual.codigo in (
            "EN_REVISION",
            "EN_REVISION_DOCS",
            "PREVALIDADA_QR",
            "PREVALIDADO_QR",
            "EN_TAQUILLA",
        ):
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
        from apps.tramites.models import EstadoCita

        cita = getattr(solicitud, "cita_taquilla", None)
        if cita and cita.estado_cita.codigo != CitaTaquilla.EstadoCita.ATENDIDA:
            est_atendida, _ = EstadoCita.objects.get_or_create(
                codigo=CitaTaquilla.EstadoCita.ATENDIDA,
                defaults={"nombre": "Atendida"},
            )
            cita.estado_cita = est_atendida
            cita.atendido_por_perfil = actor_perfil
            cita.save(update_fields=["estado_cita", "atendido_por_perfil", "actualizado_en"])

        registrar_verificacion(
            solicitud=solicitud,
            tipo_verificacion=VerificacionRegistro.TipoVerificacion.VERIFICACION_QR_TAQUILLA,
            resultado=VerificacionRegistro.ResultadoVerificacion.VALIDA,
            institucion_verificadora=solicitud.tipo_tramite.institucion,
            verificado_por_perfil=actor_perfil,
            observacion=observacion.strip() or "Expediente recibido y validado mediante QR en taquilla.",
            evidencia={"qr_token_hash": solicitud.qr_token_hash[:24]},
        )

    cod_final = solicitud.estado_actual.codigo
    if cod_final in ("APROBADO", "APROBADA", "FINALIZADA", "FINALIZADO", "RECHAZADA", "RECHAZADO", "OBSERVADA"):
        try:
            enviar_notificacion(
                destinatario_email=solicitud.solicitante_perfil.user.email,
                asunto=f"[TrámitesVE] Actualización de tu expediente {solicitud.codigo_expediente}: {solicitud.estado_actual.nombre}",
                cuerpo=(
                    f"Hola {solicitud.solicitante_perfil.nombre_mostrar},\n\n"
                    f"Tu expediente {solicitud.codigo_expediente} ({solicitud.tipo_tramite.titulo} - "
                    f"{solicitud.tipo_tramite.institucion.siglas}) ha cambiado al estado: "
                    f"{solicitud.estado_actual.nombre}.\n\n"
                    f"Instrucciones / Nota de la institución:\n"
                    f"{observacion.strip() or 'Ingresa a Mi Panel en TrámitesVE para consultar y descargar tu comprobante oficial.'}\n\n"
                    f"Puedes revisar tu expediente y descargar tu comprobante PDF con QR desde Mi Panel en TrámitesVE."
                ),
                perfil_destinatario=solicitud.solicitante_perfil,
                institucion=solicitud.tipo_tramite.institucion,
            )
        except Exception:
            pass

    return solicitud
