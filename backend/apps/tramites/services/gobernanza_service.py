"""Servicios de gobernanza multi-institucional, Least Busy, Bóveda v1/v2, Outbox y Autogestión Presidencial."""

import hashlib
import hmac
import secrets
from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone

from apps.core.mensajes import obtener_mensaje
from apps.core.models import AuditLog, EventoOutbox
from apps.core.services.notification_dispatcher import (
    enviar_notificacion,
    notificar_rol_institucional,
)
from apps.core.services.outbox_service import encolar_evento_outbox, procesar_outbox
from apps.tramites.models import (
    ActivoJuridicoBoveda,
    AlertaAnticorrupcion,
    CertificadoEmitido,
    DocumentoSolicitud,
    EstadoDocumento,
    EstadoSolicitud,
    HistorialEstadosSolicitud,
    Requisito,
    SeveridadAlerta,
    SolicitudTramite,
    TipoAlerta,
    TipoCertificado,
    VersionDocumento,
)
from apps.tramites.services.qr_service import cachear_qr_en_redis, firmar_qr_hmac
from apps.users.models import AsignacionFuncionario, Perfil


def generar_codigo_expediente_tve(siglas_ente: str, codigo_estado: str = "DC") -> str:
    """Nivel 3: Código semántico TVE-{AÑO}-{SIGLAS_ENTE}-{COD_ESTADO}-{SEQ6}."""
    anio = timezone.now().year
    siglas = siglas_ente.upper().replace(" ", "")[:10]
    cod_est = (codigo_estado or "DC").upper()[:4]
    seq = SolicitudTramite.objects.count() + 1
    candidato = f"TVE-{anio}-{siglas}-{cod_est}-{seq:06d}"
    while SolicitudTramite.objects.filter(codigo_expediente=candidato).exists():
        seq += 1
        candidato = f"TVE-{anio}-{siglas}-{cod_est}-{seq:06d}"
    return candidato


def asignar_funcionario_least_busy(solicitud: SolicitudTramite) -> Perfil | None:
    """Asigna el expediente al funcionario activo del mismo ente con menor carga abierta."""
    asignaciones = (
        AsignacionFuncionario.objects.select_related("perfil", "rol")
        .filter(
            institucion_id=solicitud.tipo_tramite.institucion_id,
            activo=True,
            rol__codigo__in=["FUNCIONARIO_N1", "FUNCIONARIO_N2"],
        )
        .annotate(
            carga=Count(
                "perfil__expedientes_asignados",
                filter=~Q(perfil__expedientes_asignados__estado_actual__es_estado_final=True),
            )
        )
        .order_by("carga", "id")
    )
    primero = asignaciones.first()
    if primero:
        solicitud.funcionario_asignado = primero.perfil
        solicitud.save(update_fields=["funcionario_asignado", "actualizado_en"])
        return primero.perfil
    return None


def obtener_asignacion_institucional(perfil: Perfil, institucion_id: int | None = None) -> AsignacionFuncionario | None:
    qs = AsignacionFuncionario.objects.select_related("rol", "institucion", "sede").filter(
        perfil=perfil, activo=True
    )
    if institucion_id is not None:
        return qs.filter(institucion_id=institucion_id).first()
    return qs.first()


