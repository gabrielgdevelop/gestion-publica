"""Servicios de Pago Móvil con tasa BCV congelada 24h, FK SUDEBAN, UNIQUE ref y máx 3 intentos."""

import uuid
import re
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.core.mensajes import obtener_mensaje
from apps.core.models import ConfiguracionTasaBCV, Moneda
from apps.core.services.notification_dispatcher import (
    enviar_notificacion,
    notificar_rol_institucional,
)
from apps.pagos.models import BancoSudeban, EstadoOrdenPago, OrdenPago, ReportePagoMovil
from apps.tramites.models import (
    AlertaAnticorrupcion,
    EstadoSolicitud,
    HistorialEstadosSolicitud,
    SeveridadAlerta,
    SolicitudTramite,
    TipoAlerta,
)
from apps.tramites.services.autoevaluacion import obtener_tasa_bcv_activa

DATOS_PAGO_ENTE_DEFAULT = {
    "banco_codigo": "0191",
    "banco_nombre": "Banco Nacional de Crédito (BNC)",
    "rif_ente": "V-32235546",
    "cedula_receptor": "32235546",
    "telefono_ente": "04143387659",
    "telefono_formateado": "0414-3387659",
}


def _estado_orden(codigo: str) -> EstadoOrdenPago:
    obj, _ = EstadoOrdenPago.objects.get_or_create(codigo=codigo, defaults={"nombre": codigo})
    return obj


def crear_orden_pago(*, solicitud: SolicitudTramite, monto_usd: Decimal) -> OrdenPago:
    tasa_obj = ConfiguracionTasaBCV.objects.filter(activa=True).order_by("-vigente_desde").first()
    tasa = tasa_obj.tasa_bs if tasa_obj else obtener_tasa_bcv_activa()
    moneda_usd, _ = Moneda.objects.get_or_create(
        codigo="USD", defaults={"nombre": "Dólar Estadounidense", "simbolo": "$"}
    )
    monto_bs = (monto_usd * tasa).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    codigo = f"ORD-{solicitud.tipo_tramite.institucion.siglas}-{uuid.uuid4().hex[:8].upper()}"
    return OrdenPago.objects.create(
        solicitud=solicitud,
        moneda=moneda_usd,
        tasa_bcv_ref=tasa_obj,
        codigo_orden=codigo,
        monto_usd=monto_usd,
        tasa_bcv_congelada=tasa,
        monto_bs=monto_bs,
        estado=_estado_orden(OrdenPago.EstadoOrden.PENDIENTE),
        expira_en=timezone.now() + timedelta(hours=24),
        datos_destino_ente={
            **DATOS_PAGO_ENTE_DEFAULT,
            "ente": solicitud.tipo_tramite.institucion.siglas,
        },
    )


