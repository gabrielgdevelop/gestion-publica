from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response

from apps.users.selectors.ubicacion_selectors import (
    listar_estados,
    listar_municipios_por_estado,
    listar_parroquias_por_municipio,
)
from apps.users.serializers.ubicacion_serializers import (
    EstadoSerializer,
    MunicipioSerializer,
    ParroquiaSerializer,
)


@api_view(["GET"])
@permission_classes([AllowAny])
def get_estados(request: Request) -> Response:
    return Response(EstadoSerializer(listar_estados(), many=True).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def get_municipios(request: Request, estado_id: str) -> Response:
    return Response(MunicipioSerializer(listar_municipios_por_estado(estado_id), many=True).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def get_parroquias(request: Request, municipio_id: str) -> Response:
    return Response(ParroquiaSerializer(listar_parroquias_por_municipio(municipio_id), many=True).data)