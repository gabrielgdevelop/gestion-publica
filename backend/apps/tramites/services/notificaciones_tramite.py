"""Correos de ciclo de vida del trámite ciudadano:
1. Cuando el trámite entra en procesamiento/revisión (`tramite_en_proceso`).
2. Cuando está listo para acudir al lugar con Día, Fecha, Hora y Lugar explícitos (`cita_asignada` / `expediente_aprobado`).
"""

from datetime import date
from apps.core.services.notification_dispatcher import enviar_notificacion

DIAS_SEMANA_ES = (
    "Lunes",
    "Martes",
    "Miércoles",
    "Jueves",
    "Viernes",
    "Sábado",
    "Domingo",
)

MESES_ES = (
    "",
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)


def formatear_dia_y_fecha_es(fecha: date) -> tuple[str, str]:
    dia_semana = DIAS_SEMANA_ES[fecha.weekday()]
    fecha_texto = f"{fecha.day} de {MESES_ES[fecha.month]} de {fecha.year}"
    return dia_semana, fecha_texto


def formatear_lugar_sede(sede) -> str:
    if not sede:
        return "Sede principal de la institución"
    partes = [sede.nombre]
    direccion = getattr(sede, "direccion", None)
    if direccion:
        det = (direccion.detalle or "").strip()
        parr = getattr(direccion, "parroquia", None)
        mun = getattr(parr, "municipio", None) if parr else None
        est = getattr(mun, "estado", None) if mun else None
        ubic = ", ".join(
            x for x in (det, parr.nombre if parr else "", mun.nombre if mun else "", est.nombre if est else "") if x
        )
        if ubic:
            partes.append(ubic)
    return " — ".join(partes)


def notificar_tramite_en_proceso(solicitud) -> None:
    """Correo 1: avisa al ciudadano que sus recaudos fueron recibidos y el trámite está en procesamiento."""
    email = getattr(solicitud.solicitante_perfil.user, "email", "")
    if not email:
        return
    try:
        enviar_notificacion(
            plantilla="tramite_en_proceso",
            destinatario=email,
            titulo="Tu trámite ya está siendo procesado",
            cuerpo=(
                f"Hola {solicitud.solicitante_perfil.nombre_mostrar},\n\n"
                f"Recibimos tu solicitud para «{solicitud.tipo_tramite.titulo}» ante "
                f"{solicitud.tipo_tramite.institucion.nombre} ({solicitud.tipo_tramite.institucion.siglas}).\n\n"
                "Un funcionario ya se encuentra revisando tus recaudos. Te enviaremos otro correo apenas "
                "tu trámite esté listo o te asignen la fecha, hora y sede para acudir."
            ),
            codigo_destacado=solicitud.codigo_expediente,
            expediente_codigo=solicitud.codigo_expediente,
            institucion_origen_id=solicitud.tipo_tramite.institucion_id,
        )
    except Exception:
        pass


def notificar_listo_para_acudir_sede(
    solicitud,
    *,
    sede,
    fecha: date,
    bloque_horario: str,
    instrucciones: str = "",
    es_reprogramacion: bool = False,
) -> None:
    """Correo 2: avisa al ciudadano que está listo para ir al lugar con Día, Fecha, Hora y Lugar."""
    email = getattr(solicitud.solicitante_perfil.user, "email", "")
    if not email:
        return

    dia_semana, fecha_legible = formatear_dia_y_fecha_es(fecha)
    lugar = formatear_lugar_sede(sede)
    inst = solicitud.tipo_tramite.institucion

    titulo = (
        "Tu cita presencial fue reprogramada"
        if es_reprogramacion
        else "Tu trámite está listo para acudir a la sede"
    )
    lineas = [
        f"Hola {solicitud.solicitante_perfil.nombre_mostrar},",
        "",
        f"Tu trámite «{solicitud.tipo_tramite.titulo}» ({inst.siglas}) ya cuenta con cita asignada para asistir presencialmente:",
        "",
        f"• Día: {dia_semana}",
        f"• Fecha: {fecha_legible}",
        f"• Hora: {bloque_horario}",
        f"• Lugar: {lugar}",
    ]
    if instrucciones.strip():
        lineas.extend(["", f"Instrucciones de {inst.siglas}: {instrucciones.strip()}"])
    lineas.extend(
        [
            "",
            "Recuerda llevar tu comprobante QR (disponible en Mi Panel) y tus documentos originales.",
        ]
    )

    try:
        enviar_notificacion(
            plantilla="cita_asignada",
            destinatario=email,
            titulo=titulo,
            cuerpo="\n".join(lineas),
            codigo_destacado=solicitud.codigo_expediente,
            expediente_codigo=solicitud.codigo_expediente,
            institucion_origen_id=inst.id,
        )
    except Exception:
        pass
