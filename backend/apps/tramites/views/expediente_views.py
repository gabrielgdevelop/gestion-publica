import mimetypes
import uuid
from datetime import date

from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes, throttle_classes
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.core.services.auditoria import registrar_auditoria
from apps.core.services.validacion_archivos import verificar_integridad_archivo_disco
from apps.core.throttles import UploadDocsThrottle
from apps.tramites.models import DocumentoSolicitud, VerificacionRegistro
from apps.tramites.services.verificaciones import registrar_verificacion
from apps.tramites.selectors.expediente_selectors import (
    es_admin_global,
    listar_solicitudes_ciudadano,
    obtener_asignaciones_funcionario,
    obtener_solicitud_por_codigo_o_qr,
    obtener_solicitud_por_id,
)
from apps.tramites.selectors.tramite_selectors import obtener_tramite_por_slug
from apps.tramites.serializers.expediente_serializers import (
    AgendarCitaSerializer,
    CitaTaquillaSerializer,
    CrearSolicitudSerializer,
    DocumentoSolicitudSerializer,
    SolicitudTramiteSerializer,
)
from apps.tramites.services.expedientes import (
    adjuntar_documento_solicitud,
    agendar_cita_taquilla,
    crear_solicitud_tramite,
)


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
@parser_classes([MultiPartParser])
@throttle_classes([UploadDocsThrottle])
def post_subir_documento_solicitud(request: Request, solicitud_id: str) -> Response:
    perfil = getattr(request.user, "perfil", None)
    solicitud = obtener_solicitud_por_id(solicitud_id)
    if not perfil or solicitud.solicitante_perfil_id != perfil.id:
        return Response({"detail": "No autorizado."}, status=status.HTTP_403_FORBIDDEN)

    archivo = request.FILES.get("archivo")
    requisito_id = request.data.get("requisito_id")
    if not archivo or not requisito_id:
        return Response(
            {"detail": "Los campos archivo y requisito_id son obligatorios."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    fecha_emision = None
    raw_fecha = request.data.get("fecha_emision_doc")
    if raw_fecha:
        try:
            fecha_emision = date.fromisoformat(str(raw_fecha))
        except ValueError:
            return Response(
                {"detail": "fecha_emision_doc debe tener formato YYYY-MM-DD."},
                status=status.HTTP_400_BAD_REQUEST,
            )

    doc = adjuntar_documento_solicitud(
        solicitud,
        str(requisito_id),
        archivo,
        perfil,
        fecha_emision=fecha_emision,
    )
    registrar_auditoria(
        request,
        "DOCUMENTO_CARGADO",
        "DocumentoSolicitud",
        entidad_id=doc.id,
        detalle={"solicitud": solicitud.codigo_expediente, "sha256": doc.sha256_hash},
    )
    return Response(DocumentoSolicitudSerializer(doc).data, status=status.HTTP_200_OK)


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
@permission_classes([IsAuthenticated])
def get_descargar_documento_seguro(request: Request, documento_id: str):
    doc = get_object_or_404(
        DocumentoSolicitud.objects.select_related(
            "solicitud__solicitante_perfil",
            "solicitud__tipo_tramite__institucion",
            "requisito",
        ),
        id=documento_id,
    )
    perfil = getattr(request.user, "perfil", None)
    es_dueno = bool(perfil and doc.solicitud.solicitante_perfil_id == perfil.id)

    asignaciones = list(obtener_asignaciones_funcionario(request.user))
    es_funcionario_ente = es_admin_global(request.user, asignaciones) or any(
        a.institucion_id == doc.solicitud.tipo_tramite.institucion_id for a in asignaciones
    )

    if not es_dueno and not es_funcionario_ente:
        registrar_auditoria(
            request,
            "ACCESO_DENEGADO_DOCUMENTO",
            "DocumentoSolicitud",
            entidad_id=doc.id,
            detalle={"expediente": doc.solicitud.codigo_expediente},
        )
        return Response(
            {"detail": "No tienes autorización para acceder a este documento."},
            status=status.HTTP_403_FORBIDDEN,
        )

    if not doc.archivo:
        return Response(
            {"detail": "Este recaudo no posee archivo físico adjunto."},
            status=status.HTTP_404_NOT_FOUND,
        )

    contexto_firma = f"{doc.solicitud_id}:{doc.requisito_id}"
    integro = verificar_integridad_archivo_disco(
        doc.archivo,
        doc.sha256_hash,
        contexto_firma=contexto_firma,
        sello_hmac_esperado=doc.sello_hmac,
    )
    if not integro:
        registrar_auditoria(
            request,
            "DOCUMENTO_INTEGRIDAD_COMPROMETIDA",
            "DocumentoSolicitud",
            entidad_id=doc.id,
            detalle={"expediente": doc.solicitud.codigo_expediente},
        )
        registrar_verificacion(
            solicitud=doc.solicitud,
            documento=doc,
            tipo_verificacion=VerificacionRegistro.TipoVerificacion.INTEGRIDAD_CRIPTOGRAFICA,
            resultado=VerificacionRegistro.ResultadoVerificacion.RECHAZADA,
            institucion_verificadora=doc.solicitud.tipo_tramite.institucion,
            verificado_por_perfil=perfil,
            observacion="Fallo en verificación BLAKE2b-256 + HMAC-SHA3-256 al descargar.",
        )
        return Response(
            {"detail": "Alerta de seguridad: la firma criptográfica BLAKE2b+HMAC del documento no coincide."},
            status=status.HTTP_409_CONFLICT,
        )

    registrar_auditoria(
        request,
        "DOCUMENTO_DESCARGADO_SEGURO",
        "DocumentoSolicitud",
        entidad_id=doc.id,
        detalle={
            "expediente": doc.solicitud.codigo_expediente,
            "algoritmo": doc.algoritmo_hash,
            "digest": doc.sha256_hash,
        },
    )
    registrar_verificacion(
        solicitud=doc.solicitud,
        documento=doc,
        tipo_verificacion=VerificacionRegistro.TipoVerificacion.INTEGRIDAD_CRIPTOGRAFICA,
        resultado=VerificacionRegistro.ResultadoVerificacion.VALIDA,
        institucion_verificadora=doc.solicitud.tipo_tramite.institucion,
        verificado_por_perfil=perfil,
        observacion="Integridad BLAKE2b-256 y sello HMAC-SHA3-256 verificados al descargar.",
        evidencia={"algoritmo": doc.algoritmo_hash, "digest": doc.sha256_hash},
    )

    content_type, _ = mimetypes.guess_type(doc.nombre_original or doc.archivo.name)
    resp = FileResponse(
        doc.archivo.open("rb"),
        as_attachment=True,
        filename=doc.nombre_original or "documento",
        content_type=content_type or "application/octet-stream",
    )
    resp["X-Content-Type-Options"] = "nosniff"
    resp["Cache-Control"] = "private, no-store"
    resp["X-Document-SHA256"] = doc.sha256_hash
    resp["X-Document-HMAC"] = doc.sello_hmac
    resp["X-Document-Algorithm"] = doc.algoritmo_hash
    return resp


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
