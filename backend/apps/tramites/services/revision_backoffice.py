from datetime import timedelta

from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.core.services.notification_dispatcher import enviar_notificacion
from apps.core.services.outbox_service import _despachar_evento_unico, encolar_evento_outbox
from apps.instituciones.models import Institucion
from apps.tramites.models import (
    ActivoJuridicoBoveda,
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


def sincronizar_documento_aprobado_con_ente(documento: DocumentoSolicitud, actor_perfil: Perfil) -> None:
    """Al evaluarse al 100% (APROBADO) un documento:
    1. Lo sella inmutable en Bóveda Digital Ciudadana (Once-Only).
    2. Lo registra vía Transactional Outbox idempotente en `db_entes_federados` (gov-interop-ms).
    """
    solicitud = documento.solicitud
    perfil_ciu = solicitud.solicitante_perfil
    ente_objetivo = documento.requisito.institucion_emisora or solicitud.tipo_tramite.institucion
    ver = documento.version_vigente

    if ver and ver.sha256_hash:
        fecha_emision_eff = documento.fecha_emision_doc or timezone.localdate()
        fecha_venc_eff = documento.fecha_vencimiento_doc
        if fecha_venc_eff is None and documento.requisito.tipo_recaudo.vigencia_dias:
            fecha_venc_eff = fecha_emision_eff + timedelta(
                days=documento.requisito.tipo_recaudo.vigencia_dias
            )
        ActivoJuridicoBoveda.objects.update_or_create(
            perfil=perfil_ciu,
            tipo_recaudo=documento.requisito.tipo_recaudo,
            defaults={
                "institucion_emisora": ente_objetivo,
                "algoritmo_hash": ver.algoritmo_hash,
                "archivo": ver.archivo,
                "nombre_original": ver.nombre_original,
                "tamano_bytes": ver.tamano_bytes,
                "sha256_hash": ver.sha256_hash,
                "sello_hmac": ver.sello_hmac,
                "vigente": True,
                "fecha_emision": fecha_emision_eff,
                "fecha_vencimiento": fecha_venc_eff,
                "notificado_por_vencer": False,
            },
        )

    payload_ente = {
        "tipo_registro": "DOCUMENTO_APROBADO",
        "codigo_expediente": solicitud.codigo_expediente,
        "tramite_slug": solicitud.tipo_tramite.slug,
        "documento": perfil_ciu.documento_formateado,
        "nombres": perfil_ciu.nombres or perfil_ciu.denominacion_principal,
        "apellidos": perfil_ciu.apellidos or perfil_ciu.denominacion_secundaria,
        "fecha_nacimiento": perfil_ciu.fecha_nacimiento.isoformat() if perfil_ciu.fecha_nacimiento else "1990-01-01",
        "sexo": perfil_ciu.sexo_codigo or "M",
        "rif": perfil_ciu.rif or "",
        "tipo_recaudo": documento.requisito.tipo_recaudo.codigo,
        "requisito_nombre": documento.requisito.nombre,
        "sha256_hash": documento.sha256_hash,
        "sello_hmac": documento.sello_hmac,
        "evaluado_por": actor_perfil.nombre_mostrar,
        "evaluado_100_porciento": True,
    }

    evento = encolar_evento_outbox(
        idempotency_key=f"doc-aprobado:{documento.id}:v{documento.version_actual}",
        ente_destino=ente_objetivo.siglas,
        tipo_evento="DOCUMENTO_EVALUADO_100",
        entidad_origen="DocumentoSolicitud",
        entidad_id=str(documento.id),
        institucion_id=ente_objetivo.id,
        payload=payload_ente,
    )
    _despachar_evento_unico(evento)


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
        if not documento.inmutable:
            documento.inmutable = True
            documento.save(update_fields=["inmutable", "actualizado_en"])
        sincronizar_documento_aprobado_con_ente(documento, actor_perfil)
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
    email_ciu = getattr(solicitud.solicitante_perfil.user, "email", "")
    if email_ciu and cod_final in (
        "APROBADO",
        "APROBADA",
        "FINALIZADA",
        "FINALIZADO",
        "RECHAZADA",
        "RECHAZADO",
        "OBSERVADA",
    ):
        from apps.tramites.services.notificaciones_tramite import (
            formatear_dia_y_fecha_es,
            formatear_lugar_sede,
        )

        cita = getattr(solicitud, "cita_taquilla", None)
        sede_ref = cita.sede if cita else solicitud.sede_asignada
        es_aprobado = cod_final in ("APROBADO", "APROBADA")
        plantilla = "expediente_aprobado" if es_aprobado else "listo_para_retiro"
        titulo_correo = (
            f"Tu trámite está aprobado y listo ({solicitud.tipo_tramite.institucion.siglas})"
            if es_aprobado
            else f"Actualización de tu trámite: {solicitud.estado_actual.nombre}"
        )
        lineas = [
            f"Hola {solicitud.solicitante_perfil.nombre_mostrar},",
            "",
            f"Tu expediente «{solicitud.tipo_tramite.titulo}» ({solicitud.tipo_tramite.institucion.siglas}) cambió al estado: {solicitud.estado_actual.nombre}.",
        ]
        if cita and es_aprobado:
            dia_sem, fecha_leg = formatear_dia_y_fecha_es(cita.fecha)
            lineas.extend(
                [
                    "",
                    "Datos de atención / retiro en sede:",
                    f"• Día: {dia_sem}",
                    f"• Fecha: {fecha_leg}",
                    f"• Hora: {cita.bloque_horario.etiqueta}",
                    f"• Lugar: {formatear_lugar_sede(cita.sede)}",
                ]
            )
        elif sede_ref and es_aprobado:
            lineas.extend(["", f"• Lugar de referencia: {formatear_lugar_sede(sede_ref)}"])

        if observacion.strip():
            lineas.extend(["", f"Instrucciones de {solicitud.tipo_tramite.institucion.siglas}: {observacion.strip()}"])

        lineas.extend(
            [
                "",
                "Ingresa a Mi Panel en TrámitesVE para consultar tu expediente y descargar tu comprobante oficial con QR.",
            ]
        )

        try:
            enviar_notificacion(
                plantilla=plantilla,
                destinatario=email_ciu,
                titulo=titulo_correo,
                cuerpo="\n".join(lineas),
                codigo_destacado=solicitud.codigo_expediente,
                expediente_codigo=solicitud.codigo_expediente,
                institucion_origen_id=solicitud.tipo_tramite.institucion_id,
            )
        except Exception:
            pass

    return solicitud
