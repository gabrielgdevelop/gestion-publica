from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.core.services.auditoria import registrar_auditoria
from apps.tramites.selectors.inmueble_selectors import listar_inmuebles_perfil
from apps.tramites.serializers.inmueble_serializers import (
    CrearInmuebleSerializer,
    InmuebleSerializer,
)
from apps.tramites.services.inmuebles import registrar_inmueble


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def inmuebles_usuario_view(request: Request) -> Response:
    perfil = getattr(request.user, "perfil", None)
    if not perfil:
        return Response({"detail": "Perfil no encontrado."}, status=status.HTTP_404_NOT_FOUND)

    if request.method == "GET":
        inmuebles = listar_inmuebles_perfil(perfil)
        return Response(InmuebleSerializer(inmuebles, many=True).data)

    serializer = CrearInmuebleSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    inmueble = registrar_inmueble(perfil, serializer.validated_data)

    registrar_auditoria(
        request,
        "INMUEBLE_REGISTRADO",
        "Inmueble",
        entidad_id=inmueble.id,
        detalle={"ficha_catastral": inmueble.ficha_catastral or ""},
    )
    return Response(InmuebleSerializer(inmueble).data, status=status.HTTP_201_CREATED)
