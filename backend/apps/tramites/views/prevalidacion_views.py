from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes, throttle_classes
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.core.services.auditoria import registrar_auditoria
from apps.core.throttles import UploadDocsThrottle
from apps.tramites.selectors.comprobante_selectors import (
    listar_comprobantes_usuario,
    obtener_comprobante_publico,
)
from apps.tramites.selectors.tramite_selectors import obtener_tramite_por_slug
from apps.tramites.serializers.comprobante_serializers import ComprobanteSerializer
from apps.tramites.services.prevalidacion import (
    adjuntar_documento_prevalidado,
    crear_comprobante_prevalidacion,
)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def post_generar_comprobante(request: Request, slug: str) -> Response:
    tramite = obtener_tramite_por_slug(slug)
    respuestas = request.data.get("respuestas", {})
    resumen_requisitos = request.data.get("resumen_requisitos", [])

    comprobante = crear_comprobante_prevalidacion(request.user, tramite, respuestas, resumen_requisitos)
    registrar_auditoria(
        request,
        "COMPROBANTE_QR_GENERADO",
        "ComprobantePrevalidacion",
        entidad_id=comprobante.id,
        detalle={"codigo": comprobante.codigo_expediente},
    )
    return Response(ComprobanteSerializer(comprobante).data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser])
@throttle_classes([UploadDocsThrottle])
def post_subir_documento_prevalidado(request: Request, comprobante_id: str) -> Response:
    comprobante = obtener_comprobante_publico(comprobante_id)
    if comprobante.usuario != request.user:
        return Response({"detail": "No autorizado."}, status=status.HTTP_403_FORBIDDEN)

    archivo = request.FILES.get("archivo")
    requisito_id = request.data.get("requisito_id")
    if not archivo or not requisito_id:
        return Response({"detail": "Archivo y requisito_id son obligatorios."}, status=status.HTTP_400_BAD_REQUEST)

    doc = adjuntar_documento_prevalidado(comprobante, requisito_id, archivo)
    registrar_auditoria(
        request,
        "DOCUMENTO_PREVALIDADO",
        "DocumentoPrevalidado",
        entidad_id=doc.id,
        detalle={"sha256": doc.sha256_hash},
    )
    return Response({"id": str(doc.id), "nombre": doc.nombre_original, "sha256": doc.sha256_hash})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_mis_comprobantes(request: Request) -> Response:
    comprobantes = listar_comprobantes_usuario(request.user)
    return Response(ComprobanteSerializer(comprobantes, many=True).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def get_verificar_qr_publico(request: Request, comprobante_id: str) -> Response:
    comprobante = obtener_comprobante_publico(comprobante_id)
    perfil = getattr(comprobante.usuario, "perfil", None)
    identidad = (
        f"{perfil.tipo_documento.codigo}-{perfil.numero_documento}"
        if perfil
        else "Verificado"
    )
    return Response({
        "valido": True,
        "codigo_expediente": comprobante.codigo_expediente,
        "ciudadano_nombre": perfil.nombre_mostrar if perfil else "",
        "ciudadano_documento": identidad,
        "tramite": comprobante.tipo_tramite.titulo,
        "institucion": comprobante.tipo_tramite.institucion.siglas,
        "version_reglas": comprobante.version_tramite,
        "resumen_requisitos": comprobante.resumen_requisitos,
        "fecha_emision": comprobante.creado_en,
    })