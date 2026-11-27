from django.db import models
from apps.core.models import TimeStampedModel


class Permiso(TimeStampedModel):
    """Catálogo fijo de permisos atómicos del sistema RBAC (separado de roles)."""

    codigo = models.CharField(max_length=50, unique=True)
    nombre = models.CharField(max_length=120)
    descripcion = models.TextField(blank=True, default="")

    class Meta:
        db_table = '"identidad"."permisos"'
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} · {self.nombre}"


class RolFuncionario(TimeStampedModel):
    """Catálogo de roles institucionales; sus permisos viven exclusivamente en la relación N:M `roles_permisos`."""

    codigo = models.CharField(max_length=40, unique=True)
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, default="")
    permisos = models.ManyToManyField(
        Permiso,
        through="RolPermiso",
        related_name="roles",
        blank=True,
    )

    class Meta:
        db_table = '"identidad"."roles_funcionario"'
        ordering = ["codigo"]

    @property
    def codigos_permisos(self) -> set[str]:
        if hasattr(self, "_prefetched_objects_cache") and "permisos" in self._prefetched_objects_cache:
            return {p.codigo for p in self._prefetched_objects_cache["permisos"]}
        return set(self.permisos.values_list("codigo", flat=True))

    def tiene_permiso(self, codigo_permiso: str) -> bool:
        return codigo_permiso in self.codigos_permisos

    @property
    def puede_aprobar_docs(self) -> bool:
        return self.tiene_permiso("APROBAR_DOCS")

    @property
    def puede_emitir_resolucion(self) -> bool:
        return self.tiene_permiso("EMITIR_RESOLUCION")

    @property
    def puede_versionar_tramites(self) -> bool:
        return self.tiene_permiso("VERSIONAR_TRAMITES")

    @property
    def puede_autogestion_ejecutiva(self) -> bool:
        return self.tiene_permiso("AUTOGESTION_EJECUTIVA")

    @property
    def solo_lectura_auditoria(self) -> bool:
        return self.tiene_permiso("SOLO_LECTURA_AUDITORIA")

    @property
    def es_ministro_master(self) -> bool:
        return self.tiene_permiso("MINISTRO_MASTER")

    @property
    def puede_gestionar_sedes(self) -> bool:
        return self.tiene_permiso("GESTIONAR_SEDES")

    def __str__(self) -> str:
        return f"{self.codigo} · {self.nombre}"


class RolPermiso(TimeStampedModel):
    """Tabla intermedia explícita N:M entre roles_funcionario y permisos."""

    rol = models.ForeignKey(
        RolFuncionario,
        on_delete=models.CASCADE,
        related_name="rol_permisos",
    )
    permiso = models.ForeignKey(
        Permiso,
        on_delete=models.PROTECT,
        related_name="rol_permisos",
    )

    class Meta:
        db_table = '"identidad"."roles_permisos"'
        constraints = [
            models.UniqueConstraint(
                fields=["rol", "permiso"],
                name="uq_rol_permiso",
            )
        ]

    def __str__(self) -> str:
        return f"{self.rol.codigo} -> {self.permiso.codigo}"
