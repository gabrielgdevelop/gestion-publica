from datetime import date
from decimal import Decimal
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.pagos.models import BancoSudeban, OrdenPago
from apps.pagos.services import DATOS_PAGO_ENTE_DEFAULT, crear_orden_pago, reportar_pago_movil
from apps.tramites.models import SolicitudTramite
from apps.tramites.services.autoevaluacion import obtener_tasa_bcv_activa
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

    monto_usd = Decimal(str(monto_usd_raw if monto_usd_raw is not None else sol.tipo_tramite.monto_base_usd))
    orden = crear_orden_pago(solicitud=sol, monto_usd=monto_usd)
    return Response(
        {
            "id": orden.id,
            "codigo_orden": orden.codigo_orden,
            "monto_usd": str(orden.monto_usd),
            "tasa_bcv_congelada": str(orden.tasa_bcv_congelada),
            "monto_bs": str(orden.monto_bs),
            "estado": orden.estado,
            "expira_en": orden.expira_en.isoformat(),
            "datos_destino_ente": orden.datos_destino_ente,
        },
        status=status.HTTP_201_CREATED,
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
    orden = OrdenPago.objects.filter(codigo_orden=codigo_orden).first()
    if not orden:
        return Response({"detail": "Orden no encontrada."}, status=status.HTTP_404_NOT_FOUND)
    return Response(
        {
            "id": orden.id,
            "codigo_orden": orden.codigo_orden,
            "monto_usd": str(orden.monto_usd),
            "tasa_bcv_congelada": str(orden.tasa_bcv_congelada),
            "monto_bs": str(orden.monto_bs),
            "estado": orden.estado,
            "intentos_fallidos": orden.intentos_fallidos,
            "expira_en": orden.expira_en.isoformat(),
            "datos_destino_ente": orden.datos_destino_ente,
        }
    )
