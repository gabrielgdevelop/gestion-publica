from django.db import models
from apps.core.models import TimeStampedUUIDModel


class CategoriaTramite(TimeStampedUUIDModel):
    nombre = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True)
    icono = models.CharField(max_length=60, blank=True, default="")

    class Meta:
        db_table = '"catalogo"."categorias_tramite"'
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre
