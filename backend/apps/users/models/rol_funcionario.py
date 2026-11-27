from django.db import models
from apps.core.models import TimeStampedModel


class RolFuncionario(TimeStampedModel):
    """Matriz RBAC oficial de 8 roles (Sección 7.1 Especificación Maestra)."""

    codigo = models.CharField(max_length=40, unique=True)
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, default="")
    puede_aprobar_docs = models.BooleanField(default=False)
    puede_emitir_resolucion = models.BooleanField(default=False)
    puede_versionar_tramites = models.BooleanField(default=False)
    puede_autogestion_ejecutiva = models.BooleanField(default=False)
    solo_lectura_auditoria = models.BooleanField(default=False)
    es_ministro_master = models.BooleanField(default=False)
    puede_gestionar_sedes = models.BooleanField(default=False)

    class Meta:
        db_table = '"identidad"."roles_funcionario"'
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} · {self.nombre}"
