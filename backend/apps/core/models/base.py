import uuid
from django.db import models


class TimeStampedModel(models.Model):
    """Base estándar Nivel 1: clave primaria entera BIGINT (8 bytes) + marcas temporales."""

    id = models.BigAutoField(primary_key=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class DocumentUUIDMixin(models.Model):
    """Nivel 2: UUIDv4 exclusivo para archivos en bóveda, versiones, activos jurídicos y certificados."""

    documento_uuid = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        db_index=True,
    )

    class Meta:
        abstract = True


class TimeStampedUUIDModel(models.Model):
    """Compatibilidad transitoria durante migración GATE 0 -> GATE 1."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
