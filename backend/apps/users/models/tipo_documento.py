from django.db import models
from apps.core.models import TimeStampedUUIDModel


class TipoDocumento(TimeStampedUUIDModel):
    codigo = models.CharField(max_length=5, unique=True)
    nombre = models.CharField(max_length=60)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = "tipos_documento"
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} - {self.nombre}"