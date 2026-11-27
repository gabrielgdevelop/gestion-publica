from django.core.exceptions import PermissionDenied
from django.db import models
from apps.core.models import ConfiguracionTasaBCV, ImmutableQuerySet, Moneda, TimeStampedModel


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


class EstadoOrdenPago(TimeStampedModel):
    """Catálogo fijo de estados de una orden de pago (reemplaza texto quemado)."""

    codigo = models.CharField(max_length=24, unique=True)
    nombre = models.CharField(max_length=80)

    class Meta:
        db_table = '"pagos"."estados_orden_pago"'
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} · {self.nombre}"


class OrdenPago(TimeStampedModel):
    """Orden de pago con tasa BCV congelada por 24 horas."""

    class EstadoOrdenCodigo:
        PENDIENTE = "PENDIENTE"
        REPORTADA = "REPORTADA"
        CONCILIADA = "CONCILIADA"
        EXPIRADA = "EXPIRADA"
        BLOQUEADA_INTENTOS = "BLOQUEADA_INTENTOS"

    EstadoOrden = EstadoOrdenCodigo

    solicitud = models.ForeignKey(
        "tramites.SolicitudTramite",
        on_delete=models.CASCADE,
        related_name="ordenes_pago",
    )
    moneda = models.ForeignKey(
        Moneda,
        on_delete=models.PROTECT,
        related_name="ordenes_pago",
    )
    tasa_bcv_ref = models.ForeignKey(
        ConfiguracionTasaBCV,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="ordenes_pago",
    )
    codigo_orden = models.CharField(max_length=40, unique=True, db_index=True)
    monto_usd = models.DecimalField(max_digits=12, decimal_places=2)
    tasa_bcv_congelada = models.DecimalField(max_digits=14, decimal_places=4)
    monto_bs = models.DecimalField(max_digits=16, decimal_places=2)
    estado = models.ForeignKey(
        EstadoOrdenPago,
        on_delete=models.PROTECT,
        related_name="ordenes_pago",
    )
    expira_en = models.DateTimeField()
    intentos_fallidos = models.PositiveSmallIntegerField(default=0)
    datos_destino_ente = models.JSONField(default=dict)

    class Meta:
        db_table = '"pagos"."ordenes_pago"'
        ordering = ["-creado_en"]

    def __str__(self) -> str:
        return f"{self.codigo_orden} · Bs. {self.monto_bs} [{self.estado.codigo}]"


class ReportePagoMovil(TimeStampedModel):
    """Reporte de Pago Móvil con FK real a bancos_sudeban y UNIQUE(banco_emisor, numero_referencia, fecha_pago)."""

    orden_pago = models.ForeignKey(
        OrdenPago,
        on_delete=models.CASCADE,
        related_name="reportes",
    )
    banco_emisor = models.ForeignKey(
        BancoSudeban,
        on_delete=models.PROTECT,
        related_name="reportes_pago",
    )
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
                fields=["banco_emisor", "numero_referencia", "fecha_pago"],
                name="uq_pago_movil_ref_banco_fecha",
            )
        ]

    @property
    def banco_emisor_codigo(self) -> str:
        return self.banco_emisor.codigo

    def __str__(self) -> str:
        return f"{self.banco_emisor.codigo}-{self.numero_referencia} ({self.fecha_pago})"


class HistorialEstadosOrdenPago(models.Model):
    """Registro append-only inmutable en esquema `historial` de cada transición de OrdenPago."""

    id = models.BigAutoField(primary_key=True)
    orden_pago = models.ForeignKey(
        OrdenPago,
        on_delete=models.CASCADE,
        related_name="historial_estados",
    )
    estado_anterior = models.ForeignKey(
        EstadoOrdenPago,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="transiciones_salida_pago",
    )
    estado_nuevo = models.ForeignKey(
        EstadoOrdenPago,
        on_delete=models.PROTECT,
        related_name="transiciones_entrada_pago",
    )
    intentos_fallidos = models.PositiveSmallIntegerField(default=0)
    observacion = models.TextField(blank=True, default="")
    creado_en = models.DateTimeField(auto_now_add=True)

    objects = ImmutableQuerySet.as_manager()

    class Meta:
        db_table = '"historial"."historial_estados_orden_pago"'
        ordering = ["creado_en"]
        indexes = [
            models.Index(fields=["orden_pago", "creado_en"], name="idx_hist_ordpago_fecha"),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise PermissionDenied("HistorialEstadosOrdenPago es inmutable (append-only).")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionDenied("HistorialEstadosOrdenPago no puede eliminarse (append-only).")
