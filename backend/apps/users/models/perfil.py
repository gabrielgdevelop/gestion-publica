from datetime import date
from django.conf import settings
from django.db import models
from apps.core.models import TimeStampedModel
from .catalogos_identidad import Sexo
from .direccion import Direccion
from .tipo_documento import TipoDocumentoIdentidad


class Perfil(TimeStampedModel):
    """Perfil normalizado en 3FN.

    - El tipo de persona se deriva estrictamente de `tipo_documento.tipo_persona` (cero dependencia transitiva).
    - `denominacion_principal` / `denominacion_secundaria` unifican nombres/apellidos (Natural)
      y razón social/firma personal (Organización) en exactamente 2 columnas.
    """

    class TipoPersonaCodigo:
        NATURAL = "NATURAL"
        ORGANIZACION = "ORGANIZACION"

    # Compatibilidad con referencias existentes Perfil.TipoPersona.*
    TipoPersona = TipoPersonaCodigo

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="perfil",
    )
    tipo_documento = models.ForeignKey(
        TipoDocumentoIdentidad,
        on_delete=models.PROTECT,
        related_name="perfiles",
    )
    numero_documento = models.CharField(max_length=20)
    denominacion_principal = models.CharField(max_length=150)
    denominacion_secundaria = models.CharField(max_length=150, blank=True, default="")
    rif = models.CharField(max_length=20, blank=True, default="")
    fecha_nacimiento = models.DateField(null=True, blank=True)
    sexo = models.ForeignKey(
        Sexo,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="perfiles",
    )
    identidad_verificada_ocr = models.BooleanField(default=False)
    direccion = models.ForeignKey(
        Direccion,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="perfiles",
    )
    telefono = models.CharField(max_length=30, blank=True, default="")

    class Meta:
        db_table = '"identidad"."perfiles"'
        constraints = [
            models.UniqueConstraint(
                fields=["tipo_documento", "numero_documento"],
                name="unique_documento_perfil",
            )
        ]

    @property
    def tipo_persona(self) -> str:
        return self.tipo_documento.tipo_persona.codigo

    @property
    def es_organizacion(self) -> bool:
        return self.tipo_persona == self.TipoPersonaCodigo.ORGANIZACION

    @property
    def nombres(self) -> str:
        return "" if self.es_organizacion else self.denominacion_principal

    @nombres.setter
    def nombres(self, value: str) -> None:
        self.denominacion_principal = (value or "").strip()

    @property
    def apellidos(self) -> str:
        return "" if self.es_organizacion else self.denominacion_secundaria

    @apellidos.setter
    def apellidos(self, value: str) -> None:
        self.denominacion_secundaria = (value or "").strip()

    @property
    def nombre_organizacion(self) -> str:
        return self.denominacion_principal if self.es_organizacion else ""

    @nombre_organizacion.setter
    def nombre_organizacion(self, value: str) -> None:
        self.denominacion_principal = (value or "").strip()

    @property
    def firma_personal(self) -> str:
        return self.denominacion_secundaria if self.es_organizacion else ""

    @firma_personal.setter
    def firma_personal(self, value: str) -> None:
        self.denominacion_secundaria = (value or "").strip()

    @property
    def sexo_codigo(self) -> str:
        return self.sexo.codigo if self.sexo_id and self.sexo else ""

    @property
    def nombre_mostrar(self) -> str:
        if self.es_organizacion:
            return self.denominacion_principal or self.denominacion_secundaria
        return f"{self.denominacion_principal} {self.denominacion_secundaria}".strip()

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
        if self.sexo_codigo == "F":
            return e >= 55
        return e >= 60

    def __str__(self) -> str:
        return f"{self.documento_formateado} · {self.nombre_mostrar}"
