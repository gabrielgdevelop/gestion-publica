from django.db import models
from apps.core.models import TimeStampedModel
from .tipo_entidad import TipoEntidad


class Institucion(TimeStampedModel):
    tipo_entidad = models.ForeignKey(
        TipoEntidad,
        on_delete=models.PROTECT,
        related_name="instituciones",
    )
    siglas = models.CharField(max_length=30, unique=True)
    nombre = models.CharField(max_length=180)
    descripcion = models.TextField(blank=True, default="")
    icono_lucide = models.CharField(max_length=40, blank=True, default="building-2")
    color_acento = models.CharField(max_length=20, blank=True, default="#0F294A")
    soporta_interoperabilidad = models.BooleanField(default=False)
    endpoint_interop = models.CharField(max_length=120, blank=True, default="")
    activo = models.BooleanField(default=True)
    creado_por_master = models.BooleanField(default=False)

    class Meta:
        db_table = '"institucional"."instituciones"'
        ordering = ["siglas"]

    def __str__(self) -> str:
        return f"{self.siglas} - {self.nombre}"
