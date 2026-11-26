from django.db import models
from apps.core.models import TimeStampedUUIDModel


class EstadoSolicitud(TimeStampedUUIDModel):
    codigo = models.CharField(max_length=40, unique=True)
    nombre = models.CharField(max_length=100)
    color_ui = models.CharField(max_length=30, default="slate")
    es_estado_final = models.BooleanField(default=False)
    orden = models.PositiveSmallIntegerField(default=1)

    class Meta:
        db_table = '"expedientes"."estados_solicitud"'
        ordering = ["orden"]

    def __str__(self) -> str:
        return f"{self.orden}. {self.codigo} ({self.nombre})"


class EstadoDocumento(TimeStampedUUIDModel):
    codigo = models.CharField(max_length=40, unique=True)
    nombre = models.CharField(max_length=100)

    class Meta:
        db_table = '"expedientes"."estados_documento"'
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} ({self.nombre})"
