from django.db import models
from apps.core.models import TimeStampedModel


class TipoPersona(TimeStampedModel):
    """Catálogo fijo de tipos de persona (Natural, Organización)."""

    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=80)

    class Meta:
        db_table = '"identidad"."tipos_persona"'
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} · {self.nombre}"


class Sexo(TimeStampedModel):
    """Catálogo fijo de sexo legal (M, F)."""

    codigo = models.CharField(max_length=1, unique=True)
    nombre = models.CharField(max_length=30)

    class Meta:
        db_table = '"identidad"."sexos"'
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} · {self.nombre}"
