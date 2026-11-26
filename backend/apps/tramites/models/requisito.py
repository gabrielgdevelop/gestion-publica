from django.db import models
from apps.core.models import TimeStampedUUIDModel
from apps.instituciones.models import Institucion
from .regla import OpcionRegla
from .tramite import TipoTramite


class Requisito(TimeStampedUUIDModel):
    nombre = models.CharField(max_length=160, unique=True)
    descripcion = models.TextField()
    institucion_emisora = models.ForeignKey(
        Institucion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="requisitos_emitidos",
    )

    class Meta:
        db_table = "requisitos"
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre


class TramiteRequisito(TimeStampedUUIDModel):
    """Tabla puente N:M. Si opcion_activadora es NULL, aplica a todos los casos del trámite."""
    tipo_tramite = models.ForeignKey(TipoTramite, on_delete=models.CASCADE, related_name="tramite_requisitos")
    requisito = models.ForeignKey(Requisito, on_delete=models.PROTECT, related_name="en_tramites")
    opcion_activadora = models.ForeignKey(
        OpcionRegla,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="requisitos_activados",
    )

    class Meta:
        db_table = "tramite_requisitos"
        constraints = [
            models.UniqueConstraint(
                fields=["tipo_tramite", "requisito", "opcion_activadora"],
                name="unique_requisito_condicion_tramite",
            )
        ]