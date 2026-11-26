from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser
from rest_framework.request import Request
from rest_framework.response import Response

from apps.core.services.auditoria import registrar_auditoria
from apps.tramites.selectors.tramite_selectors import obtener_tramite_por_slug
from apps.tramites.serializers.tramite_serializers import TramiteDetalleSerializer
from apps.tramites.services.versionado import versionar_tramite_backoffice


@api_view(["PATCH"])
@permission_classes([IsAdminUser])
def patch_backoffice_versionar_tramite(request: Request, slug: str) -> Response:
    tramite = obtener_tramite_por_slug(slug)
    actualizado = versionar_tramite_backoffice(tramite, request.data)
    registrar_auditoria(
        request,
        "BACKOFFICE_VERSION_TRAMITE",
        "TipoTramite",
        entidad_id=actualizado.id,
        detalle={"nueva_version": actualizado.version},
    )
    return Response(TramiteDetalleSerializer(actualizado).data)