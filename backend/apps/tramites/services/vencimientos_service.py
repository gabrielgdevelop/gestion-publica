"""Servicio proactivo de alertas de vencimiento documental (30 días de anticipación).

Responsabilidades:
- Clasificar la vigencia de cada documento resguardado en la Bóveda Digital Ciudadana
  (`SIN_VENCIMIENTO`, `VIGENTE`, `POR_VENCER` <= 30 días, `VENCIDO`).
- Despachar correos de aviso con idempotencia estricta (`SELECT FOR UPDATE SKIP LOCKED`
  + bandera `notificado_por_vencer=True`) para garantizar cero envíos duplicados incluso
  bajo múltiples nodos API o ejecuciones concurrentes del comando/worker.
- Exponer alertas accionables en español claro (con enlace directo al trámite de renovación).
"""

from datetime import date, timedelta

from django.db import transaction
from django.utils import timezone

from apps.core.services.notification_dispatcher import enviar_notificacion
from apps.tramites.models import ActivoJuridicoBoveda
from apps.tramites.services.notificaciones_tramite import formatear_dia_y_fecha_es
from apps.users.models import Perfil

DIAS_ANTICIPACION_VENCIMIENTO = 30

TRAMITE_RENOVACION_POR_RECAUDO: dict[str, str] = {
    "CEDULA_IDENTIDAD": "renovacion-cedula-identidad",
    "RIF_VIGENTE": "recuperacion-actualizacion-rif",
    "CERTIFICADO_MEDICO": "licencia-conducir-3er-grado",
    "PARTIDA_NACIMIENTO": "partida-nacimiento-certificada-saren",
    "TITULO_UNIVERSITARIO": "protocolizacion-titulo-universitario",
    "NOTAS_CERTIFICADAS": "copia-certificada-titulo-cdce",
    "ACTA_CONSTITUTIVA": "constitucion-empresa-mercantil",
    "DOCUMENTO_PROPIEDAD": "solvencia-catastro-municipal",
    "LOGO_MARCA": "registro-marca-comercial",
    "DENUNCIA_CICPC": "anulacion-pasaporte-saime",
}


def obtener_slug_renovacion(tipo_recaudo_codigo: str) -> str | None:
    return TRAMITE_RENOVACION_POR_RECAUDO.get((tipo_recaudo_codigo or "").upper())


def clasificar_estado_vencimiento(
    fecha_vencimiento: date | None,
    *,
    hoy: date | None = None,
    dias_anticipacion: int = DIAS_ANTICIPACION_VENCIMIENTO,
) -> dict:
    """Evalúa un documento según su fecha de vencimiento con ventana por defecto de 30 días."""
    hoy_ref = hoy or timezone.localdate()

    if not fecha_vencimiento:
        return {
            "estado_vigencia": "SIN_VENCIMIENTO",
            "dias_restantes": None,
            "requiere_alerta": False,
            "nivel_alerta": "none",
            "mensaje_alerta": "",
        }

    dias_restantes = (fecha_vencimiento - hoy_ref).days
    _, fecha_legible = formatear_dia_y_fecha_es(fecha_vencimiento)

    if dias_restantes < 0:
        dias_pasados = abs(dias_restantes)
        sufijo = "día" if dias_pasados == 1 else "días"
        return {
            "estado_vigencia": "VENCIDO",
            "dias_restantes": dias_restantes,
            "requiere_alerta": True,
            "nivel_alerta": "expired",
            "mensaje_alerta": (
                f"Este documento venció el {fecha_legible} (hace {dias_pasados} {sufijo}). "
                "Debes renovarlo para volver a utilizarlo en nuevos trámites."
            ),
        }

    if dias_restantes <= dias_anticipacion:
        if dias_restantes == 0:
            mensaje = (
                f"Este documento vence hoy ({fecha_legible}). "
                "Te recomendamos iniciar su renovación cuanto antes."
            )
            nivel = "urgent"
        elif dias_restantes == 1:
            mensaje = (
                f"Este documento vence mañana ({fecha_legible}). "
                "Inicia su renovación para evitar contratiempos."
            )
            nivel = "urgent"
        else:
            mensaje = (
                f"Este documento vence en {dias_restantes} días ({fecha_legible}). "
                "Inicia su renovación con tiempo."
            )
            nivel = "urgent" if dias_restantes <= 7 else "warning"

        return {
            "estado_vigencia": "POR_VENCER",
            "dias_restantes": dias_restantes,
            "requiere_alerta": True,
            "nivel_alerta": nivel,
            "mensaje_alerta": mensaje,
        }

    return {
        "estado_vigencia": "VIGENTE",
        "dias_restantes": dias_restantes,
        "requiere_alerta": False,
        "nivel_alerta": "none",
        "mensaje_alerta": "",
    }