def reportar_pago_movil(
    *,
    codigo_orden: str,
    banco_emisor_codigo: str,
    telefono_emisor: str,
    cedula_titular: str,
    numero_referencia: str,
    fecha_pago: date,
    monto_reportado_bs: Decimal,
    actor_perfil,
    captura_archivo=None,
) -> tuple[int, dict]:
    """Concilia el reporte de Pago Móvil de forma atómica con select_for_update()."""
    with transaction.atomic():
        orden = (
            OrdenPago.objects.select_for_update()
            .select_related(
                "estado",
                "solicitud__tipo_tramite__institucion",
                "solicitud__estado_actual",
                "solicitud__solicitante_perfil__user",
            )
            .filter(codigo_orden=codigo_orden)
            .first()
        )
        if not orden:
            return 404, {"detail": "Orden de pago no encontrada."}

        # Protección anti-IDOR: solo el titular del expediente puede reportar su Pago Móvil
        if not actor_perfil or orden.solicitud.solicitante_perfil_id != actor_perfil.id:
            return 403, {"detail": "No tienes permisos para reportar pagos sobre esta orden."}

        if orden.estado.codigo in (
            OrdenPago.EstadoOrden.CONCILIADA,
            OrdenPago.EstadoOrden.REPORTADA,
        ):
            return 200, {
                "ok": True,
                "estado": orden.estado.codigo,
                "codigo_orden": orden.codigo_orden,
            }

        if orden.estado.codigo == OrdenPago.EstadoOrden.BLOQUEADA_INTENTOS:
            return 423, obtener_mensaje("MSG_PAGO_BLOQUEADO", codigo_orden=orden.codigo_orden)

        # Verificación estricta de expiración > 24h (HTTP 410 Gone)
        if timezone.now() > orden.expira_en or orden.estado.codigo == OrdenPago.EstadoOrden.EXPIRADA:
            orden.estado = _estado_orden(OrdenPago.EstadoOrden.EXPIRADA)
            orden.save(update_fields=["estado", "actualizado_en"])
            return 410, obtener_mensaje("MSG_PAGO_TASA_EXPIRADA", codigo_orden=orden.codigo_orden)

        # Validar banco SUDEBAN por FK real
        banco = BancoSudeban.objects.filter(codigo=banco_emisor_codigo, activo=True).first()
        if not banco:
            raise ValidationError({"banco_emisor_codigo": "Código de banco SUDEBAN no válido."})

        # Validaciones normativas Sección 5.6: teléfono celular venezolano y ventana de fecha_pago
        tel_digitos = re.sub(r"\D", "", str(telefono_emisor or ""))
        if not re.fullmatch(r"(0412|0414|0424|0416|0426)\d{7}", tel_digitos):
            return 400, {
                "detail": "Ingresa un teléfono móvil venezolano válido (0412, 0414, 0424, 0416 o 0426 seguido de 7 dígitos)."
            }

        hoy_local = timezone.localdate()
        fecha_min = orden.creado_en.date() - timedelta(days=1)
        if fecha_pago > hoy_local + timedelta(days=1) or fecha_pago < fecha_min:
            return 400, {
                "detail": "La fecha del Pago Móvil debe corresponder al período de emisión de esta orden y no puede ser futura."
            }

        monto_valido = abs(Decimal(str(monto_reportado_bs)) - orden.monto_bs) <= Decimal("0.05")
        ref_valida = len(str(numero_referencia).strip()) >= 6 and str(numero_referencia).strip().isdigit()

        if not monto_valido or not ref_valida:
            orden.intentos_fallidos += 1
            bloqueada = orden.intentos_fallidos >= 3
            if bloqueada:
                orden.estado = _estado_orden(OrdenPago.EstadoOrden.BLOQUEADA_INTENTOS)
            orden.save(update_fields=["intentos_fallidos", "estado", "actualizado_en"])

            if bloqueada:
                inst = orden.solicitud.tipo_tramite.institucion
                tipo_alerta, _ = TipoAlerta.objects.get_or_create(
                    codigo=AlertaAnticorrupcion.TipoAlerta.REINTENTOS_PAGO,
                    defaults={"nombre": "Exceso de intentos de conciliación Pago Móvil"},
                )
                sev_alta, _ = SeveridadAlerta.objects.get_or_create(
                    codigo=AlertaAnticorrupcion.Severidad.ALTA,
                    defaults={"nombre": "Alta", "orden": 2},
                )
                AlertaAnticorrupcion.objects.create(
                    tipo=tipo_alerta,
                    severidad=sev_alta,
                    institucion=inst,
                    solicitud=orden.solicitud,
                    actor_perfil=actor_perfil,
                    resumen=f"Orden {orden.codigo_orden} bloqueada tras 3 intentos fallidos de conciliación.",
                    detalle={
                        "codigo_orden": orden.codigo_orden,
                        "intentos_fallidos": orden.intentos_fallidos,
                        "monto_esperado_bs": str(orden.monto_bs),
                        "monto_reportado_bs": str(monto_reportado_bs),
                    },
                )
                notificar_rol_institucional(
                    institucion_id=inst.id,
                    rol_codigo="INSPECTOR_INVESTIGACIONES",
                    plantilla="alerta_reintentos_pago",
                    titulo=f"Bloqueo de Orden de Pago {orden.codigo_orden}",
                    cuerpo=(
                        f"El expediente {orden.solicitud.codigo_expediente} alcanzó 3 intentos fallidos "
                        f"de Pago Móvil (monto esperado Bs. {orden.monto_bs}). Se bloqueó la orden automáticamente."
                    ),
                    expediente_codigo=orden.solicitud.codigo_expediente,
                )
                return 423, obtener_mensaje(
                    "MSG_PAGO_BLOQUEADO",
                    intentos_fallidos=orden.intentos_fallidos,
                    estado=orden.estado.codigo,
                )

            return 400, {
                "ok": False,
                "intentos_fallidos": orden.intentos_fallidos,
                "intentos_restantes": 3 - orden.intentos_fallidos,
                "detail": f"El monto reportado (Bs. {monto_reportado_bs}) o la referencia no coinciden con la orden (Bs. {orden.monto_bs}).",
            }

        captura_sha256 = ""
        if captura_archivo is not None:
            import hashlib
            raw_bytes = captura_archivo.read()
            captura_sha256 = hashlib.sha256(raw_bytes).hexdigest()
            captura_archivo.seek(0)

        try:
            with transaction.atomic():
                reporte = ReportePagoMovil.objects.create(
                    orden_pago=orden,
                    banco_emisor=banco,
                    telefono_emisor=telefono_emisor,
                    cedula_titular=cedula_titular,
                    numero_referencia=str(numero_referencia).strip(),
                    fecha_pago=fecha_pago,
                    monto_reportado_bs=monto_reportado_bs,
                    captura_comprobante=captura_archivo,
                    captura_sha256=captura_sha256,
                    conciliado=False,
                )
        except IntegrityError:
            return 409, obtener_mensaje("MSG_PAGO_REFERENCIA_DUPLICADA")

        orden.estado = _estado_orden(OrdenPago.EstadoOrden.REPORTADA)
        orden.save(update_fields=["estado", "actualizado_en"])

        sol = orden.solicitud
        estado_rev = EstadoSolicitud.objects.filter(codigo="EN_REVISION").first()
        if estado_rev and sol.estado_actual.codigo in ("BORRADOR", "PENDIENTE_PAGO"):
            prev = sol.estado_actual
            sol.estado_actual = estado_rev
            sol.save(update_fields=["estado_actual", "actualizado_en"])
            HistorialEstadosSolicitud.objects.create(
                solicitud=sol,
                estado_anterior=prev,
                estado_nuevo=estado_rev,
                actor_perfil=actor_perfil,
                institucion=sol.tipo_tramite.institucion,
                observacion=(
                    f"Pago Móvil reportado (Ref. {reporte.numero_referencia}, Bs. {orden.monto_bs}). "
                    "Pendiente de verificación por funcionario junto con la documentación."
                ),
            )
        else:
            HistorialEstadosSolicitud.objects.create(
                solicitud=sol,
                estado_anterior=sol.estado_actual,
                estado_nuevo=sol.estado_actual,
                actor_perfil=actor_perfil,
                institucion=sol.tipo_tramite.institucion,
                observacion=(
                    f"Pago Móvil reportado (Ref. {reporte.numero_referencia}, Bs. {orden.monto_bs}). "
                    "Pendiente de verificación por funcionario."
                ),
            )

        if sol.solicitante_perfil.user.email:
            enviar_notificacion(
                plantilla="pago_reportado",
                destinatario=sol.solicitante_perfil.user.email,
                titulo="Recibimos tu reporte de Pago Móvil",
                cuerpo=(
                    f"Registramos tu reporte por Bs. {orden.monto_bs} (Ref. {reporte.numero_referencia}) "
                    f"para el expediente {sol.codigo_expediente}. Un funcionario del ente verificará "
                    "el pago junto con tus recaudos."
                ),
                codigo_destacado=orden.codigo_orden,
                expediente_codigo=sol.codigo_expediente,
                institucion_origen_id=sol.tipo_tramite.institucion_id,
            )

        return 200, {
            "ok": True,
            "estado": orden.estado.codigo,
            "codigo_orden": orden.codigo_orden,
            "referencia": reporte.numero_referencia,
            "monto_bs": str(orden.monto_bs),
            "expediente_estado": sol.estado_actual.codigo,
            "mensaje": "Pago Móvil reportado. Un funcionario verificará el comprobante junto con tus documentos.",
        }