def verificar_jurisdiccion_institucional(
    *,
    perfil: Perfil,
    solicitud: SolicitudTramite,
    requiere_escritura: bool = True,
) -> tuple[bool, int, dict | None, AsignacionFuncionario | None]:
    """Verifica aislamiento estricto multi-institucional y matriz RBAC de 8 roles."""
    todas = list(
        AsignacionFuncionario.objects.select_related("rol", "institucion")
        .prefetch_related("rol__permisos")
        .filter(perfil=perfil, activo=True)
    )
    if not todas:
        return False, 403, obtener_mensaje("MSG_SIN_PERMISO_ENTE"), None

    # Ministro Master NO puede aprobar/rechazar expedientes ciudadanos
    if any(a.rol.es_ministro_master for a in todas) and requiere_escritura:
        return (
            False,
            403,
            {
                "codigo": "ERR_MASTER_NO_APROBADOR",
                "detail": "El rol MINISTRO_MASTER gobierna catálogo y DAG, pero no puede aprobar expedientes ciudadanos.",
            },
            None,
        )

    asig_ente = next(
        (a for a in todas if a.institucion_id == solicitud.tipo_tramite.institucion_id),
        None,
    )
    if not asig_ente:
        tipo_alerta, _ = TipoAlerta.objects.get_or_create(
            codigo=AlertaAnticorrupcion.TipoAlerta.ACCESO_CROSS_ENTE,
            defaults={"nombre": "Intento de acceso inter-institucional no autorizado"},
        )
        sev_critica, _ = SeveridadAlerta.objects.get_or_create(
            codigo=AlertaAnticorrupcion.Severidad.CRITICA,
            defaults={"nombre": "Crítica", "orden": 3},
        )
        AlertaAnticorrupcion.objects.create(
            tipo=tipo_alerta,
            severidad=sev_critica,
            institucion=solicitud.tipo_tramite.institucion,
            solicitud=solicitud,
            actor_perfil=perfil,
            resumen=(
                f"Intento de acceso cross-institución de {perfil.documento_formateado} "
                f"sobre expediente {solicitud.codigo_expediente}."
            ),
            detalle={
                "ente_expediente": solicitud.tipo_tramite.institucion.siglas,
                "entes_actor": [a.institucion.siglas for a in todas],
            },
        )
        return False, 403, obtener_mensaje("MSG_SIN_PERMISO_ENTE"), None

    if requiere_escritura and asig_ente.rol.solo_lectura_auditoria:
        return (
            False,
            403,
            {
                "codigo": "ERR_INSPECTOR_SOLO_LECTURA",
                "detail": "El rol INSPECTOR_INVESTIGACIONES es estrictamente de solo lectura.",
            },
            asig_ente,
        )

    return True, 200, None, asig_ente


def calcular_hash_y_sello(contenido: bytes) -> tuple[str, str]:
    sha256 = hashlib.sha256(contenido).hexdigest()
    key = getattr(settings, "DOCUMENT_HMAC_KEY", "tramitesve-doc-hmac-dev-key-2026").encode("utf-8")
    sello = hmac.new(key, sha256.encode("utf-8"), hashlib.sha256).hexdigest()
    return sha256, sello


def subir_documento_versionado(
    *,
    solicitud: SolicitudTramite,
    requisito: Requisito,
    archivo,
    actor_perfil: Perfil,
) -> tuple[int, dict]:
    """Sube documento a bóveda con UUIDv4 + SHA-256; bloquea sobreescritura si ya fue aprobado; crea v2 en subsanación."""
    contenido = archivo.read()
    archivo.seek(0)
    sha256, sello = calcular_hash_y_sello(contenido)
    estado_cargado = EstadoDocumento.objects.get(codigo="CARGADO")

    with transaction.atomic():
        doc = (
            DocumentoSolicitud.objects.select_for_update()
            .filter(solicitud=solicitud, requisito=requisito)
            .first()
        )
        if doc and doc.inmutable:
            return 409, {
                "codigo": "ERR_DOCUMENTO_INMUTABLE",
                "detail": "Este documento ya fue aprobado y sellado como inmutable; no puede sobrescribirse.",
            }

        if not doc or (doc.estado.codigo == "PENDIENTE" and not doc.sha256_hash):
            if not doc:
                doc = DocumentoSolicitud.objects.create(
                    solicitud=solicitud,
                    requisito=requisito,
                    estado=estado_cargado,
                    archivo=archivo,
                    nombre_original=getattr(archivo, "name", "documento.pdf"),
                    tamano_bytes=len(contenido),
                    sha256_hash=sha256,
                    sello_hmac=sello,
                    version_actual=1,
                )
            else:
                doc.archivo = archivo
                doc.nombre_original = getattr(archivo, "name", "documento.pdf")
                doc.tamano_bytes = len(contenido)
                doc.sha256_hash = sha256
                doc.sello_hmac = sello
                doc.version_actual = 1
                doc.estado = estado_cargado
                doc.save()

            VersionDocumento.objects.create(
                documento=doc,
                numero_version=1,
                archivo=doc.archivo,
                nombre_original=doc.nombre_original,
                tamano_bytes=len(contenido),
                sha256_hash=sha256,
                sello_hmac=sello,
                subido_por_perfil=actor_perfil,
                observacion="Carga inicial v1.",
            )
        else:
            nueva_v = doc.version_actual + 1
            doc.archivo = archivo
            doc.nombre_original = getattr(archivo, "name", f"subsanacion_v{nueva_v}.pdf")
            doc.tamano_bytes = len(contenido)
            doc.sha256_hash = sha256
            doc.sello_hmac = sello
            doc.version_actual = nueva_v
            doc.estado = estado_cargado
            doc.observacion_revision = ""
            doc.save()

            VersionDocumento.objects.create(
                documento=doc,
                numero_version=nueva_v,
                archivo=doc.archivo,
                nombre_original=doc.nombre_original,
                tamano_bytes=len(contenido),
                sha256_hash=sha256,
                sello_hmac=sello,
                subido_por_perfil=actor_perfil,
                observacion=f"Subsanación documental v{nueva_v}.",
            )

            # Si el expediente estaba en SUBSANACION_REQUERIDA, regresa a EN_REVISION
            if solicitud.estado_actual.codigo == "SUBSANACION_REQUERIDA":
                est_rev = EstadoSolicitud.objects.get(codigo="EN_REVISION")
                prev = solicitud.estado_actual
                solicitud.estado_actual = est_rev
                solicitud.save(update_fields=["estado_actual", "actualizado_en"])
                HistorialEstadosSolicitud.objects.create(
                    solicitud=solicitud,
                    estado_anterior=prev,
                    estado_nuevo=est_rev,
                    actor_perfil=actor_perfil,
                    institucion=solicitud.tipo_tramite.institucion,
                    observacion=f"Ciudadano cargó subsanación v{nueva_v} para {requisito.nombre}.",
                )

    return 201, {
        "id": doc.id,
        "documento_uuid": str(doc.documento_uuid),
        "version_actual": doc.version_actual,
        "sha256_hash": doc.sha256_hash,
        "estado": doc.estado.codigo,
        "inmutable": doc.inmutable,
    }


