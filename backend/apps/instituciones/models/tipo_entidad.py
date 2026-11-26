from django.db import models
from apps.core.models import TimeStampedUUIDModel


class TipoEntidad(TimeStampedUUIDModel):
    codigo = models.CharField(max_length=40, unique=True)
    nombre = models.CharField(max_length=120)
    descripcion = models.TextField(blank=True, default="")

    class Meta:
        db_table = '"institucional"."tipos_entidad"'
        ordering = ["nombre"]

    def __str__(self) -> str:
        return f"{self.codigo} · {self.nombre}"
