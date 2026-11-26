import hashlib

from django.core.cache import cache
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

CATALOGO_CACHE_VERSION_KEY = "catalogo:version"


def _catalogo_version() -> int:
    ver = cache.get(CATALOGO_CACHE_VERSION_KEY)
    if ver is None:
        cache.set(CATALOGO_CACHE_VERSION_KEY, 1, timeout=None)
        return 1
    return int(ver)


def invalidar_cache_catalogo() -> None:
    """Invalida en O(1) las entradas cacheadas del catálogo en Redis al versionar un trámite."""
    try:
        cache.incr(CATALOGO_CACHE_VERSION_KEY)
    except ValueError:
        cache.set(CATALOGO_CACHE_VERSION_KEY, _catalogo_version() + 1, timeout=None)


@api_view(["GET"])
@permission_classes([AllowAny])
def get_categorias_tramite(request: Request) -> Response:
    key = f"catalogo:v{_catalogo_version()}:categorias"
    cached = cache.get(key)
    if cached is not None:
        return Response(cached)
    data = CategoriaTramiteSerializer(listar_categorias_tramite(), many=True).data
    cache.set(key, data, timeout=300)
    return Response(data)


@api_view(["GET"])
@permission_classes([AllowAny])
def get_estados_solicitud(request: Request) -> Response:
    key = f"catalogo:v{_catalogo_version()}:estados"
    cached = cache.get(key)
    if cached is not None:
        return Response(cached)
    data = EstadoSolicitudSerializer(listar_estados_solicitud(), many=True).data
    cache.set(key, data, timeout=300)
    return Response(data)


@api_view(["GET"])
@permission_classes([AllowAny])
def get_catalogo_tramites(request: Request) -> Response:
    categoria = request.query_params.get("categoria", "")
    busqueda = request.query_params.get("q", "")
    tipo_entidad = request.query_params.get("tipo_entidad", "")
    institucion = request.query_params.get("institucion", "")

    huella = hashlib.md5(
        f"{categoria}|{busqueda}|{tipo_entidad}|{institucion}".encode("utf-8")
    ).hexdigest()[:12]
    key = f"catalogo:v{_catalogo_version()}:list:{huella}"
    cached = cache.get(key)
    if cached is not None:
        return Response(cached)

    tramites = listar_tramites_catalogo(
        categoria=categoria,
        busqueda=busqueda,
        tipo_entidad=tipo_entidad,
        institucion_siglas=institucion,
    )
    data = TramiteResumenSerializer(tramites, many=True).data
    cache.set(key, data, timeout=120)
    return Response(data)


@api_view(["GET"])
@permission_classes([AllowAny])
def get_detalle_tramite(request: Request, slug: str) -> Response:
    key = f"catalogo:v{_catalogo_version()}:detalle:{slug}"
    cached = cache.get(key)
    if cached is not None:
        return Response(cached)
    tramite = obtener_tramite_por_slug(slug)
    data = TramiteDetalleSerializer(tramite).data
    cache.set(key, data, timeout=120)
    return Response(data)


@api_view(["POST"])
@permission_classes([AllowAny])
def post_evaluar_caso_exacto(request: Request, slug: str) -> Response:
    tramite = obtener_tramite_por_slug(slug)
    respuestas = request.data.get("respuestas", {})
    if not isinstance(respuestas, dict):
        respuestas = {}
    resultado = evaluar_caso_tramite(tramite, respuestas)
    return Response(resultado)