def revisar_documento_atomico(
    *,
    documento: DocumentoSolicitud,
    actor_perfil: Perfil,
    aprobar: bool,
    observacion: str = "",
) -> DocumentoSolicitud:
    with transaction.atomic():
        doc = DocumentoSolicitud.objects.select_for_update().select_related(
            "solicitud__tipo_tramite__institucion",
            "solicitud__solicitante_perfil__user",
            "requisito__tipo_recaudo",
        ).get(pk=documento.pk)
        sol = doc.solicitud

        if aprobar:
            doc.estado = EstadoDocumento.objects.get(codigo="APROBADO")
            doc.inmutable = True
            doc.revisado_por_perfil = actor_perfil
            doc.observacion_revision = observacion or "Documento validado y sellado."
            doc.save()

            # Guardar en Bóveda Ciudadana para Cero Duplicidad en futuros trámites
            if doc.sha256_hash:
                ActivoJuridicoBoveda.objects.update_or_create(
                    perfil=sol.solicitante_perfil,
                    tipo_recaudo=doc.requisito.tipo_recaudo,
                    defaults={
                        "institucion_emisora": doc.requisito.institucion_emisora or sol.tipo_tramite.institucion,
                        "archivo": doc.archivo,
                        "nombre_original": doc.nombre_original,
                        "tamano_bytes": doc.tamano_bytes,
                        "sha256_hash": doc.sha256_hash,
                        "sello_hmac": doc.sello_hmac,
                        "vigente": True,
                        "fecha_emision": doc.fecha_emision_doc or timezone.now().date(),
                        "fecha_vencimiento": doc.fecha_vencimiento_doc,
                    },
                )
        else:
            doc.estado = EstadoDocumento.objects.get(codigo="RECHAZADO")
            doc.inmutable = False
            doc.revisado_por_perfil = actor_perfil
            doc.observacion_revision = observacion or "Documento ilegible o incompleto; requiere subsanación."
            doc.save()

            est_sub = EstadoSolicitud.objects.get(codigo="SUBSANACION_REQUERIDA")
            prev = sol.estado_actual
            sol.estado_actual = est_sub
            sol.save(update_fields=["estado_actual", "actualizado_en"])
            HistorialEstadosSolicitud.objects.create(
                solicitud=sol,
                estado_anterior=prev,
                estado_nuevo=est_sub,
                actor_perfil=actor_perfil,
                institucion=sol.tipo_tramite.institucion,
                observacion=f"Documento '{doc.requisito.nombre}' rechazado: {doc.observacion_revision}",
            )
            if sol.solicitante_perfil.user.email:
                enviar_notificacion(
                    plantilla="documento_rechazado",
                    destinatario=sol.solicitante_perfil.user.email,
                    titulo="Se requiere subsanación de un documento",
                    cuerpo=(
                        f"El documento '{doc.requisito.nombre}' de tu expediente {sol.codigo_expediente} "
                        f"fue observado: {doc.observacion_revision}. Sube una nueva versión desde Mi Panel."
                    ),
                    expediente_codigo=sol.codigo_expediente,
                    institucion_origen_id=sol.tipo_tramite.institucion_id,
                )
        return doc


