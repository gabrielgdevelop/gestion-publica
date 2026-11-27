from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.request import Request
from rest_framework.response import Response

from apps.core.permissions import (
    EsFuncionarioActivo,
    PuedeAprobarDocumentos,
    PuedeEmitirResolucion,
    PuedeVersionarTramites,
)
from apps.core.services.auditoria import registrar_auditoria
from apps.tramites.models import DocumentoSolicitud
from apps.tramites.selectors.expediente_selectors import (
    listar_solicitudes_backoffice,
    obtener_solicitud_por_id,
)
from apps.tramites.selectors.tramite_selectors import obtener_tramite_por_slug
from apps.tramites.serializers.expediente_serializers import (
    AgendarCitaSerializer,
    DocumentoSolicitudSerializer,
    RevisarDocumentoBackofficeSerializer,
    SolicitudTramiteSerializer,
    TransicionEstadoBackofficeSerializer,
)
from apps.tramites.serializers.tramite_serializers import TramiteDetalleSerializer
from apps.tramites.services.citas import (
    agendar_cita_taquilla,
    resolver_autorizacion_superior_cita,
)
from apps.tramites.services.revision_backoffice import (
    _verificar_alcance_institucional,
    cambiar_estado_expediente_backoffice,
    revisar_documento_backoffice,
)
from apps.tramites.services.versionado import versionar_tramite_backoffice
from apps.tramites.views.catalogo_views import invalidar_cache_catalogo


@api_view(["GET"])
@permission_classes([EsFuncionarioActivo])
def get_backoffice_solicitudes(request: Request) -> Response:
    solicitudes = listar_solicitudes_backoffice(
        request.user,
        estado_codigo=request.query_params.get("estado", ""),
        tipo_entidad_codigo=request.query_params.get("tipo_entidad", ""),
        institucion_siglas=request.query_params.get("institucion", ""),
        busqueda=request.query_params.get("q", ""),
    )
    return Response(SolicitudTramiteSerializer(solicitudes, many=True).data)


@api_view(["GET"])
@permission_classes([EsFuncionarioActivo])
def get_backoffice_detalle_solicitud(request: Request, solicitud_id: str) -> Response:
    solicitudes_visibles = listar_solicitudes_backoffice(request.user)
    solicitud = get_object_or_404(solicitudes_visibles, id=solicitud_id)
    return Response(SolicitudTramiteSerializer(solicitud).data)


@api_view(["PATCH"])
@permission_classes([PuedeAprobarDocumentos])
def patch_backoffice_revisar_documento(request: Request, documento_id: str) -> Response:
    documento = get_object_or_404(
        DocumentoSolicitud.objects.select_related(
            "solicitud__tipo_tramite__institucion",
            "solicitud__estado_actual",
            "requisito",
            "estado",
        ),
        id=documento_id,
    )
    serializer = RevisarDocumentoBackofficeSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    actualizado = revisar_documento_backoffice(
        request.user,
        documento,
        estado_codigo=data["estado_codigo"],
        observacion=data.get("observacion", ""),
    )
    registrar_auditoria(
        request,
        "BACKOFFICE_REVISION_DOCUMENTO",
        "DocumentoSolicitud",
        entidad_id=actualizado.id,
        detalle={
            "expediente": actualizado.solicitud.codigo_expediente,
            "estado_nuevo": actualizado.estado.codigo,
        },
    )
    return Response(DocumentoSolicitudSerializer(actualizado).data)


@api_view(["POST"])
@permission_classes([EsFuncionarioActivo])
def post_backoffice_cambiar_estado(request: Request, solicitud_id: str) -> Response:
    solicitud = obtener_solicitud_por_id(solicitud_id)
    serializer = TransicionEstadoBackofficeSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    estado_objetivo = data["estado_codigo"].strip().upper()
    if estado_objetivo in ("APROBADO", "APROBADA", "RECHAZADA", "RECHAZADO", "FINALIZADA", "FINALIZADO"):
        perm = PuedeEmitirResolucion()
        if not perm.has_permission(request, None):
            return Response({"detail": perm.message}, status=status.HTTP_403_FORBIDDEN)

    actualizada = cambiar_estado_expediente_backoffice(
        request.user,
        solicitud,
        estado_codigo=estado_objetivo,
        observacion=data.get("observacion", ""),
    )
    solicitud_refrescada = obtener_solicitud_por_id(str(actualizada.id))

    registrar_auditoria(
        request,
        "BACKOFFICE_CAMBIO_ESTADO_EXPEDIENTE",
        "SolicitudTramite",
        entidad_id=solicitud_refrescada.id,
        detalle={
            "expediente": solicitud_refrescada.codigo_expediente,
            "estado_nuevo": solicitud_refrescada.estado_actual.codigo,
        },
    )
    return Response(SolicitudTramiteSerializer(solicitud_refrescada).data)


