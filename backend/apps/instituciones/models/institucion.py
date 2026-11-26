from django.db import models
from apps.core.models import TimeStampedUUIDModel
from .tipo_entidad import TipoEntidad


class Institucion(TimeStampedUUIDModel):
    tipo_entidad = models.ForeignKey(
        TipoEntidad,
        on_delete=models.PROTECT,
        related_name="instituciones",
    )
    siglas = models.CharField(max_length=30, unique=True)
    nombre = models.CharField(max_length=180)
    soporta_interoperabilidad = models.BooleanField(default=False)

    class Meta:
        db_table = '"institucional"."instituciones"'
        ordering = ["siglas"]

    def __str__(self) -> str:
        return f"{self.siglas} - {self.nombre}"
