from django.db import models
from apps.core.models import TimeStampedUUIDModel
from apps.instituciones.models import Institucion
from .categoria import CategoriaTramite


class TipoTramite(TimeStampedUUIDModel):
    institucion = models.ForeignKey(
        Institucion,
        on_delete=models.PROTECT,
        related_name="tramites",
    )
    categoria = models.ForeignKey(
        CategoriaTramite,
        on_delete=models.PROTECT,
        related_name="tramites",
    )
    titulo = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, unique=True)
    descripcion_corta = models.TextField()
    tiempo_estimado = models.CharField(max_length=80)
    costo_base = models.CharField(max_length=80, default="Exonerado")
    vigencia = models.CharField(max_length=80)
    canal = models.CharField(max_length=60)
    # requiere_inmueble = models.BooleanField(default=False)  # [FASE 2]
    requiere_cita = models.BooleanField(default=True)
    version = models.CharField(max_length=20, default="v1.0")
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = '"catalogo"."tipo_tramites"'
        ordering = ["titulo"]

    def __str__(self) -> str:
        return f"{self.institucion.siglas} - {self.titulo} ({self.version})"
