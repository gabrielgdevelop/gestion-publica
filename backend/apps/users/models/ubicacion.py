from django.db import models
from apps.core.models import TimeStampedModel


class Estado(TimeStampedModel):
    codigo_estado = models.CharField(max_length=6, blank=True, default="DC")
    nombre = models.CharField(max_length=80, unique=True)

    class Meta:
        db_table = '"identidad"."estados"'
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre


class Municipio(TimeStampedModel):
    estado = models.ForeignKey(Estado, on_delete=models.CASCADE, related_name="municipios")
    nombre = models.CharField(max_length=80)

    class Meta:
        db_table = '"identidad"."municipios"'
        ordering = ["nombre"]
        constraints = [
            models.UniqueConstraint(fields=["estado", "nombre"], name="unique_municipio_estado")
        ]

    def __str__(self) -> str:
        return f"{self.nombre} ({self.estado.nombre})"


class Parroquia(TimeStampedModel):
    municipio = models.ForeignKey(Municipio, on_delete=models.CASCADE, related_name="parroquias")
    nombre = models.CharField(max_length=80)

    class Meta:
        db_table = '"identidad"."parroquias"'
        ordering = ["nombre"]
        constraints = [
            models.UniqueConstraint(fields=["municipio", "nombre"], name="unique_parroquia_municipio")
        ]

    def __str__(self) -> str:
        return f"{self.nombre} ({self.municipio.nombre})"
