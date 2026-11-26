from django.db import models
from apps.core.models import TimeStampedUUIDModel


class RolFuncionario(TimeStampedUUIDModel):
    codigo = models.CharField(max_length=40, unique=True)
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, default="")
    puede_aprobar_docs = models.BooleanField(default=False)
    puede_emitir_resolucion = models.BooleanField(default=False)
    puede_versionar_tramites = models.BooleanField(default=False)

    class Meta:
        db_table = '"identidad"."roles_funcionario"'
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} · {self.nombre}"
