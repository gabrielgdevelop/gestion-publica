from datetime import date
from django.conf import settings
from django.db import models
from apps.core.models import TimeStampedModel
from .direccion import Direccion
from .tipo_documento import TipoDocumentoIdentidad


class Perfil(TimeStampedModel):
    class TipoPersona(models.TextChoices):
        NATURAL = "NATURAL", "Persona Natural"
        ORGANIZACION = "ORGANIZACION", "Organización"

    class Sexo(models.TextChoices):
        MASCULINO = "M", "Masculino"
        FEMENINO = "F", "Femenino"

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
    rif = models.CharField(max_length=20, blank=True, default="")
    fecha_nacimiento = models.DateField(null=True, blank=True)
    sexo = models.CharField(max_length=1, choices=Sexo.choices, blank=True, default="")
    identidad_verificada_ocr = models.BooleanField(default=False)
    ocr_confianza = models.FloatField(default=0.0)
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

    @property
    def edad(self) -> int | None:
        if not self.fecha_nacimiento:
            return None
        hoy = date.today()
        return (
            hoy.year
            - self.fecha_nacimiento.year
            - ((hoy.month, hoy.day) < (self.fecha_nacimiento.month, self.fecha_nacimiento.day))
        )

    @property
    def rango_edad_legal(self) -> str:
        e = self.edad
        if e is None:
            return "18+"
        if e <= 8:
            return "0-8"
        if e <= 15:
            return "9-15"
        if e <= 17:
            return "16-17"
        return "18+"

    @property
    def es_adulto_mayor(self) -> bool:
        """Ley Orgánica para la Atención y Desarrollo Integral de las Personas Adultas Mayores: F>=55, M>=60."""
        e = self.edad
        if e is None:
            return False
        if self.sexo == self.Sexo.FEMENINO:
            return e >= 55
        return e >= 60

    def __str__(self) -> str:
        return f"{self.documento_formateado} · {self.nombre_mostrar}"
