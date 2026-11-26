from django.db import models
from apps.core.models import TimeStampedUUIDModel
from .recaudo import Requisito
from .tramite import TipoTramite


class ReglaCondicional(TimeStampedUUIDModel):
    tipo_tramite = models.ForeignKey(
        TipoTramite,
        on_delete=models.CASCADE,
        related_name="reglas",
    )
    clave = models.SlugField(max_length=60)
    pregunta = models.CharField(max_length=240)
    orden = models.PositiveSmallIntegerField(default=1)

    class Meta:
        db_table = '"catalogo"."reglas_condicionales"'
        ordering = ["orden"]
        constraints = [
            models.UniqueConstraint(
                fields=["tipo_tramite", "clave"],
                name="unique_clave_regla_tramite",
            )
        ]

    def __str__(self) -> str:
        return f"{self.tipo_tramite.slug} · {self.clave}"


class OpcionRegla(TimeStampedUUIDModel):
    regla = models.ForeignKey(
        ReglaCondicional,
        on_delete=models.CASCADE,
        related_name="opciones",
    )
    valor = models.CharField(max_length=50)
    etiqueta = models.CharField(max_length=140)
    orden = models.PositiveSmallIntegerField(default=1)

    class Meta:
        db_table = '"catalogo"."opciones_regla"'
        ordering = ["orden"]
        constraints = [
            models.UniqueConstraint(
                fields=["regla", "valor"],
                name="unique_valor_por_regla",
            )
        ]

    def __str__(self) -> str:
        return f"{self.regla.clave}={self.valor}"


class TramiteRequisito(TimeStampedUUIDModel):
    """Puente N:M. Si opcion_activadora es NULL, el requisito aplica a todo caso del trámite."""

    tipo_tramite = models.ForeignKey(
        TipoTramite,
        on_delete=models.CASCADE,
        related_name="tramite_requisitos",
    )
    requisito = models.ForeignKey(
        Requisito,
        on_delete=models.PROTECT,
        related_name="en_tramites",
    )
    opcion_activadora = models.ForeignKey(
        OpcionRegla,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="requisitos_activados",
    )
    es_obligatorio = models.BooleanField(default=True)

    class Meta:
        db_table = '"catalogo"."tramite_requisitos"'
        constraints = [
            models.UniqueConstraint(
                fields=["tipo_tramite", "requisito", "opcion_activadora"],
                name="unique_requisito_condicion_tramite",
            )
        ]

    def __str__(self) -> str:
        condicion = str(self.opcion_activadora) if self.opcion_activadora else "BASE"
        return f"{self.tipo_tramite.slug} · {self.requisito.nombre} ({condicion})"


class ConceptoPago(TimeStampedUUIDModel):
    """Aranceles, tasas o exoneraciones base o activadas por una OpcionRegla."""

    tipo_tramite = models.ForeignKey(
        TipoTramite,
        on_delete=models.CASCADE,
        related_name="conceptos_pago",
    )
    opcion_activadora = models.ForeignKey(
        OpcionRegla,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="conceptos_pago_activados",
    )
    codigo = models.CharField(max_length=50)
    nombre = models.CharField(max_length=160)
    monto = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    moneda = models.CharField(max_length=12, default="VES")
    es_exoneracion = models.BooleanField(default=False)

    class Meta:
        db_table = '"catalogo"."conceptos_pago"'
        ordering = ["codigo"]
        constraints = [
            models.UniqueConstraint(
                fields=["tipo_tramite", "codigo"],
                name="unique_concepto_pago_por_tramite",
            )
        ]

    def __str__(self) -> str:
        return f"{self.tipo_tramite.slug} · {self.nombre} ({self.monto} {self.moneda})"
