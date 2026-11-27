"""NotificationDispatcher blindado con aislamiento multi-institucional (0 fugas entre entes)."""

import logging
from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.core.mail import EmailMultiAlternatives
from django.utils.html import escape
from apps.core.models import EstadoCorreo, LogCorreo
from apps.users.models import AsignacionFuncionario

logger = logging.getLogger(__name__)

PLANTILLAS_ASUNTO = {
    "otp_registro": "Código de verificación · TrámitesVE",
    "otp_cambio_correo": "Confirma tu nuevo correo · TrámitesVE",
    "otp_autogestion_ejecutiva": "Código OTP de Autogestión Ejecutiva · TrámitesVE",
    "expediente_creado": "Expediente registrado {codigo} · TrámitesVE",
    "tramite_en_proceso": "Tu trámite está siendo procesado · {codigo} · TrámitesVE",
    "cita_asignada": "Tu trámite está listo para acudir a sede · {codigo} · TrámitesVE",
    "listo_para_retiro": "Actualización de tu trámite · {codigo} · TrámitesVE",
    "pago_reportado": "Recibimos tu reporte de Pago Móvil · {codigo} · TrámitesVE",
    "pago_conciliado": "Pago Móvil verificado · {codigo} · TrámitesVE",
    "pago_rechazado": "Tu reporte de Pago Móvil requiere corrección · {codigo} · TrámitesVE",
    "documento_rechazado": "Subsanación requerida en {codigo} · TrámitesVE",
    "expediente_aprobado": "Tu trámite está listo · {codigo} · TrámitesVE",
    "alerta_reintentos_pago": "[ALERTA AUDITORÍA] Bloqueo por reintentos de pago · {codigo}",
    "alerta_cita_mayor_un_anio": "[AUTORIZACIÓN SUPERIOR] Cita propuesta > 1 año · {codigo}",
    "alerta_autogestion_presidencial": "[ALERTA EJECUTIVA] Autogestión presidencial auditada · {codigo}",
    "vencimiento_documento_boveda": "Aviso de vencimiento de documento en tu Bóveda · TrámitesVE",
}


def _render_html(titulo: str, cuerpo: str, codigo_destacado: str = "") -> str:
    bloque_codigo = ""
    if codigo_destacado:
        bloque_codigo = (
            f'<div style="margin:20px 0;padding:16px;background:#F0F4F8;border-left:4px solid #0F294A;'
            f'border-radius:6px;text-align:center;font-family:monospace;font-size:24px;'
            f'font-weight:700;letter-spacing:3px;color:#0F294A;">{escape(codigo_destacado)}</div>'
        )
    cuerpo_html = escape(cuerpo).replace("\n", "<br>")
    return (
        "<!doctype html><html><body style='margin:0;padding:24px;background:#F4F6F9;font-family:Inter,Arial,sans-serif;'>"
        "<div style='max-width:560px;margin:0 auto;background:#FFFFFF;border-radius:10px;overflow:hidden;border:1px solid #D8E0EA;'>"
        "<div style='background:#0F294A;padding:18px 24px;color:#FFFFFF;'>"
        "<div style='font-size:11px;letter-spacing:1.2px;text-transform:uppercase;opacity:0.85;'>República Bolivariana de Venezuela · Plataforma Unificada</div>"
        "<div style='font-size:20px;font-weight:700;margin-top:4px;'>TrámitesVE</div>"
        "</div>"
        f"<div style='padding:24px;color:#1E293B;line-height:1.6;'>"
        f"<h2 style='margin:0 0 12px 0;font-size:18px;color:#0F294A;'>{escape(titulo)}</h2>"
        f"<p style='margin:0 0 12px 0;font-size:14px;'>{cuerpo_html}</p>"
        f"{bloque_codigo}"
        "<p style='margin:20px 0 0 0;font-size:12px;color:#64748B;border-top:1px solid #E2E8F0;padding-top:12px;'>"
        "Este es un mensaje oficial automático de TrámitesVE. No respondas a este correo."
        "</p></div></div></body></html>"
    )


