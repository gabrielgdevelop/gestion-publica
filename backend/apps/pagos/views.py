from datetime import date
from decimal import Decimal
import mimetypes
from django.http import FileResponse
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.pagos.models import BancoSudeban, OrdenPago, ReportePagoMovil
from apps.pagos.services import (
    DATOS_PAGO_ENTE_DEFAULT,
    crear_orden_pago,
    reportar_pago_movil,
    verificar_pago_movil_backoffice,
)
from apps.tramites.models import SolicitudTramite
from apps.tramites.services.autoevaluacion import obtener_tasa_bcv_activa
from apps.users.models import AsignacionFuncionario
from apps.users.selectors.usuario_selectors import obtener_perfil_por_user


@api_view(["GET"])
@permission_classes([AllowAny])
def get_bancos_sudeban(request: Request) -> Response:
    bancos = list(BancoSudeban.objects.filter(activo=True).values("codigo", "nombre"))
    return Response(
        {
            "tasa_bcv_oficial": str(obtener_tasa_bcv_activa()),
            "datos_pago_movil": DATOS_PAGO_ENTE_DEFAULT,
            "total_bancos": len(bancos),
            "bancos": bancos,
        }
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def post_crear_orden_pago(request: Request) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    solicitud_id = request.data.get("solicitud_id")
    monto_usd_raw = request.data.get("monto_usd")
    if not solicitud_id:
        return Response({"detail": "solicitud_id es requerido."}, status=status.HTTP_400_BAD_REQUEST)

    sol = SolicitudTramite.objects.select_related("tipo_tramite__institucion").filter(
        id=solicitud_id, solicitante_perfil=perfil
    ).first()
    if not sol:
        return Response({"detail": "Expediente no encontrado."}, status=status.HTTP_404_NOT_FOUND)

    from apps.tramites.services.autoevaluacion import autoevaluar_tramite

    # Seguridad financiera (anti-price-tampering): nunca confiar en monto_usd enviado por el cliente.
    # El arancel se calcula estrictamente en el servidor según catálogo y reglas normativas.
    _, eval_payload = autoevaluar_tramite(
        tramite=sol.tipo_tramite,
        respuestas=sol.respuestas_reglas or {},
        perfil=perfil,
    )
    if eval_payload.get("total_usd") is not None:
        monto_usd = Decimal(str(eval_payload["total_usd"]))
    else:
        monto_usd = Decimal(str(sol.tipo_tramite.monto_base_usd))
    existente = (
        OrdenPago.objects.select_related("estado")
        .filter(
            solicitud=sol,
            estado__codigo__in=[
                OrdenPago.EstadoOrden.PENDIENTE,
                OrdenPago.EstadoOrden.REPORTADA,
                OrdenPago.EstadoOrden.CONCILIADA,
            ],
        )
        .order_by("-creado_en")
        .first()
    )
    if existente and (
        existente.estado.codigo in (OrdenPago.EstadoOrden.REPORTADA, OrdenPago.EstadoOrden.CONCILIADA)
        or (existente.expira_en > timezone.now() and existente.monto_usd == monto_usd)
    ):
        orden = existente
        codigo_http = status.HTTP_200_OK
    else:
        orden = crear_orden_pago(solicitud=sol, monto_usd=monto_usd)
        codigo_http = status.HTTP_201_CREATED

    return Response(
        {
            "id": orden.id,
            "codigo_orden": orden.codigo_orden,
            "monto_usd": str(orden.monto_usd),
            "tasa_bcv_congelada": str(orden.tasa_bcv_congelada),
            "monto_bs": str(orden.monto_bs),
            "estado": orden.estado.codigo,
            "expira_en": orden.expira_en.isoformat(),
            "datos_destino_ente": orden.datos_destino_ente,
        },
        status=codigo_http,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def post_reportar_pago_movil(request: Request, codigo_orden: str) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    required = [
        "banco_emisor_codigo",
        "telefono_emisor",
        "cedula_titular",
        "numero_referencia",
        "fecha_pago",
        "monto_reportado_bs",
    ]
    missing = [f for f in required if not request.data.get(f)]
    if missing:
        return Response(
            {"detail": f"Faltan campos obligatorios de Pago Móvil: {', '.join(missing)}"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        fecha_pago = date.fromisoformat(str(request.data["fecha_pago"]))
        monto_bs = Decimal(str(request.data["monto_reportado_bs"]))
    except Exception:
        return Response(
            {"detail": "Formato inválido en fecha_pago (YYYY-MM-DD) o monto_reportado_bs."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    captura = request.FILES.get("captura_comprobante") or request.FILES.get("captura")

    http_code, payload = reportar_pago_movil(
        codigo_orden=codigo_orden,
        banco_emisor_codigo=str(request.data["banco_emisor_codigo"]).strip(),
        telefono_emisor=str(request.data["telefono_emisor"]).strip(),
        cedula_titular=str(request.data["cedula_titular"]).strip(),
        numero_referencia=str(request.data["numero_referencia"]).strip(),
        fecha_pago=fecha_pago,
        monto_reportado_bs=monto_bs,
        actor_perfil=perfil,
        captura_archivo=captura,
    )
    return Response(payload, status=http_code)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_detalle_orden_pago(request: Request, codigo_orden: str) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    orden = (
        OrdenPago.objects.select_related("estado", "solicitud__tipo_tramite")
        .filter(codigo_orden=codigo_orden)
        .first()
    )
    if not orden:
        return Response({"detail": "Orden no encontrada."}, status=status.HTTP_404_NOT_FOUND)

    es_dueno = bool(perfil and orden.solicitud.solicitante_perfil_id == perfil.id)
    es_func_ente = bool(
        request.user.is_superuser
        or (
            perfil
            and AsignacionFuncionario.objects.filter(
                perfil=perfil,
                institucion_id=orden.solicitud.tipo_tramite.institucion_id,
                activo=True,
            ).exists()
        )
    )
    if not (es_dueno or es_func_ente):
        return Response(
            {"detail": "No tienes permisos para consultar esta orden de pago."},
            status=status.HTTP_403_FORBIDDEN,
        )

    return Response(
        {
            "id": orden.id,
            "codigo_orden": orden.codigo_orden,
            "monto_usd": str(orden.monto_usd),
            "tasa_bcv_congelada": str(orden.tasa_bcv_congelada),
            "monto_bs": str(orden.monto_bs),
            "estado": orden.estado.codigo,
            "intentos_fallidos": orden.intentos_fallidos,
            "expira_en": orden.expira_en.isoformat(),
            "datos_destino_ente": orden.datos_destino_ente,
        }
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_captura_pago_movil(request: Request, reporte_id: int):
    perfil = obtener_perfil_por_user(request.user)
    reporte = (
        ReportePagoMovil.objects.select_related("orden_pago__solicitud__tipo_tramite__institucion")
        .filter(id=reporte_id)
        .first()
    )
    if not reporte or not reporte.captura_comprobante:
        return Response({"detail": "Captura de pago no encontrada."}, status=status.HTTP_404_NOT_FOUND)

    sol = reporte.orden_pago.solicitud
    es_dueno = sol.solicitante_perfil_id == perfil.id
    es_func = AsignacionFuncionario.objects.filter(perfil=perfil, activo=True).exists()
    if not (es_dueno or es_func):
        return Response({"detail": "No autorizado para ver esta captura."}, status=status.HTTP_403_FORBIDDEN)

    mime, _ = mimetypes.guess_type(reporte.captura_comprobante.name)
    return FileResponse(
        reporte.captura_comprobante.open("rb"),
        content_type=mime or "image/png",
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def post_verificar_pago_movil(request: Request, codigo_orden: str) -> Response:
    """Validación o rechazo manual de Pago Móvil por funcionario de la institución."""
    perfil = obtener_perfil_por_user(request.user)
    if not perfil:
        return Response({"detail": "Perfil no encontrado."}, status=status.HTTP_403_FORBIDDEN)

    orden = (
        OrdenPago.objects.select_related("solicitud__tipo_tramite__institucion")
        .filter(codigo_orden=codigo_orden)
        .first()
    )
    if not orden:
        return Response({"detail": "Orden de pago no encontrada."}, status=status.HTTP_404_NOT_FOUND)

    inst_id = orden.solicitud.tipo_tramite.institucion_id
    es_admin_global = request.user.is_superuser or AsignacionFuncionario.objects.filter(
        perfil=perfil, activo=True, rol__codigo="ADMIN_GLOBAL"
    ).exists()
    es_func_ente = AsignacionFuncionario.objects.filter(
        perfil=perfil, activo=True, institucion_id=inst_id
    ).exists()
    if not (es_admin_global or es_func_ente):
        return Response(
            {"detail": "No tienes permisos institucionales para verificar pagos de este ente."},
            status=status.HTTP_403_FORBIDDEN,
        )

    aprobar = bool(request.data.get("aprobar", True))
    observacion = str(request.data.get("observacion", "")).strip()
    if not aprobar and not observacion:
        return Response(
            {"detail": "Debes indicar el motivo al rechazar el comprobante de Pago Móvil."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    http_code, payload = verificar_pago_movil_backoffice(
        codigo_orden=codigo_orden,
        aprobar=aprobar,
        observacion=observacion,
        actor_perfil=perfil,
    )
    return Response(payload, status=http_code)
