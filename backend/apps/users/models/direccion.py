from django.db import models
from apps.core.models import TimeStampedModel
from .ubicacion import Parroquia


class Direccion(TimeStampedModel):
    parroquia = models.ForeignKey(
        Parroquia,
        on_delete=models.PROTECT,
        related_name="direcciones",
    )
    detalle = models.CharField(max_length=255)
    punto_referencia = models.CharField(max_length=200, blank=True, default="")

    class Meta:
        db_table = '"identidad"."direcciones"'

    def __str__(self) -> str:
        return f"{self.parroquia.nombre} - {self.detalle}"