def despachar_alertas_vencimiento(
    *,
    perfil: Perfil | None = None,
    dias_anticipacion: int = DIAS_ANTICIPACION_VENCIMIENTO,
) -> dict:
    """Envía avisos por correo para documentos que vencen en <= `dias_anticipacion` días o ya vencieron.

    Usa bloqueo de fila `SELECT FOR UPDATE SKIP LOCKED` para evitar correos duplicados
    entre réplicas API o ejecuciones simultáneas.
    """
    hoy = timezone.localdate()
    limite = hoy + timedelta(days=dias_anticipacion)
    enviados = 0
    evaluados = 0
    ids_notificados: list[int] = []

    with transaction.atomic():
        qs = (
            ActivoJuridicoBoveda.objects.select_for_update(skip_locked=True)
            .select_related("perfil__user", "tipo_recaudo")
            .prefetch_related("institucion_emisora")
            .filter(
                vigente=True,
                notificado_por_vencer=False,
                fecha_vencimiento__isnull=False,
                fecha_vencimiento__lte=limite,
            )
            .order_by("fecha_vencimiento", "id")
        )
        if perfil is not None:
            qs = qs.filter(perfil=perfil)

        for act in qs:
            evaluados += 1
            email = getattr(act.perfil.user, "email", "")
            if not email:
                continue

            info = clasificar_estado_vencimiento(
                act.fecha_vencimiento, hoy=hoy, dias_anticipacion=dias_anticipacion
            )
            dia_semana, fecha_legible = formatear_dia_y_fecha_es(act.fecha_vencimiento)
            ente_nombre = (
                f"{act.institucion_emisora.nombre} ({act.institucion_emisora.siglas})"
                if act.institucion_emisora
                else "la institución emisora"
            )

            if info["estado_vigencia"] == "VENCIDO":
                titulo = f"Tu documento «{act.tipo_recaudo.nombre}» se encuentra vencido"
                resumen_tiempo = f"venció el {dia_semana} {fecha_legible}"
            elif info["dias_restantes"] == 0:
                titulo = f"Tu documento «{act.tipo_recaudo.nombre}» vence hoy"
                resumen_tiempo = f"vence hoy, {dia_semana} {fecha_legible}"
            elif info["dias_restantes"] == 1:
                titulo = f"Tu documento «{act.tipo_recaudo.nombre}» vence mañana"
                resumen_tiempo = f"vence mañana, {dia_semana} {fecha_legible}"
            else:
                titulo = f"Tu documento «{act.tipo_recaudo.nombre}» vence en {info['dias_restantes']} días"
                resumen_tiempo = (
                    f"vence en {info['dias_restantes']} días ({dia_semana} {fecha_legible})"
                )

            cuerpo = (
                f"Hola {act.perfil.nombre_mostrar},\n\n"
                f"Te informamos con anticipación que tu documento «{act.tipo_recaudo.nombre}» "
                f"resguardado en tu Bóveda Digital ({ente_nombre}) {resumen_tiempo}.\n\n"
                "Ingresa a tu cuenta en TrámitesVE (sección Mi Bóveda Digital) para iniciar su renovación "
                "a tiempo y mantener tus documentos vigentes para futuros trámites."
            )

            enviar_notificacion(
                plantilla="vencimiento_documento_boveda",
                destinatario=email,
                titulo=titulo,
                cuerpo=cuerpo,
                codigo_destacado=act.fecha_vencimiento.strftime("%d/%m/%Y"),
                institucion_origen_id=act.institucion_emisora_id,
            )
            act.notificado_por_vencer = True
            act.save(update_fields=["notificado_por_vencer", "actualizado_en"])
            enviados += 1
            ids_notificados.append(act.id)

    return {
        "evaluados": evaluados,
        "enviados": enviados,
        "ids_notificados": ids_notificados,
        "dias_anticipacion": dias_anticipacion,
    }


