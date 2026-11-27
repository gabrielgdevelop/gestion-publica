from django.db import models
from apps.core.models import TimeStampedModel


class TipoCobro(TimeStampedModel):
    """Catálogo fijo de modalidades arancelarias de un trámite."""

    codigo = models.CharField(max_length=30, unique=True)
    nombre = models.CharField(max_length=100)

    class Meta:
        db_table = '"catalogo"."tipos_cobro"'
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} · {self.nombre}"


class CanalAtencion(TimeStampedModel):
    """Catálogo fijo de canales de atención para trámites (elimina texto repetido)."""

    codigo = models.CharField(max_length=40, unique=True)
    nombre = models.CharField(max_length=100)

    class Meta:
        db_table = '"catalogo"."canales_atencion"'
        ordering = ["codigo"]

    def __str__(self) -> str:
        return self.nombre


class TipoDatoCampo(TimeStampedModel):
    """Catálogo fijo de tipos de dato para campos dinámicos de recaudo."""

    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=60)

    class Meta:
        db_table = '"catalogo"."tipos_dato_campo"'
        ordering = ["codigo"]

    def __str__(self) -> str:
        return self.nombre


class TipoDependencia(TimeStampedModel):
    """Catálogo fijo de tipos de dependencia entre trámites (DAG)."""

    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=80)

    class Meta:
        db_table = '"catalogo"."tipos_dependencia"'
        ordering = ["codigo"]

    def __str__(self) -> str:
        return self.nombre


class EstadoCita(TimeStampedModel):
    """Catálogo fijo de estados para citas presenciales en taquilla."""

    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=60)

    class Meta:
        db_table = '"expedientes"."estados_cita"'
        ordering = ["codigo"]

    def __str__(self) -> str:
        return self.nombre


class TipoVerificacion(TimeStampedModel):
    """Catálogo fijo de tipos de verificación registral/documental."""

    codigo = models.CharField(max_length=32, unique=True)
    nombre = models.CharField(max_length=100)

    class Meta:
        db_table = '"verificaciones"."tipos_verificacion"'
        ordering = ["codigo"]

    def __str__(self) -> str:
        return self.nombre


class ResultadoVerificacion(TimeStampedModel):
    """Catálogo fijo de resultados de verificación."""

    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=60)

    class Meta:
        db_table = '"verificaciones"."resultados_verificacion"'
        ordering = ["codigo"]

    def __str__(self) -> str:
        return self.nombre


class TipoCertificado(TimeStampedModel):
    """Catálogo fijo de tipos de certificado/comprobante emitidos."""

    codigo = models.CharField(max_length=32, unique=True)
    nombre = models.CharField(max_length=100)

    class Meta:
        db_table = '"verificaciones"."tipos_certificado"'
        ordering = ["codigo"]

    def __str__(self) -> str:
        return self.nombre


class TipoAlerta(TimeStampedModel):
    """Catálogo fijo de tipologías de alertas anticorrupción."""

    codigo = models.CharField(max_length=40, unique=True)
    nombre = models.CharField(max_length=120)

    class Meta:
        db_table = '"historial"."tipos_alerta"'
        ordering = ["codigo"]

    def __str__(self) -> str:
        return self.nombre


class SeveridadAlerta(TimeStampedModel):
    """Catálogo fijo de niveles de severidad para alertas anticorrupción."""

    codigo = models.CharField(max_length=16, unique=True)
    nombre = models.CharField(max_length=40)
    orden = models.PositiveSmallIntegerField(default=1)

    class Meta:
        db_table = '"historial"."severidades_alerta"'
        ordering = ["orden"]

    def __str__(self) -> str:
        return self.nombre
