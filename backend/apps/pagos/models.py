from django.db import models
from apps.core.models import TimeStampedModel


class BancoSudeban(TimeStampedModel):
    """Catálogo oficial de 27 bancos venezolanos (código SUDEBAN 4 dígitos)."""

    codigo = models.CharField(max_length=4, unique=True)
    nombre = models.CharField(max_length=140)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = '"pagos"."bancos_sudeban"'
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} · {self.nombre}"


class OrdenPago(TimeStampedModel):
    """Orden de pago con tasa BCV congelada por 24 horas (estilo Cashea)."""

    class EstadoOrden(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente de pago"
        REPORTADA = "REPORTADA", "Pago reportado"
        CONCILIADA = "CONCILIADA", "Conciliada y aprobada"
        EXPIRADA = "EXPIRADA", "Expirada (>24h)"
        BLOQUEADA_INTENTOS = "BLOQUEADA_INTENTOS", "Bloqueada por exceso de intentos"

    solicitud = models.ForeignKey(
        "tramites.SolicitudTramite",
        on_delete=models.CASCADE,
        related_name="ordenes_pago",
    )
    codigo_orden = models.CharField(max_length=40, unique=True, db_index=True)
    monto_usd = models.DecimalField(max_digits=12, decimal_places=2)
    tasa_bcv_congelada = models.DecimalField(max_digits=14, decimal_places=4)
    monto_bs = models.DecimalField(max_digits=16, decimal_places=2)
    estado = models.CharField(
        max_length=24,
        choices=EstadoOrden.choices,
        default=EstadoOrden.PENDIENTE,
        db_index=True,
    )
    expira_en = models.DateTimeField()
    intentos_fallidos = models.PositiveSmallIntegerField(default=0)
    datos_destino_ente = models.JSONField(default=dict)

    class Meta:
        db_table = '"pagos"."ordenes_pago"'
        ordering = ["-creado_en"]

    def __str__(self) -> str:
        return f"{self.codigo_orden} · Bs. {self.monto_bs} [{self.estado}]"


class ReportePagoMovil(TimeStampedModel):
    """Reporte de Pago Móvil con restricción UNIQUE(banco_emisor_codigo, numero_referencia, fecha_pago)."""

    orden_pago = models.ForeignKey(
        OrdenPago,
        on_delete=models.CASCADE,
        related_name="reportes",
    )
    banco_emisor_codigo = models.CharField(max_length=4)
    telefono_emisor = models.CharField(max_length=20)
    cedula_titular = models.CharField(max_length=20)
    numero_referencia = models.CharField(max_length=32)
    fecha_pago = models.DateField()
    monto_reportado_bs = models.DecimalField(max_digits=16, decimal_places=2)
    captura_comprobante = models.FileField(upload_to="pagos_comprobantes/%Y/%m/", null=True, blank=True)
    captura_sha256 = models.CharField(max_length=64, blank=True, default="")
    conciliado = models.BooleanField(default=False)
    motivo_rechazo = models.TextField(blank=True, default="")

    class Meta:
        db_table = '"pagos"."reportes_pago_movil"'
        ordering = ["-creado_en"]
        constraints = [
            models.UniqueConstraint(
                fields=["banco_emisor_codigo", "numero_referencia", "fecha_pago"],
                name="uq_pago_movil_ref_banco_fecha",
            )
        ]

    def __str__(self) -> str:
        return f"{self.banco_emisor_codigo}-{self.numero_referencia} ({self.fecha_pago})"