def verificar_pago_movil_backoffice(
    *,
    codigo_orden: str,
    aprobar: bool,
    observacion: str,
    actor_perfil,
) -> tuple[int, dict]:
    """Permite a un funcionario validar o rechazar manualmente el reporte de Pago Móvil."""
    with transaction.atomic():
        orden = (
            OrdenPago.objects.select_for_update()
            .select_related(
                "estado",
                "solicitud__tipo_tramite__institucion",
                "solicitud__estado_actual",
                "solicitud__solicitante_perfil__user",
            )
            .filter(codigo_orden=codigo_orden)
            .first()
        )
        if not orden:
            return 404, {"detail": "Orden de pago no encontrada."}

        reporte = (
            ReportePagoMovil.objects.select_related("banco_emisor")
            .filter(orden_pago=orden)
            .order_by("-creado_en")
            .first()
        )
        if not reporte:
            return 400, {"detail": "Esta orden aún no tiene un reporte de Pago Móvil cargado."}

        sol = orden.solicitud
        obs_limpia = (observacion or "").strip()

        if aprobar:
            reporte.conciliado = True
            reporte.motivo_rechazo = ""
            reporte.save(update_fields=["conciliado", "motivo_rechazo", "actualizado_en"])

            orden.estado = _estado_orden(OrdenPago.EstadoOrden.CONCILIADA)
            orden.save(update_fields=["estado", "actualizado_en"])

            nota_hist = (
                f"Pago Móvil verificado por funcionario (Ref. {reporte.numero_referencia}, Bs. {orden.monto_bs})."
            )
            if obs_limpia:
                nota_hist = f"{nota_hist} {obs_limpia}"

            HistorialEstadosSolicitud.objects.create(
                solicitud=sol,
                estado_anterior=sol.estado_actual,
                estado_nuevo=sol.estado_actual,
                actor_perfil=actor_perfil,
                institucion=sol.tipo_tramite.institucion,
                observacion=nota_hist,
            )

            from apps.tramites.services.expedientes import evaluar_promocion_prevalidada

            evaluar_promocion_prevalidada(sol, actor_perfil)

            if sol.solicitante_perfil.user.email:
                enviar_notificacion(
                    plantilla="pago_conciliado",
                    destinatario=sol.solicitante_perfil.user.email,
                    titulo="Tu Pago Móvil fue verificado correctamente",
                    cuerpo=(
                        f"El funcionario de {sol.tipo_tramite.institucion.siglas} validó tu Pago Móvil "
                        f"por Bs. {orden.monto_bs} (Ref. {reporte.numero_referencia}) del expediente "
                        f"{sol.codigo_expediente}."
                    ),
                    codigo_destacado=orden.codigo_orden,
                    expediente_codigo=sol.codigo_expediente,
                    institucion_origen_id=sol.tipo_tramite.institucion_id,
                )

            return 200, {
                "ok": True,
                "estado": orden.estado.codigo,
                "codigo_orden": orden.codigo_orden,
                "conciliado": True,
                "mensaje": "Pago Móvil verificado y aprobado correctamente.",
            }

        # Rechazo manual: habilita al ciudadano a volver a reportar el pago
        motivo = obs_limpia or "El comprobante de Pago Móvil no pudo ser verificado. Verifica los datos y vuelve a reportar."
        reporte.conciliado = False
        reporte.motivo_rechazo = motivo
        reporte.save(update_fields=["conciliado", "motivo_rechazo", "actualizado_en"])

        orden.estado = _estado_orden(OrdenPago.EstadoOrden.PENDIENTE)
        orden.save(update_fields=["estado", "actualizado_en"])

        HistorialEstadosSolicitud.objects.create(
            solicitud=sol,
            estado_anterior=sol.estado_actual,
            estado_nuevo=sol.estado_actual,
            actor_perfil=actor_perfil,
            institucion=sol.tipo_tramite.institucion,
            observacion=f"Pago Móvil rechazado por funcionario (Ref. {reporte.numero_referencia}): {motivo}",
        )

        if sol.solicitante_perfil.user.email:
            enviar_notificacion(
                plantilla="pago_rechazado",
                destinatario=sol.solicitante_perfil.user.email,
                titulo="Tu reporte de Pago Móvil requiere corrección",
                cuerpo=(
                    f"El funcionario de {sol.tipo_tramite.institucion.siglas} observó tu reporte de Pago Móvil "
                    f"(Ref. {reporte.numero_referencia}) del expediente {sol.codigo_expediente}: {motivo}"
                ),
                codigo_destacado=orden.codigo_orden,
                expediente_codigo=sol.codigo_expediente,
                institucion_origen_id=sol.tipo_tramite.institucion_id,
            )

        return 200, {
            "ok": True,
            "estado": orden.estado.codigo,
            "codigo_orden": orden.codigo_orden,
            "conciliado": False,
            "motivo_rechazo": motivo,
            "mensaje": "Pago Móvil marcado como rechazado. El ciudadano podrá cargar un nuevo comprobante.",
        }
