from django.conf import settings
from django.db import models
from apps.core.models import TimeStampedUUIDModel
from .direccion import Direccion
from .tipo_documento import TipoDocumentoIdentidad


class Perfil(TimeStampedUUIDModel):
    class TipoPersona(models.TextChoices):
        NATURAL = "NATURAL", "Persona Natural"
        ORGANIZACION = "ORGANIZACION", "Organización"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="perfil",
    )
    tipo_persona = models.CharField(
        max_length=20,
        choices=TipoPersona.choices,
        default=TipoPersona.NATURAL,
    )
    tipo_documento = models.ForeignKey(
        TipoDocumentoIdentidad,
        on_delete=models.PROTECT,
        related_name="perfiles",
    )
    numero_documento = models.CharField(max_length=20)
    direccion = models.ForeignKey(
        Direccion,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="perfiles",
    )
    telefono = models.CharField(max_length=30, blank=True, default="")

    nombres = models.CharField(max_length=100, blank=True)
    apellidos = models.CharField(max_length=100, blank=True)
    nombre_organizacion = models.CharField(max_length=150, blank=True)
    firma_personal = models.CharField(max_length=150, blank=True)

    class Meta:
        db_table = '"identidad"."perfiles"'
        constraints = [
            models.UniqueConstraint(
                fields=["tipo_documento", "numero_documento"],
                name="unique_documento_perfil",
            )
        ]

    @property
    def nombre_mostrar(self) -> str:
        if self.tipo_persona == self.TipoPersona.ORGANIZACION:
            return self.nombre_organizacion or self.firma_personal
        return f"{self.nombres} {self.apellidos}".strip()

    @property
    def documento_formateado(self) -> str:
        return f"{self.tipo_documento.codigo}-{self.numero_documento}"

    def __str__(self) -> str:
        return f"{self.documento_formateado} · {self.nombre_mostrar}"
