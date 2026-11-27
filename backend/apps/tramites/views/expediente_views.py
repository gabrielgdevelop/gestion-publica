import uuid

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.core.services.auditoria import registrar_auditoria
from apps.tramites.selectors.expediente_selectors import (
    listar_solicitudes_ciudadano,
    obtener_solicitud_por_codigo_o_qr,
    obtener_solicitud_por_id,
)
from apps.tramites.selectors.tramite_selectors import obtener_tramite_por_slug
from apps.tramites.serializers.expediente_serializers import (
    AgendarCitaSerializer,
    CitaTaquillaSerializer,
    CrearSolicitudSerializer,
    SolicitudTramiteSerializer,
)
from apps.tramites.services.autoevaluacion import autoevaluar_tramite
from apps.tramites.services.citas import agendar_cita_taquilla
from apps.tramites.services.expedientes import crear_solicitud_tramite


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_mis_solicitudes(request: Request) -> Response:
    perfil = getattr(request.user, "perfil", None)
    if not perfil:
        return Response([], status=status.HTTP_200_OK)
    solicitudes = listar_solicitudes_ciudadano(perfil)
    return Response(SolicitudTramiteSerializer(solicitudes, many=True).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def post_crear_solicitud(request: Request, slug: str) -> Response:
    perfil = getattr(request.user, "perfil", None)
    if not perfil:
        return Response({"detail": "Perfil no encontrado."}, status=status.HTTP_404_NOT_FOUND)

    tramite = obtener_tramite_por_slug(slug)
    serializer = CrearSolicitudSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    http_eval, eval_payload = autoevaluar_tramite(
        tramite=tramite,
        respuestas=data.get("respuestas_reglas", {}),
        perfil=perfil,
    )
    if http_eval in (403, 409) or eval_payload.get("bloqueado"):
        return Response(eval_payload, status=http_eval)

    solicitud = crear_solicitud_tramite(
        perfil,
        tramite,
        respuestas_reglas=data.get("respuestas_reglas", {}),
        sede_asignada_id=str(data["sede_asignada_id"]) if data.get("sede_asignada_id") else None,
    )
    solicitud_completa = obtener_solicitud_por_id(str(solicitud.id))

    registrar_auditoria(
        request,
        "EXPEDIENTE_CREADO",
        "SolicitudTramite",
        entidad_id=solicitud.id,
        detalle={"codigo_expediente": solicitud.codigo_expediente, "tramite": tramite.slug},
    )
    return Response(SolicitudTramiteSerializer(solicitud_completa).data, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_detalle_solicitud(request: Request, solicitud_id: str) -> Response:
    perfil = getattr(request.user, "perfil", None)
    solicitud = obtener_solicitud_por_id(solicitud_id)
    if not perfil or solicitud.solicitante_perfil_id != perfil.id:
        return Response({"detail": "No autorizado para consultar este expediente."}, status=status.HTTP_403_FORBIDDEN)
    return Response(SolicitudTramiteSerializer(solicitud).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def post_agendar_cita(request: Request, solicitud_id: str) -> Response:
    perfil = getattr(request.user, "perfil", None)
    solicitud = obtener_solicitud_por_id(solicitud_id)
    if not perfil or solicitud.solicitante_perfil_id != perfil.id:
        return Response({"detail": "No autorizado."}, status=status.HTTP_403_FORBIDDEN)

    serializer = AgendarCitaSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    cita = agendar_cita_taquilla(
        solicitud,
        str(data["sede_id"]),
        data["fecha"],
        data["bloque_horario"],
        perfil,
    )
    registrar_auditoria(
        request,
        "CITA_TAQUILLA_AGENDADA",
        "CitaTaquilla",
        entidad_id=cita.id,
        detalle={"solicitud": solicitud.codigo_expediente, "fecha": str(cita.fecha)},
    )
    return Response(CitaTaquillaSerializer(cita).data, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([AllowAny])
def get_verificar_qr_publico(request: Request, identificador: str) -> Response:
    try:
        uuid.UUID(identificador)
        solicitud = obtener_solicitud_por_id(identificador)
    except ValueError:
        solicitud = obtener_solicitud_por_codigo_o_qr(identificador)

    perfil = solicitud.solicitante_perfil
    docs_resumen = [
        {
            "requisito": d.requisito.nombre,
            "estado": d.estado.codigo,
            "estado_nombre": d.estado.nombre,
            "exonerado": d.estado.codigo == "EXONERADO_INTEROPERABILIDAD",
            "sha256_hash": d.sha256_hash,
        }
        for d in solicitud.documentos.all()
    ]
    cita = getattr(solicitud, "cita_taquilla", None)

    return Response(
        {
            "valido": True,
            "solicitud_id": str(solicitud.id),
            "codigo_expediente": solicitud.codigo_expediente,
            "estado_actual": {
                "codigo": solicitud.estado_actual.codigo,
                "nombre": solicitud.estado_actual.nombre,
                "color_ui": solicitud.estado_actual.color_ui,
            },
            "solicitante_nombre": perfil.nombre_mostrar,
            "solicitante_documento": perfil.documento_formateado,
            "tramite": solicitud.tipo_tramite.titulo,
            "institucion": solicitud.tipo_tramite.institucion.siglas,
            "tipo_entidad": solicitud.tipo_tramite.institucion.tipo_entidad.codigo,
            "version_reglas": solicitud.version_tramite,
            "documentos": docs_resumen,
            "cita_taquilla": CitaTaquillaSerializer(cita).data if cita else None,
            "fecha_emision": solicitud.creado_en,
        }
    )
