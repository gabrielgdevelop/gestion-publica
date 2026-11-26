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


class CampoRecaudo(TimeStampedUUIDModel):
    """Atributos dinámicos normalizados por tipo de recaudo (evita crear tablas por institución o documento)."""

    class TipoDato(models.TextChoices):
        TEXTO = "TEXTO", "Texto"
        CODIGO = "CODIGO", "Código / Registro"
        NUMERO = "NUMERO", "Número"
        FECHA = "FECHA", "Fecha"

    tipo_recaudo = models.ForeignKey(
        TipoRecaudo,
        on_delete=models.CASCADE,
        related_name="campos",
    )
    clave = models.SlugField(max_length=50)
    etiqueta = models.CharField(max_length=120)
    tipo_dato = models.CharField(max_length=20, choices=TipoDato.choices, default=TipoDato.TEXTO)
    requerido = models.BooleanField(default=False)
    regex_validacion = models.CharField(max_length=120, blank=True, default="")
    orden = models.PositiveSmallIntegerField(default=1)

    class Meta:
        db_table = '"catalogo"."campos_recaudo"'
        ordering = ["orden", "clave"]
        constraints = [
            models.UniqueConstraint(
                fields=["tipo_recaudo", "clave"],
                name="unique_campo_por_tipo_recaudo",
            )
        ]

    def __str__(self) -> str:
        return f"{self.tipo_recaudo.codigo}.{self.clave}"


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
