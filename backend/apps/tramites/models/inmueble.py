from django.db import models
from django.db.models import Q
from apps.core.models import TimeStampedUUIDModel
from apps.users.models import Direccion, Perfil


class Inmueble(TimeStampedUUIDModel):
    class TipoInmueble(models.TextChoices):
        VIVIENDA = "VIVIENDA", "Vivienda"
        LOCAL_COMERCIAL = "LOCAL_COMERCIAL", "Local Comercial"
        TERRENO = "TERRENO", "Terreno"
        OFICINA = "OFICINA", "Oficina"

    direccion = models.ForeignKey(
        Direccion,
        on_delete=models.PROTECT,
        related_name="inmuebles",
    )
    propietario_perfil = models.ForeignKey(
        Perfil,
        on_delete=models.PROTECT,
        related_name="inmuebles",
    )
    tipo_inmueble = models.CharField(
        max_length=30,
        choices=TipoInmueble.choices,
        default=TipoInmueble.VIVIENDA,
    )
    ficha_catastral = models.CharField(max_length=80, null=True, blank=True)
    matricula_registral = models.CharField(max_length=80, blank=True, default="")
    area_terreno_m2 = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    area_construccion_m2 = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    class Meta:
        db_table = '"expedientes"."inmuebles"'
        ordering = ["-creado_en"]
        constraints = [
            models.UniqueConstraint(
                fields=["ficha_catastral"],
                condition=Q(ficha_catastral__isnull=False) & ~Q(ficha_catastral=""),
                name="unique_ficha_catastral_no_nula",
            )
        ]

    def __str__(self) -> str:
        ref = self.ficha_catastral or self.matricula_registral or str(self.id)[:8]
        return f"{self.get_tipo_inmueble_display()} · {ref}"
