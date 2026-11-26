import os
import uuid
from django.conf import settings
from django.db import models
from apps.core.models import TimeStampedUUIDModel
from .requisito import Requisito
from .tramite import TipoTramite


def ruta_documento_segura(instance: "DocumentoPrevalidado", filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    return f"prevalidaciones/{instance.comprobante.id}/{uuid.uuid4()}{ext}"


class ComprobantePrevalidacion(TimeStampedUUIDModel):
    codigo_expediente = models.CharField(max_length=32, unique=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="comprobantes")
    tipo_tramite = models.ForeignKey(TipoTramite, on_delete=models.PROTECT, related_name="comprobantes")
    version_tramite = models.CharField(max_length=20)
    respuestas = models.JSONField(default=dict)
    resumen_requisitos = models.JSONField(default=list)
    verificado_en_taquilla = models.BooleanField(default=False)

    class Meta:
        db_table = "comprobantes_prevalidacion"
        ordering = ["-creado_en"]


class DocumentoPrevalidado(TimeStampedUUIDModel):
    comprobante = models.ForeignKey(ComprobantePrevalidacion, on_delete=models.CASCADE, related_name="documentos")
    requisito = models.ForeignKey(Requisito, on_delete=models.PROTECT)
    archivo = models.FileField(upload_to=ruta_documento_segura)
    nombre_original = models.CharField(max_length=200)
    tamano_bytes = models.PositiveIntegerField()
    sha256_hash = models.CharField(max_length=64)

    class Meta:
        db_table = "documentos_prevalidados"