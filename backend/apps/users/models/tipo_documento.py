from django.db import models
from apps.core.models import TimeStampedModel
from .catalogos_identidad import TipoPersona


class TipoDocumentoIdentidad(TimeStampedModel):
    """Catálogo fijo de prefijos de documento venezolano (V, E, P, J, G) vinculados a TipoPersona."""

    codigo = models.CharField(max_length=5, unique=True)
    nombre = models.CharField(max_length=80)
    regex_validacion = models.CharField(max_length=120, default=r"^\d{6,15}$")
    tipo_persona = models.ForeignKey(
        TipoPersona,
        on_delete=models.PROTECT,
        related_name="tipos_documento",
    )
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = '"identidad"."tipos_documento_identidad"'
        ordering = ["codigo"]

    @property
    def aplica_a(self) -> str:
        return self.tipo_persona.codigo

    def __str__(self) -> str:
        return f"{self.codigo} - {self.nombre} ({self.tipo_persona.codigo})"


TipoDocumento = TipoDocumentoIdentidad
