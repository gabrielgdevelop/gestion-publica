import os
from django.db import models
from django.utils import timezone
from apps.core.models import DocumentUUIDMixin, TimeStampedModel
from apps.instituciones.models import Institucion
from apps.users.models import Perfil
from .catalogos_fijos import AlgoritmoHash
from .expediente import DocumentoSolicitud
from .recaudo import TipoRecaudo


def ruta_version_boveda(instance: "VersionDocumento", filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower() or ".bin"
    siglas = instance.documento.solicitud.tipo_tramite.institucion.siglas.upper()
    ahora = timezone.now()
    return f"{siglas}/{ahora.year:04d}/{ahora.month:02d}/{instance.documento_uuid}{ext}"


def ruta_activo_boveda(instance: "ActivoJuridicoBoveda", filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower() or ".bin"
    siglas = instance.institucion_emisora.siglas.upper() if instance.institucion_emisora else "BOVEDA"
    ahora = timezone.now()
    return f"{siglas}/{ahora.year:04d}/{ahora.month:02d}/{instance.documento_uuid}{ext}"


class VersionDocumento(TimeStampedModel, DocumentUUIDMixin):
    """Única dueña del archivo físico, UUID y hashes criptográficos (v1, v2, v3...) sin duplicar en documentos_solicitud."""

    documento = models.ForeignKey(
        DocumentoSolicitud,
        on_delete=models.CASCADE,
        related_name="versiones",
    )
    numero_version = models.PositiveSmallIntegerField(default=1)
    archivo = models.FileField(upload_to=ruta_version_boveda, null=True, blank=True)
    nombre_original = models.CharField(max_length=200, blank=True, default="")
    tamano_bytes = models.PositiveIntegerField(default=0)
    sha256_hash = models.CharField(max_length=64, blank=True, default="")
    sello_hmac = models.CharField(max_length=64, blank=True, default="")
    algoritmo_hash = models.ForeignKey(
        AlgoritmoHash,
        on_delete=models.PROTECT,
        related_name="versiones_documento",
    )
    subido_por_perfil = models.ForeignKey(
        Perfil,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="versiones_documentos_subidas",
    )
    observacion = models.TextField(blank=True, default="")

    class Meta:
        db_table = '"expedientes"."versiones_documento"'
        ordering = ["-numero_version"]
        constraints = [
            models.UniqueConstraint(
                fields=["documento", "numero_version"],
                name="uq_version_por_documento",
            )
        ]


class ActivoJuridicoBoveda(TimeStampedModel, DocumentUUIDMixin):
    """Bóveda ciudadana Cero Duplicidad: documentos ya validados reutilizables entre trámites."""

    perfil = models.ForeignKey(
        Perfil,
        on_delete=models.CASCADE,
        related_name="activos_boveda",
    )
    tipo_recaudo = models.ForeignKey(
        TipoRecaudo,
        on_delete=models.PROTECT,
        related_name="activos_boveda",
    )
    institucion_emisora = models.ForeignKey(
        Institucion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="activos_emitidos",
    )
    algoritmo_hash = models.ForeignKey(
        AlgoritmoHash,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="activos_boveda",
    )
    archivo = models.FileField(upload_to=ruta_activo_boveda, null=True, blank=True)
    nombre_original = models.CharField(max_length=200, blank=True, default="")
    tamano_bytes = models.PositiveIntegerField(default=0)
    sha256_hash = models.CharField(max_length=64)
    sello_hmac = models.CharField(max_length=64, blank=True, default="")
    vigente = models.BooleanField(default=True, db_index=True)
    fecha_emision = models.DateField(null=True, blank=True)
    fecha_vencimiento = models.DateField(null=True, blank=True, db_index=True)
    notificado_por_vencer = models.BooleanField(default=False)

    class Meta:
        db_table = '"expedientes"."activos_juridicos_boveda"'
        ordering = ["-creado_en"]
        indexes = [
            models.Index(fields=["perfil", "tipo_recaudo", "vigente"], name="idx_boveda_perfil_tipo"),
        ]
