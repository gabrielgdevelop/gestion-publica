from django.db import models
from apps.core.models import DocumentUUIDMixin, TimeStampedModel
from apps.instituciones.models import Institucion
from apps.users.models import Perfil
from .expediente import DocumentoSolicitud, SolicitudTramite, generar_verification_token


class VerificacionRegistro(TimeStampedModel):
    class TipoVerificacion(models.TextChoices):
        CRUCE_ENTE_EMISOR = "CRUCE_ENTE_EMISOR", "Validación con ente emisor"
        AUDITORIA_DOCUMENTAL = "AUDITORIA_DOCUMENTAL", "Auditoría documental por funcionario"
        VERIFICACION_QR_TAQUILLA = "VERIFICACION_QR_TAQUILLA", "Verificación QR en taquilla"
        INTEGRIDAD_CRIPTOGRAFICA = "INTEGRIDAD_CRIPTOGRAFICA", "Chequeo criptográfico SHA-256+HMAC"

    class ResultadoVerificacion(models.TextChoices):
        VALIDA = "VALIDA", "Válida"
        OBSERVADA = "OBSERVADA", "Observada"
        RECHAZADA = "RECHAZADA", "Rechazada"
        EXPIRADA = "EXPIRADA", "Expirada"

    solicitud = models.ForeignKey(
        SolicitudTramite,
        on_delete=models.CASCADE,
        related_name="verificaciones",
    )
    documento = models.ForeignKey(
        DocumentoSolicitud,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verificaciones",
    )
    tipo_verificacion = models.CharField(
        max_length=32,
        choices=TipoVerificacion.choices,
    )
    resultado = models.CharField(
        max_length=20,
        choices=ResultadoVerificacion.choices,
    )
    institucion_verificadora = models.ForeignKey(
        Institucion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verificaciones_emitidas",
    )
    verificado_por_perfil = models.ForeignKey(
        Perfil,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verificaciones_realizadas",
    )
    codigo_verificacion = models.CharField(max_length=64, db_index=True)
    sello_hmac = models.CharField(max_length=64, blank=True, default="")
    observacion = models.TextField(blank=True, default="")
    evidencia = models.JSONField(default=dict, blank=True)
    vigente_hasta = models.DateField(null=True, blank=True)

    class Meta:
        db_table = '"verificaciones"."verificaciones_registro"'
        ordering = ["-creado_en"]
        indexes = [
            models.Index(
                fields=["solicitud", "tipo_verificacion", "-creado_en"],
                name="idx_verif_sol_tipo_fecha",
            ),
            models.Index(
                fields=["institucion_verificadora", "resultado"],
                name="idx_verif_ente_res",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.codigo_verificacion} · {self.tipo_verificacion} [{self.resultado}]"


class CertificadoEmitido(TimeStampedModel, DocumentUUIDMixin):
    """Nivel 2 + Nivel 4: Comprobante/certificado emitido con documento_uuid y verification_token opaco."""

    class TipoCertificado(models.TextChoices):
        COMPROBANTE_PREVALIDACION = "COMPROBANTE_PREVALIDACION", "Comprobante de Pre-validación"
        RESOLUCION_FINAL = "RESOLUCION_FINAL", "Certificado / Resolución Final"

    solicitud = models.ForeignKey(
        SolicitudTramite,
        on_delete=models.CASCADE,
        related_name="certificados",
    )
    tipo = models.CharField(
        max_length=32,
        choices=TipoCertificado.choices,
        default=TipoCertificado.COMPROBANTE_PREVALIDACION,
    )
    verification_token = models.CharField(
        max_length=96,
        unique=True,
        db_index=True,
        default=generar_verification_token,
    )
    sello_hmac = models.CharField(max_length=64)
    sha256_pdf = models.CharField(max_length=64, blank=True, default="")
    vigente = models.BooleanField(default=True)

    class Meta:
        db_table = '"verificaciones"."certificados_emitidos"'
        ordering = ["-creado_en"]
