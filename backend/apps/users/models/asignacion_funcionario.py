from django.db import models
from django.db.models import Q
from apps.core.models import TimeStampedUUIDModel
from .perfil import Perfil
from .rol_funcionario import RolFuncionario


class AsignacionFuncionario(TimeStampedUUIDModel):
    perfil = models.ForeignKey(
        Perfil,
        on_delete=models.CASCADE,
        related_name="asignaciones_funcionario",
    )
    institucion = models.ForeignKey(
        "instituciones.Institucion",
        on_delete=models.PROTECT,
        related_name="funcionarios",
    )
    sede = models.ForeignKey(
        "instituciones.Sede",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="funcionarios",
    )
    rol = models.ForeignKey(
        RolFuncionario,
        on_delete=models.PROTECT,
        related_name="asignaciones",
    )
    codigo_empleado = models.CharField(max_length=40, blank=True, default="")
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = '"identidad"."asignaciones_funcionario"'
        ordering = ["-activo", "institucion__siglas"]
        constraints = [
            models.UniqueConstraint(
                fields=["perfil", "institucion"],
                condition=Q(activo=True),
                name="unique_asignacion_activa_perfil_institucion",
            )
        ]

    def __str__(self) -> str:
        estado = "ACTIVO" if self.activo else "INACTIVO"
        return f"{self.perfil.nombre_mostrar} · {self.institucion.siglas} ({self.rol.codigo}) [{estado}]"
