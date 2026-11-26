from django.db import models
from apps.core.models import TimeStampedUUIDModel
from .tramite import TipoTramite


class ReglaCondicional(TimeStampedUUIDModel):
    tipo_tramite = models.ForeignKey(TipoTramite, on_delete=models.CASCADE, related_name="reglas")
    clave = models.SlugField(max_length=60)
    pregunta = models.CharField(max_length=220)
    orden = models.PositiveSmallIntegerField(default=1)

    class Meta:
        db_table = "reglas_condicionales"
        ordering = ["orden"]
        constraints = [
            models.UniqueConstraint(fields=["tipo_tramite", "clave"], name="unique_clave_regla_tramite")
        ]

    def __str__(self) -> str:
        return f"{self.tipo_tramite.slug} · {self.clave}"


class OpcionRegla(TimeStampedUUIDModel):
    regla = models.ForeignKey(ReglaCondicional, on_delete=models.CASCADE, related_name="opciones")
    valor = models.CharField(max_length=40)
    etiqueta = models.CharField(max_length=120)
    orden = models.PositiveSmallIntegerField(default=1)

    class Meta:
        db_table = "opciones_regla"
        ordering = ["orden"]
        constraints = [
            models.UniqueConstraint(fields=["regla", "valor"], name="unique_valor_por_regla")
        ]

    def __str__(self) -> str:
        return f"{self.regla.clave}={self.valor}"