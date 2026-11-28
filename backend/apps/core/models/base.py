import uuid
from django.db import models
from django.utils import timezone


class SoftDeleteQuerySet(models.QuerySet):
    """QuerySet con borrado lógico por defecto: nunca elimina filas físicamente en BD."""

    def delete(self):
        ahora = timezone.now()
        return self.update(eliminado_en=ahora, actualizado_en=ahora), {}

    def hard_delete(self):
        return super().delete()

    def activos(self):
        return self.filter(eliminado_en__isnull=True)

    def eliminados(self):
        return self.filter(eliminado_en__isnull=False)


class SoftDeleteManager(models.Manager):
    """Manager por defecto que filtra automáticamente registros no eliminados."""

    def get_queryset(self):
        return SoftDeleteQuerySet(self.model, using=self._db).filter(eliminado_en__isnull=True)


class TimeStampedModel(models.Model):
    """Base estándar Nivel 1: clave primaria BIGINT, marcas temporales y Soft Delete obligatorio."""

    id = models.BigAutoField(primary_key=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)
    eliminado_en = models.DateTimeField(null=True, blank=True, db_index=True)

    objects = SoftDeleteManager()
    all_objects = SoftDeleteQuerySet.as_manager()

    class Meta:
        abstract = True
        base_manager_name = "all_objects"

    @property
    def esta_eliminado(self) -> bool:
        return self.eliminado_en is not None

    def delete(self, using=None, keep_parents=False):
        """Borrado lógico (soft delete): conserva el registro íntegro en PostgreSQL."""
        self.eliminado_en = timezone.now()
        self.save(update_fields=["eliminado_en", "actualizado_en"])
        return 1, {self._meta.label: 1}

    def restaurar(self):
        """Revierte un borrado lógico."""
        self.eliminado_en = None
        self.save(update_fields=["eliminado_en", "actualizado_en"])

    def hard_delete(self, using=None, keep_parents=False):
        """Borrado físico reservado exclusivamente para comandos controlados de mantenimiento."""
        return super().delete(using=using, keep_parents=keep_parents)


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
