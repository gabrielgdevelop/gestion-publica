from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.core.services.auditoria import registrar_auditoria
from apps.core.throttles import InteroperabilidadThrottle
from apps.interoperabilidad.services.cruce_estatal import (
    consultar_ente_individual,
    ejecutar_cruce_once_only_solicitud,
)
from apps.tramites.selectors.expediente_selectors import obtener_solicitud_por_id
from apps.tramites.selectors.inmueble_selectors import obtener_inmueble_de_perfil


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

    inmueble = None
    inmueble_id = request.data.get("inmueble_id")
    if inmueble_id:
        inmueble = obtener_inmueble_de_perfil(str(inmueble_id), perfil)

    respuesta = consultar_ente_individual(ente_siglas, perfil, inmueble=inmueble)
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
