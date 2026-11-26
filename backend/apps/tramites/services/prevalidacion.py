import secrets
from typing import Any
from django.contrib.auth.models import User
from django.core.files.uploadedfile import UploadedFile
from rest_framework.exceptions import ValidationError

from apps.core.services.validacion_archivos import validar_y_hashear_archivo
from apps.tramites.models import (
    ComprobantePrevalidacion,
    DocumentoPrevalidado,
    Requisito,
    TipoTramite,
)


def crear_comprobante_prevalidacion(
    user: User,
    tramite: TipoTramite,
    respuestas: dict[str, Any],
    resumen_requisitos: list[dict[str, Any]],
) -> ComprobantePrevalidacion:
    codigo = f"EXP-2026-{secrets.token_hex(2).upper()}"
    return ComprobantePrevalidacion.objects.create(
        codigo_expediente=codigo,
        usuario=user,
        tipo_tramite=tramite,
        version_tramite=tramite.version,
        respuestas=respuestas,
        resumen_requisitos=resumen_requisitos,
    )


def adjuntar_documento_prevalidado(
    comprobante: ComprobantePrevalidacion,
    requisito_id: str,
    archivo: UploadedFile,
) -> DocumentoPrevalidado:
    sha256 = validar_y_hashear_archivo(archivo)
    try:
        requisito = Requisito.objects.get(id=requisito_id)
    except Requisito.DoesNotExist:
        raise ValidationError({"detail": "Requisito no encontrado."})

    return DocumentoPrevalidado.objects.create(
        comprobante=comprobante,
        requisito=requisito,
        archivo=archivo,
        nombre_original=archivo.name[:200],
        tamano_bytes=archivo.size,
        sha256_hash=sha256,
    )