from django.db import models
from apps.core.models import TimeStampedUUIDModel


class Institucion(TimeStampedUUIDModel):
    siglas = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=150)

    class Meta:
        db_table = "instituciones"
        ordering = ["siglas"]

    def __str__(self) -> str:
        return self.siglas


class CategoriaTramite(TimeStampedUUIDModel):
    nombre = models.CharField(max_length=60, unique=True)

    class Meta:
        db_table = "categorias_tramite"
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre