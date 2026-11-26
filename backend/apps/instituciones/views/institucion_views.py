from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response

from apps.instituciones.selectors.institucion_selectors import (
    listar_instituciones,
    listar_sedes_por_institucion,
    listar_tipos_entidad,
)
from apps.instituciones.serializers.institucion_serializers import (
    InstitucionSerializer,
    SedeSerializer,
    TipoEntidadSerializer,
)


@api_view(["GET"])
@permission_classes([AllowAny])
def get_tipos_entidad(request: Request) -> Response:
    return Response(TipoEntidadSerializer(listar_tipos_entidad(), many=True).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def get_instituciones(request: Request) -> Response:
    tipo_entidad = request.query_params.get("tipo_entidad")
    solo_interoperables = request.query_params.get("interoperable", "").lower() == "true"
    instituciones = listar_instituciones(
        tipo_entidad_codigo=tipo_entidad,
        solo_interoperables=solo_interoperables,
    )
    return Response(InstitucionSerializer(instituciones, many=True).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def get_sedes_institucion(request: Request, institucion_id: str) -> Response:
    estado_id = request.query_params.get("estado_id")
    municipio_id = request.query_params.get("municipio_id")
    sedes = listar_sedes_por_institucion(
        institucion_id=institucion_id,
        estado_id=estado_id,
        municipio_id=municipio_id,
    )
    return Response(SedeSerializer(sedes, many=True).data)
