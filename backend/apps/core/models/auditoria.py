import uuid
from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import models
from django.utils import timezone
from .base import TimeStampedModel


class ImmutableQuerySet(models.QuerySet):
    """QuerySet append-only: prohíbe mutación o borrado masivo de bitácoras e historiales."""

    def update(self, **kwargs):
        raise PermissionDenied("Los registros históricos/auditoría son inmutables (append-only).")

    def delete(self):
        raise PermissionDenied("Los registros históricos/auditoría no pueden eliminarse (append-only).")


class Moneda(TimeStampedModel):
    """Catálogo fijo de monedas legales para aranceles y tasa oficial BCV."""

    codigo = models.CharField(max_length=10, unique=True)
    nombre = models.CharField(max_length=60)
    simbolo = models.CharField(max_length=8, default="$")

    class Meta:
        db_table = '"catalogo"."monedas"'
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} ({self.simbolo})"


class EstadoOutbox(TimeStampedModel):
    """Catálogo fijo de estados para el patrón Transactional Outbox."""

    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=80)

    class Meta:
        db_table = '"seguridad"."estados_outbox"'
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} · {self.nombre}"


class EstadoCorreo(TimeStampedModel):
    """Catálogo fijo de resultados de entrega de correo SMTP."""

    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=80)

    class Meta:
        db_table = '"seguridad"."estados_correo"'
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} · {self.nombre}"


class AuditLog(models.Model):
    """Bitácora inmutable de seguridad, acciones ejecutivas, descargas y alertas."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="auditorias",
    )
    institucion_id_ref = models.BigIntegerField(null=True, blank=True, db_index=True)
    ip_origen = models.GenericIPAddressField(null=True, blank=True)
    accion = models.CharField(max_length=80)
    entidad = models.CharField(max_length=80)
    entidad_id = models.CharField(max_length=64, blank=True)
    detalle = models.JSONField(default=dict, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    objects = ImmutableQuerySet.as_manager()

    class Meta:
        db_table = '"seguridad"."audit_log"'
        ordering = ["-creado_en"]
        indexes = [
            models.Index(fields=["entidad", "-creado_en"], name="idx_audit_entidad_fecha"),
            models.Index(fields=["accion", "-creado_en"], name="idx_audit_accion_fecha"),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise PermissionDenied("AuditLog es inmutable; no se permiten actualizaciones.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionDenied("AuditLog es inmutable; no se permite eliminación.")


class ConfiguracionTasaBCV(models.Model):
    """Tasa oficial de cambio BCV para conversión dinámica de aranceles."""

    id = models.BigAutoField(primary_key=True)
    moneda_base = models.ForeignKey(
        Moneda,
        on_delete=models.PROTECT,
        related_name="tasas_bcv",
    )
    tasa_bs = models.DecimalField(max_digits=14, decimal_places=4)
    vigente_desde = models.DateTimeField(default=timezone.now)
    activa = models.BooleanField(default=True, db_index=True)
    fuente = models.CharField(max_length=120, default="Banco Central de Venezuela (BCV)")
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = '"seguridad"."core_tasas_bcv"'
        ordering = ["-vigente_desde"]

    def __str__(self) -> str:
        return f"BCV {self.moneda_base.codigo} = Bs. {self.tasa_bs} ({'ACTIVA' if self.activa else 'HISTÓRICA'})"


class EventoOutbox(models.Model):
    """Patrón Transactional Outbox para propagación asíncrona e idempotente a entes federados."""

    class EstadoOutboxCodigo:
        PENDIENTE = "PENDIENTE"
        EN_PROCESO = "EN_PROCESO"
        ENVIADO = "ENVIADO"
        FALLIDO = "FALLIDO"

    EstadoOutbox = EstadoOutboxCodigo

    id = models.BigAutoField(primary_key=True)
    idempotency_key = models.CharField(max_length=120, unique=True, db_index=True)
    ente_destino = models.CharField(max_length=40, db_index=True)
    tipo_evento = models.CharField(max_length=80)
    entidad_origen = models.CharField(max_length=80)
    entidad_id = models.CharField(max_length=64)
    institucion_id_ref = models.BigIntegerField(null=True, blank=True, db_index=True)
    payload = models.JSONField(default=dict)
    estado = models.ForeignKey(
        "core.EstadoOutbox",
        on_delete=models.PROTECT,
        related_name="eventos_outbox",
    )
    intentos = models.PositiveSmallIntegerField(default=0)
    ultimo_error = models.TextField(blank=True, default="")
    respuesta_ente = models.JSONField(default=dict, blank=True)
    proximo_reintento_en = models.DateTimeField(null=True, blank=True)
    enviado_en = models.DateTimeField(null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = '"seguridad"."core_outbox_eventos"'
        ordering = ["-creado_en"]
        indexes = [
            models.Index(fields=["estado", "proximo_reintento_en"], name="idx_outbox_estado_retry"),
        ]


class LogCorreo(models.Model):
    """Auditoría inmutable de notificaciones despachadas con aislamiento estricto por institución."""

    id = models.BigAutoField(primary_key=True)
    plantilla = models.CharField(max_length=80)
    destinatario = models.EmailField()
    asunto = models.CharField(max_length=200)
    institucion_id_ref = models.BigIntegerField(null=True, blank=True, db_index=True)
    expediente_codigo = models.CharField(max_length=64, blank=True, default="")
    estado_envio = models.ForeignKey(
        EstadoCorreo,
        on_delete=models.PROTECT,
        related_name="logs_correo",
    )
    error_detalle = models.TextField(blank=True, default="")
    creado_en = models.DateTimeField(auto_now_add=True)

    objects = ImmutableQuerySet.as_manager()

    class Meta:
        db_table = '"seguridad"."core_log_correos"'
        ordering = ["-creado_en"]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise PermissionDenied("LogCorreo es inmutable (append-only).")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionDenied("LogCorreo no puede eliminarse (append-only).")
