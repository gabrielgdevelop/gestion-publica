from django.db import models
from apps.core.models import TimeStampedUUIDModel


class TipoDocumentoIdentidad(TimeStampedUUIDModel):
    class AplicaA(models.TextChoices):
        NATURAL = "NATURAL", "Persona Natural"
        ORGANIZACION = "ORGANIZACION", "Organización"
        AMBOS = "AMBOS", "Ambos"

    codigo = models.CharField(max_length=5, unique=True)
    nombre = models.CharField(max_length=80)
    regex_validacion = models.CharField(max_length=120, default=r"^\d{6,15}$")
    aplica_a = models.CharField(
        max_length=20,
        choices=AplicaA.choices,
        default=AplicaA.AMBOS,
    )
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = '"identidad"."tipos_documento_identidad"'
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} - {self.nombre}"


TipoDocumento = TipoDocumentoIdentidad
