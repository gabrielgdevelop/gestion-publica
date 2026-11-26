from django.db import models
from apps.core.models import TimeStampedUUIDModel
from apps.instituciones.models import Institucion


class TipoRecaudo(TimeStampedUUIDModel):
    codigo = models.CharField(max_length=40, unique=True)
    nombre = models.CharField(max_length=120)
    vigencia_dias = models.PositiveIntegerField(null=True, blank=True)
    requiere_vencimiento = models.BooleanField(default=False)

    class Meta:
        db_table = '"catalogo"."tipos_recaudo"'
        ordering = ["nombre"]

    def __str__(self) -> str:
        return f"{self.codigo} · {self.nombre}"


class Requisito(TimeStampedUUIDModel):
    tipo_recaudo = models.ForeignKey(
        TipoRecaudo,
        on_delete=models.PROTECT,
        related_name="requisitos",
    )
    institucion_emisora = models.ForeignKey(
        Institucion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="requisitos_emitidos",
    )
    nombre = models.CharField(max_length=180, unique=True)
    descripcion = models.TextField()
    formatos_permitidos = models.CharField(max_length=80, default="PDF,JPG,PNG")
    tamano_max_mb = models.PositiveSmallIntegerField(default=5)

    class Meta:
        db_table = '"catalogo"."requisitos"'
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre
