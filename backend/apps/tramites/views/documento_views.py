import mimetypes
from datetime import date

from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes, throttle_classes
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.core.services.auditoria import registrar_auditoria
from apps.core.services.validacion_archivos import verificar_integridad_archivo_disco
from apps.core.throttles import UploadDocsThrottle
from apps.tramites.models import DocumentoSolicitud, VerificacionRegistro
from apps.tramites.selectors.expediente_selectors import (
    es_admin_global,
    obtener_asignaciones_funcionario,
    obtener_solicitud_por_id,
)
from apps.tramites.serializers.expediente_serializers import DocumentoSolicitudSerializer
from apps.tramites.services.expedientes import adjuntar_documento_solicitud
from apps.tramites.services.verificaciones import registrar_verificacion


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


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_descargar_documento_seguro(request: Request, documento_id: str):
    qs = DocumentoSolicitud.objects.select_related(
        "solicitud__solicitante_perfil",
        "solicitud__tipo_tramite__institucion",
        "requisito",
        "version_vigente__algoritmo_hash",
    )
    if str(documento_id).isdigit():
        doc = get_object_or_404(qs, id=int(documento_id))
    else:
        doc = get_object_or_404(qs, version_vigente__documento_uuid=documento_id)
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
            observacion="Fallo en verificación de integridad del documento al descargar.",
        )
        return Response(
            {"detail": "No pudimos validar la integridad de este documento. Contacta a soporte de tu entidad."},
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
        observacion="Integridad del documento confirmada al descargar.",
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
    resp["X-Document-Code"] = doc.sha256_hash[:16].upper()
    return resp