def serializar_activo_boveda(
    act: ActivoJuridicoBoveda,
    *,
    hoy: date | None = None,
    dias_anticipacion: int = DIAS_ANTICIPACION_VENCIMIENTO,
) -> dict:
    info = clasificar_estado_vencimiento(
        act.fecha_vencimiento, hoy=hoy, dias_anticipacion=dias_anticipacion
    )
    return {
        "id": act.id,
        "documento_uuid": str(act.documento_uuid),
        "tipo_recaudo__codigo": act.tipo_recaudo.codigo,
        "tipo_recaudo__nombre": act.tipo_recaudo.nombre,
        "institucion_emisora__siglas": act.institucion_emisora.siglas if act.institucion_emisora else None,
        "nombre_original": act.nombre_original,
        "sha256_hash": act.sha256_hash,
        "fecha_emision": act.fecha_emision.isoformat() if act.fecha_emision else None,
        "fecha_vencimiento": act.fecha_vencimiento.isoformat() if act.fecha_vencimiento else None,
        "notificado_por_vencer": act.notificado_por_vencer,
        "tramite_renovacion_slug": obtener_slug_renovacion(act.tipo_recaudo.codigo),
        **info,
    }


def obtener_alertas_vencimiento_perfil(
    perfil: Perfil | None,
    *,
    despachar_correos: bool = True,
    dias_anticipacion: int = DIAS_ANTICIPACION_VENCIMIENTO,
) -> dict:
    """Devuelve las alertas de documentos vencidos o por vencer en <= 30 días para un ciudadano."""
    if not perfil:
        return {
            "dias_anticipacion": dias_anticipacion,
            "total_alertas": 0,
            "por_vencer_count": 0,
            "vencidos_count": 0,
            "correos_despachados_ahora": 0,
            "alertas": [],
        }

    despacho = {"enviados": 0}
    if despachar_correos:
        despacho = despachar_alertas_vencimiento(
            perfil=perfil, dias_anticipacion=dias_anticipacion
        )

    hoy = timezone.localdate()
    limite = hoy + timedelta(days=dias_anticipacion)
    activos = (
        ActivoJuridicoBoveda.objects.select_related("tipo_recaudo", "institucion_emisora")
        .filter(
            perfil=perfil,
            vigente=True,
            fecha_vencimiento__isnull=False,
            fecha_vencimiento__lte=limite,
        )
        .order_by("fecha_vencimiento", "id")
    )

    alertas: list[dict] = []
    por_vencer_count = 0
    vencidos_count = 0

    for act in activos:
        item = serializar_activo_boveda(act, hoy=hoy, dias_anticipacion=dias_anticipacion)
        if not item["requiere_alerta"]:
            continue
        if item["estado_vigencia"] == "VENCIDO":
            vencidos_count += 1
        elif item["estado_vigencia"] == "POR_VENCER":
            por_vencer_count += 1
        alertas.append(item)

    return {
        "dias_anticipacion": dias_anticipacion,
        "total_alertas": len(alertas),
        "por_vencer_count": por_vencer_count,
        "vencidos_count": vencidos_count,
        "correos_despachados_ahora": despacho["enviados"],
        "alertas": alertas,
    }