@api_view(["POST"])
@permission_classes([EsFuncionarioActivo])
def post_backoffice_agendar_cita(request: Request, solicitud_id: str) -> Response:
    """El funcionario asigna o reprograma la cita presencial del ciudadano en sede."""
    solicitud = obtener_solicitud_por_id(solicitud_id)
    actor_perfil = _verificar_alcance_institucional(
        request.user, solicitud.tipo_tramite.institucion
    )

    serializer = AgendarCitaSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    agendar_cita_taquilla(
        solicitud=solicitud,
        sede_id=data["sede_id"],
        fecha_cita=data["fecha"],
        bloque_horario=data["bloque_horario"],
        actor_perfil=actor_perfil,
        observacion_extra=str(request.data.get("observacion", "")).strip(),
    )
    solicitud_refrescada = obtener_solicitud_por_id(str(solicitud.id))
    registrar_auditoria(
        request,
        "BACKOFFICE_CITA_ASIGNADA",
        "SolicitudTramite",
        entidad_id=solicitud_refrescada.id,
        detalle={
            "expediente": solicitud_refrescada.codigo_expediente,
            "sede_id": str(data["sede_id"]),
            "fecha": data["fecha"].isoformat(),
            "bloque_horario": data["bloque_horario"],
        },
    )
    return Response(SolicitudTramiteSerializer(solicitud_refrescada).data)


@api_view(["POST"])
@permission_classes([EsFuncionarioActivo])
def post_backoffice_autorizar_cita_superior(request: Request, solicitud_id: str) -> Response:
    """Superior (Jefe de Sede / Presidente) autoriza o corrige una cita propuesta > 1 año."""
    from datetime import date as date_cls

    solicitud = obtener_solicitud_por_id(solicitud_id)
    superior_perfil = _verificar_alcance_institucional(
        request.user, solicitud.tipo_tramite.institucion
    )

    aprobar = bool(request.data.get("aprobar", False))
    nueva_fecha_raw = str(request.data.get("nueva_fecha") or "").strip()
    nueva_fecha = None
    if nueva_fecha_raw:
        try:
            nueva_fecha = date_cls.fromisoformat(nueva_fecha_raw)
        except ValueError:
            return Response(
                {"detail": "Formato de nueva_fecha inválido (usa YYYY-MM-DD)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

    cita = resolver_autorizacion_superior_cita(
        solicitud=solicitud,
        superior_perfil=superior_perfil,
        aprobar=aprobar,
        nueva_fecha=nueva_fecha,
        nuevo_bloque_horario=str(request.data.get("nuevo_bloque_horario") or "").strip(),
        observacion=str(request.data.get("observacion") or "").strip(),
    )
    solicitud_refrescada = obtener_solicitud_por_id(str(solicitud.id))
    registrar_auditoria(
        request,
        "BACKOFFICE_CITA_SUPERIOR_RESUELTA",
        "SolicitudTramite",
        entidad_id=solicitud_refrescada.id,
        detalle={
            "expediente": solicitud_refrescada.codigo_expediente,
            "aprobar": aprobar,
            "fecha_final": cita.fecha.isoformat(),
        },
    )
    return Response(SolicitudTramiteSerializer(solicitud_refrescada).data)


@api_view(["PATCH"])
@permission_classes([PuedeVersionarTramites])
def patch_backoffice_versionar_tramite(request: Request, slug: str) -> Response:
    tramite = obtener_tramite_por_slug(slug)
    actualizado = versionar_tramite_backoffice(tramite, request.data, user=request.user)
    invalidar_cache_catalogo()
    registrar_auditoria(
        request,
        "BACKOFFICE_VERSION_TRAMITE",
        "TipoTramite",
        entidad_id=actualizado.id,
        detalle={"nueva_version": actualizado.version},
    )
    return Response(TramiteDetalleSerializer(actualizado).data)