def aprobar_expediente_y_despachar_outbox(
    *,
    solicitud: SolicitudTramite,
    actor_perfil: Perfil,
    observacion: str = "Expediente aprobado y sellado.",
    despachar_ahora: bool = True,
) -> tuple[SolicitudTramite, EventoOutbox]:
    """Aprueba expediente, emite certificado QR en Redis y encola envío idempotente en Outbox."""
    with transaction.atomic():
        sol = SolicitudTramite.objects.select_for_update().select_related(
            "tipo_tramite__institucion",
            "estado_actual",
            "solicitante_perfil__user",
        ).get(pk=solicitud.pk)

        est_apr = EstadoSolicitud.objects.get(codigo="APROBADO")
        prev = sol.estado_actual
        sol.estado_actual = est_apr
        sol.qr_sello_hmac = firmar_qr_hmac(sol.codigo_expediente, sol.qr_token_hash, est_apr.codigo)
        sol.save(update_fields=["estado_actual", "qr_sello_hmac", "actualizado_en"])

        HistorialEstadosSolicitud.objects.create(
            solicitud=sol,
            estado_anterior=prev,
            estado_nuevo=est_apr,
            actor_perfil=actor_perfil,
            institucion=sol.tipo_tramite.institucion,
            observacion=observacion,
        )

        tipo_cert, _ = TipoCertificado.objects.get_or_create(
            codigo=CertificadoEmitido.TipoCertificado.RESOLUCION_FINAL,
            defaults={"nombre": "Certificado / Resolución Final"},
        )
        CertificadoEmitido.objects.get_or_create(
            solicitud=sol,
            tipo=tipo_cert,
            defaults={
                "verification_token": sol.qr_token_hash,
                "sello_hmac": sol.qr_sello_hmac,
                "vigente": True,
            },
        )

        evento = encolar_evento_outbox(
            idempotency_key=f"OUTBOX-{sol.codigo_expediente}-APROBADO",
            ente_destino=sol.tipo_tramite.institucion.siglas,
            tipo_evento="EXPEDIENTE_APROBADO",
            entidad_origen="SolicitudTramite",
            entidad_id=str(sol.id),
            institucion_id=sol.tipo_tramite.institucion_id,
            payload={
                "codigo_expediente": sol.codigo_expediente,
                "tramite_slug": sol.tipo_tramite.slug,
                "documento_ciudadano": sol.solicitante_perfil.documento_formateado,
                "aprobado_por": actor_perfil.documento_formateado,
            },
        )

    cachear_qr_en_redis(sol)

    if despachar_ahora:
        procesar_outbox(limit=5)
        evento = EventoOutbox.objects.select_related("estado").get(pk=evento.pk)
        if evento.estado.codigo == EventoOutbox.EstadoOutbox.ENVIADO:
            num_reg = (evento.respuesta_ente or {}).get("numero_registro_ente", "")
            if num_reg:
                sol.numero_registro_ente = num_reg
                sol.save(update_fields=["numero_registro_ente", "actualizado_en"])
                cachear_qr_en_redis(sol)

    if sol.solicitante_perfil.user.email:
        enviar_notificacion(
            plantilla="expediente_aprobado",
            destinatario=sol.solicitante_perfil.user.email,
            titulo="¡Tu expediente fue aprobado!",
            cuerpo=(
                f"El expediente {sol.codigo_expediente} ({sol.tipo_tramite.titulo}) fue aprobado. "
                f"Ya puedes consultar y verificar tu comprobante QR oficial."
            ),
            codigo_destacado=sol.codigo_expediente,
            expediente_codigo=sol.codigo_expediente,
            institucion_origen_id=sol.tipo_tramite.institucion_id,
        )

    return sol, evento