def enviar_notificacion(
    *,
    plantilla: str,
    destinatario: str,
    titulo: str,
    cuerpo: str,
    codigo_destacado: str = "",
    expediente_codigo: str = "",
    institucion_origen_id: int | None = None,
    asignacion_destino: AsignacionFuncionario | None = None,
) -> LogCorreo:
    """Envía correo HTML + texto y audita en LogCorreo con blindaje anti-fuga entre instituciones."""
    if asignacion_destino is not None and institucion_origen_id is not None:
        es_master = asignacion_destino.rol.es_ministro_master
        if not es_master and asignacion_destino.institucion_id != institucion_origen_id:
            raise PermissionDenied(
                f"Fuga cross-institución bloqueada: destino={asignacion_destino.institucion_id} "
                f"!= origen={institucion_origen_id}"
            )

    asunto_tpl = PLANTILLAS_ASUNTO.get(plantilla, "Notificación oficial · TrámitesVE")
    asunto = asunto_tpl.format(codigo=expediente_codigo or "")
    html_body = _render_html(titulo, cuerpo, codigo_destacado)
    text_body = f"{titulo}\n\n{cuerpo}\n{codigo_destacado}".strip()

    estado_codigo = "ENVIADO"
    error_detalle = ""
    try:
        msg = EmailMultiAlternatives(
            subject=asunto,
            body=text_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[destinatario],
        )
        msg.attach_alternative(html_body, "text/html")
        msg.send(fail_silently=False)
    except Exception as exc:
        estado_codigo = "ERROR"
        error_detalle = str(exc)
        logger.warning("Fallo enviando correo %s a %s: %s", plantilla, destinatario, exc)

    estado_obj, _ = EstadoCorreo.objects.get_or_create(
        codigo=estado_codigo, defaults={"nombre": estado_codigo}
    )
    return LogCorreo.objects.create(
        plantilla=plantilla,
        destinatario=destinatario,
        asunto=asunto,
        institucion_id_ref=institucion_origen_id,
        expediente_codigo=expediente_codigo,
        estado_envio=estado_obj,
        error_detalle=error_detalle,
    )


def notificar_rol_institucional(
    *,
    institucion_id: int,
    rol_codigo: str,
    plantilla: str,
    titulo: str,
    cuerpo: str,
    expediente_codigo: str = "",
    incluir_ministro_master: bool = False,
) -> list[LogCorreo]:
    """Despacha notificación EXCLUSIVAMENTE a funcionarios del rol indicado en `institucion_id`."""
    logs: list[LogCorreo] = []
    asignaciones = (
        AsignacionFuncionario.objects.select_related("perfil__user", "rol", "institucion")
        .prefetch_related("rol__permisos")
        .filter(
            institucion_id=institucion_id,
            rol__codigo=rol_codigo,
            activo=True,
        )
    )
    for asig in asignaciones:
        email = asig.perfil.user.email
        if not email:
            continue
        logs.append(
            enviar_notificacion(
                plantilla=plantilla,
                destinatario=email,
                titulo=titulo,
                cuerpo=cuerpo,
                expediente_codigo=expediente_codigo,
                institucion_origen_id=institucion_id,
                asignacion_destino=asig,
            )
        )

    if incluir_ministro_master:
        masters = (
            AsignacionFuncionario.objects.select_related("perfil__user", "rol")
            .prefetch_related("rol__permisos")
            .filter(rol__permisos__codigo="MINISTRO_MASTER", activo=True)
            .distinct()
        )
        for master in masters:
            email = master.perfil.user.email
            if not email:
                continue
            logs.append(
                enviar_notificacion(
                    plantilla=plantilla,
                    destinatario=email,
                    titulo=titulo,
                    cuerpo=cuerpo,
                    expediente_codigo=expediente_codigo,
                    institucion_origen_id=institucion_id,
                    asignacion_destino=master,
                )
            )
    return logs
