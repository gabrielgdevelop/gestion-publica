import httpx
from django.conf import settings
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.core.services.auditoria import registrar_auditoria
from apps.core.throttles import InteroperabilidadThrottle
from apps.instituciones.models import Institucion
from apps.interoperabilidad.services.cruce_estatal import (
    consultar_ente_individual,
    ejecutar_cruce_once_only_solicitud,
)
from apps.tramites.selectors.expediente_selectors import obtener_solicitud_por_id

ENTES_FEDERADOS_SCHEMAS = [
    ("SAIME", "saime"),
    ("SENIAT", "seniat"),
    ("SAREN", "saren"),
    ("INTT", "intt"),
    ("SUNAVI_CAT", "sunavi_catastro"),
    ("SAPI", "sapi"),
    ("RNC_MUN", "rnc"),
    ("MPPE_CDCE", "mppe_educacion"),
]


@api_view(["GET"])
@permission_classes([AllowAny])
def get_estado_entes(request: Request) -> Response:
    """Semáforo en vivo de conectividad hacia los 8 entes federados (y entes creados en vivo)."""
    base_url = getattr(settings, "GOV_INTEROP_BASE_URL", "http://gov-interop-ms:8090")
    bus_disponible = False
    chaos_map: dict[str, bool] = {}

    try:
        with httpx.Client(timeout=2.0) as client:
            resp = client.get(f"{base_url}/health")
            if resp.status_code == 200:
                data = resp.json()
                bus_disponible = data.get("status") == "ok"
                chaos_map = data.get("chaos") or {}
    except Exception:
        bus_disponible = False

    entes_estado: list[dict] = []
    vistos: set[str] = set()
    for siglas, schema in ENTES_FEDERADOS_SCHEMAS:
        vistos.add(siglas)
        offline = (not bus_disponible) or bool(chaos_map.get(schema, False))
        entes_estado.append(
            {
                "siglas": siglas,
                "estado": "CONTINGENCIA_OUTBOX" if offline else "ONLINE",
                "en_linea": not offline,
                "detalle": (
                    "Contingencia Outbox activa (eventos en cola segura)"
                    if offline
                    else "Conectado vía bus HMAC-SHA256"
                ),
            }
        )

    # Incluir instituciones adicionales creadas dinámicamente por Ministro Master (ej. MINIA)
    for extra in Institucion.objects.filter(activo=True).exclude(siglas__in=vistos).order_by("siglas"):
        entes_estado.append(
            {
                "siglas": extra.siglas,
                "estado": "ONLINE" if bus_disponible else "CONTINGENCIA_OUTBOX",
                "en_linea": bus_disponible,
                "detalle": "Ente dinámico en red TrámitesVE" if bus_disponible else "Contingencia Outbox activa",
            }
        )

    return Response(
        {
            "bus_disponible": bus_disponible,
            "entes": entes_estado,
        }
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([InteroperabilidadThrottle])
def post_consultar_ente(request: Request) -> Response:
    perfil = getattr(request.user, "perfil", None)
    if not perfil:
        return Response({"detail": "Perfil no encontrado."}, status=status.HTTP_404_NOT_FOUND)

    ente_siglas = str(request.data.get("ente_siglas", "")).strip()
    if not ente_siglas:
        return Response({"detail": "Debes indicar ente_siglas."}, status=status.HTTP_400_BAD_REQUEST)

    respuesta = consultar_ente_individual(ente_siglas, perfil)
    registrar_auditoria(
        request,
        "INTEROPERABILIDAD_CONSULTA_ENTE",
        "Institucion",
        entidad_id=respuesta["institucion"]["id"],
        detalle={
            "siglas": respuesta["institucion"]["siglas"],
            "verificado": respuesta["resultado"]["verificado"],
        },
    )
    return Response(respuesta)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([InteroperabilidadThrottle])
def post_cruzar_once_only_solicitud(request: Request, solicitud_id: str) -> Response:
    perfil = getattr(request.user, "perfil", None)
    solicitud = obtener_solicitud_por_id(solicitud_id)
    if not perfil or solicitud.solicitante_perfil_id != perfil.id:
        return Response({"detail": "No autorizado."}, status=status.HTTP_403_FORBIDDEN)

    resumen = ejecutar_cruce_once_only_solicitud(solicitud, perfil)
    registrar_auditoria(
        request,
        "INTEROPERABILIDAD_CRUCE_ONCE_ONLY",
        "SolicitudTramite",
        entidad_id=solicitud.id,
        detalle={
            "expediente": solicitud.codigo_expediente,
            "exonerados": resumen["exonerados_interoperabilidad"],
            "pendientes": resumen["pendientes_por_adjuntar"],
        },
    )
    return Response(resumen)