def solicitar_otp_autogestion_presidencial(solicitud: SolicitudTramite, presidente_perfil: Perfil) -> str:
    otp = f"{secrets.randbelow(1000000):06d}"
    cache.set(f"otp:exec:{solicitud.id}:{presidente_perfil.id}", otp, timeout=300)
    if presidente_perfil.user.email:
        enviar_notificacion(
            plantilla="otp_autogestion_ejecutiva",
            destinatario=presidente_perfil.user.email,
            titulo="Código OTP de Autogestión Ejecutiva Presidencial",
            cuerpo=(
                f"Has solicitado un código de doble factor para actuar sobre tu propio expediente "
                f"{solicitud.codigo_expediente}. Esta operación quedará auditada y notificada a Inspectoría y Ministro Master."
            ),
            codigo_destacado=otp,
            expediente_codigo=solicitud.codigo_expediente,
            institucion_origen_id=solicitud.tipo_tramite.institucion_id,
        )
    return otp


def ejecutar_autogestion_presidencial(
    *,
    solicitud: SolicitudTramite,
    presidente_perfil: Perfil,
    otp_codigo: str,
    justificacion: str,
) -> tuple[int, dict]:
    cache_key = f"otp:exec:{solicitud.id}:{presidente_perfil.id}"
    esperado = cache.get(cache_key)
    if not esperado or str(otp_codigo).strip() != str(esperado):
        return 400, {"detail": "Código OTP inválido o expirado para autogestión ejecutiva."}
    if not justificacion or len(justificacion.strip()) < 15:
        return 400, {"detail": "Debes suministrar una justificación escrita detallada (mínimo 15 caracteres)."}

    cache.delete(cache_key)
    sol, evento = aprobar_expediente_y_despachar_outbox(
        solicitud=solicitud,
        actor_perfil=presidente_perfil,
        observacion=f"[AUTOGESTIÓN EJECUTIVA AUDITADA] {justificacion.strip()}",
    )

    AuditLog.objects.create(
        usuario=presidente_perfil.user,
        institucion_id_ref=sol.tipo_tramite.institucion_id,
        accion="AUDIT_EXECUTIVE_SELF_ACTION",
        entidad="SolicitudTramite",
        entidad_id=str(sol.id),
        detalle={
            "codigo_expediente": sol.codigo_expediente,
            "presidente": presidente_perfil.documento_formateado,
            "justificacion": justificacion.strip(),
        },
    )

    tipo_alerta, _ = TipoAlerta.objects.get_or_create(
        codigo=AlertaAnticorrupcion.TipoAlerta.AUTOGESTION_EJECUTIVA,
        defaults={"nombre": "Autogestión ejecutiva presidencial auditada"},
    )
    sev_critica, _ = SeveridadAlerta.objects.get_or_create(
        codigo=AlertaAnticorrupcion.Severidad.CRITICA,
        defaults={"nombre": "Crítica", "orden": 3},
    )
    AlertaAnticorrupcion.objects.create(
        tipo=tipo_alerta,
        severidad=sev_critica,
        institucion=sol.tipo_tramite.institucion,
        solicitud=sol,
        actor_perfil=presidente_perfil,
        resumen=f"Autogestión ejecutiva presidencial sobre expediente propio {sol.codigo_expediente}.",
        detalle={"justificacion": justificacion.strip()},
    )

    notificar_rol_institucional(
        institucion_id=sol.tipo_tramite.institucion_id,
        rol_codigo="INSPECTOR_INVESTIGACIONES",
        plantilla="alerta_autogestion_presidencial",
        titulo=f"Autogestión Ejecutiva Auditada · {sol.codigo_expediente}",
        cuerpo=(
            f"El Presidente de {sol.tipo_tramite.institucion.siglas} ({presidente_perfil.nombre_mostrar}) "
            f"aprobó su propio expediente {sol.codigo_expediente} con OTP. Justificación: {justificacion.strip()}"
        ),
        expediente_codigo=sol.codigo_expediente,
        incluir_ministro_master=True,
    )

    return 200, {
        "ok": True,
        "codigo_expediente": sol.codigo_expediente,
        "estado": sol.estado_actual.codigo,
        "outbox_estado": evento.estado.codigo,
        **obtener_mensaje("MSG_AUTOGESTION_PRESIDENTE"),
    }
