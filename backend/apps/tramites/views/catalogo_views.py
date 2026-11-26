from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.tramites.selectors.tramite_selectors import (
    listar_tramites_catalogo,
    obtener_tramite_por_slug,
)
from apps.tramites.serializers.tramite_serializers import (
    TramiteDetalleSerializer,
    TramiteResumenSerializer,
)
from apps.tramites.services.motor_reglas import evaluar_requisitos_aplicables


@api_view(["GET"])
@permission_classes([AllowAny])
def get_catalogo_tramites(request: Request) -> Response:
    categoria = request.query_params.get("categoria", "")
    busqueda = request.query_params.get("q", "")
    tramites = listar_tramites_catalogo(categoria=categoria, busqueda=busqueda)
    return Response(TramiteResumenSerializer(tramites, many=True).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def get_detalle_tramite(request: Request, slug: str) -> Response:
    tramite = obtener_tramite_por_slug(slug)
    return Response(TramiteDetalleSerializer(tramite).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def post_evaluar_caso_exacto(request: Request, slug: str) -> Response:
    tramite = obtener_tramite_por_slug(slug)
    respuestas = request.data.get("respuestas", {})
    requisitos = evaluar_requisitos_aplicables(tramite, respuestas)
    return Response({"tramite_slug": slug, "version": tramite.version, "requisitos": requisitos})