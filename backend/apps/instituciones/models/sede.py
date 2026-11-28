from django.db import models
from apps.core.models import TimeStampedModel
from apps.users.models import Direccion
from .institucion import Institucion


class Sede(TimeStampedModel):
    institucion = models.ForeignKey(
        Institucion,
        on_delete=models.CASCADE,
        related_name="sedes",
    )
    direccion = models.ForeignKey(
        Direccion,
        on_delete=models.PROTECT,
        related_name="sedes",
    )
    codigo_sede = models.CharField(max_length=32, blank=True, default="")
    nombre = models.CharField(max_length=160)
    horario_atencion = models.CharField(max_length=160, default="Lunes a Viernes · 8:00 AM - 4:00 PM")
    capacidad_diaria_citas = models.PositiveIntegerField(default=60)
    activa = models.BooleanField(default=True)

    class Meta:
        db_table = '"institucional"."sedes"'
        ordering = ["institucion__siglas", "nombre"]
        constraints = [
            models.UniqueConstraint(
                fields=["institucion", "nombre"],
                name="unique_sede_por_institucion",
            )
        ]

    def __str__(self) -> str:
        return f"{self.institucion.siglas} · {self.nombre}"
