import uuid
from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="auditorias",
    )
    ip_origen = models.GenericIPAddressField(null=True, blank=True)
    accion = models.CharField(max_length=80)
    entidad = models.CharField(max_length=80)
    entidad_id = models.CharField(max_length=64, blank=True)
    detalle = models.JSONField(default=dict, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = '"seguridad"."audit_log"'
        ordering = ["-creado_en"]
        indexes = [
            models.Index(fields=["entidad", "-creado_en"], name="idx_audit_entidad_fecha"),
            models.Index(fields=["accion", "-creado_en"], name="idx_audit_accion_fecha"),
        ]