from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response

from apps.tramites.selectors.tramite_selectors import (
    listar_categorias_tramite,
    listar_estados_solicitud,
    listar_tramites_catalogo,
    obtener_tramite_por_slug,
)
from apps.tramites.serializers.tramite_serializers import (
    CategoriaTramiteSerializer,
    EstadoSolicitudSerializer,
    TramiteDetalleSerializer,
    TramiteResumenSerializer,
)
from apps.tramites.services.motor_reglas import evaluar_caso_tramite


@api_view(["GET"])
@permission_classes([AllowAny])
def get_categorias_tramite(request: Request) -> Response:
    return Response(CategoriaTramiteSerializer(listar_categorias_tramite(), many=True).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def get_estados_solicitud(request: Request) -> Response:
    return Response(EstadoSolicitudSerializer(listar_estados_solicitud(), many=True).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def get_catalogo_tramites(request: Request) -> Response:
    tramites = listar_tramites_catalogo(
        categoria=request.query_params.get("categoria", ""),
        busqueda=request.query_params.get("q", ""),
        tipo_entidad=request.query_params.get("tipo_entidad", ""),
        institucion_siglas=request.query_params.get("institucion", ""),
    )
    return Response(TramiteResumenSerializer(tramites, many=True).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def get_detalle_tramite(request: Request, slug: str) -> Response:
    tramite = obtener_tramite_por_slug(slug)
    return Response(TramiteDetalleSerializer(tramite).data)


@api_view(["POST"])
@permission_classes([AllowAny])
def post_evaluar_caso_exacto(request: Request, slug: str) -> Response:
    tramite = obtener_tramite_por_slug(slug)
    respuestas = request.data.get("respuestas", {})
    if not isinstance(respuestas, dict):
        respuestas = {}
    resultado = evaluar_caso_tramite(tramite, respuestas)
    return Response(resultado)
