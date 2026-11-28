"""Tablas históricas append-only (inmutables) para auditoría temporal completa en esquema `historial`."""

from django.core.exceptions import PermissionDenied
from django.db import models
from apps.core.models import ImmutableQuerySet
from apps.instituciones.models import Institucion, Sede
from apps.users.models import AsignacionFuncionario, Direccion, Perfil, RolFuncionario, TipoDocumentoIdentidad
from .catalogos_fijos import BloqueHorario, CanalAtencion, EstadoCita, TipoCobro, VigenciaTramite
from .estado import EstadoDocumento
from .expediente import CitaTaquilla, DocumentoSolicitud
from .tramite import TipoTramite


class _AppendOnlyHistoricalBase(models.Model):
    """Base inmutable para todas las tablas de trazabilidad histórica temporal."""

    id = models.BigAutoField(primary_key=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    objects = ImmutableQuerySet.as_manager()

    class Meta:
        abstract = True
        ordering = ["creado_en"]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise PermissionDenied(f"{self.__class__.__name__} es inmutable (append-only).")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionDenied(f"{self.__class__.__name__} no puede eliminarse (append-only).")


class HistorialEstadosDocumento(_AppendOnlyHistoricalBase):
    """Registra cada cambio de estado y revisión de un DocumentoSolicitud."""

    documento = models.ForeignKey(
        DocumentoSolicitud,
        on_delete=models.CASCADE,
        related_name="historial_estados",
    )
    estado_anterior = models.ForeignKey(
        EstadoDocumento,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="transiciones_doc_salida",
    )
    estado_nuevo = models.ForeignKey(
        EstadoDocumento,
        on_delete=models.PROTECT,
        related_name="transiciones_doc_entrada",
    )
    actor_perfil = models.ForeignKey(
        Perfil,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="revisiones_historicas_documentos",
    )
    observacion = models.TextField(blank=True, default="")

    class Meta(_AppendOnlyHistoricalBase.Meta):
        db_table = '"historial"."historial_estados_documento"'
        indexes = [
            models.Index(fields=["documento", "creado_en"], name="idx_hist_doc_fecha"),
        ]


class HistorialEstadosCita(_AppendOnlyHistoricalBase):
    """Registra cada programación, reprogramación o atención de una CitaTaquilla."""

    cita = models.ForeignKey(
        CitaTaquilla,
        on_delete=models.CASCADE,
        related_name="historial_estados",
    )
    estado_anterior = models.ForeignKey(
        EstadoCita,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="transiciones_cita_salida",
    )
    estado_nuevo = models.ForeignKey(
        EstadoCita,
        on_delete=models.PROTECT,
        related_name="transiciones_cita_entrada",
    )
    sede = models.ForeignKey(
        Sede,
        on_delete=models.PROTECT,
        related_name="historial_citas",
    )
    fecha = models.DateField()
    bloque_horario = models.ForeignKey(
        BloqueHorario,
        on_delete=models.PROTECT,
        related_name="historial_citas",
    )
    actor_perfil = models.ForeignKey(
        Perfil,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="historial_citas_atendidas",
    )
    observacion = models.TextField(blank=True, default="")

    class Meta(_AppendOnlyHistoricalBase.Meta):
        db_table = '"historial"."historial_estados_cita"'
        indexes = [
            models.Index(fields=["cita", "creado_en"], name="idx_hist_cita_fecha"),
        ]


class HistorialPerfiles(_AppendOnlyHistoricalBase):
    """Snapshot temporal inmutable de cambios sobre identidad.perfiles."""

    perfil = models.ForeignKey(
        Perfil,
        on_delete=models.CASCADE,
        related_name="historial_cambios",
    )
    tipo_documento = models.ForeignKey(
        TipoDocumentoIdentidad,
        on_delete=models.PROTECT,
        related_name="historial_perfiles",
    )
    numero_documento = models.CharField(max_length=20)
    denominacion_principal = models.CharField(max_length=150)
    denominacion_secundaria = models.CharField(max_length=150, blank=True, default="")
    rif = models.CharField(max_length=20, blank=True, default="")
    telefono = models.CharField(max_length=30, blank=True, default="")
    direccion = models.ForeignKey(
        Direccion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="historial_perfiles",
    )
    identidad_verificada_ocr = models.BooleanField(default=False)
    motivo_cambio = models.CharField(max_length=120, default="ACTUALIZACION")

    class Meta(_AppendOnlyHistoricalBase.Meta):
        db_table = '"historial"."historial_perfiles"'
        indexes = [
            models.Index(fields=["perfil", "creado_en"], name="idx_hist_perfil_fecha"),
        ]


class HistorialAsignacionesFuncionario(_AppendOnlyHistoricalBase):
    """Snapshot temporal inmutable de cambios de rol, sede, ente o vigencia de un funcionario."""

    asignacion = models.ForeignKey(
        AsignacionFuncionario,
        on_delete=models.CASCADE,
        related_name="historial_cambios",
    )
    perfil = models.ForeignKey(
        Perfil,
        on_delete=models.PROTECT,
        related_name="historial_asignaciones",
    )
    institucion = models.ForeignKey(
        Institucion,
        on_delete=models.PROTECT,
        related_name="historial_asignaciones",
    )
    sede = models.ForeignKey(
        Sede,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="historial_asignaciones",
    )
    rol = models.ForeignKey(
        RolFuncionario,
        on_delete=models.PROTECT,
        related_name="historial_asignaciones",
    )
    codigo_empleado = models.CharField(max_length=40, blank=True, default="")
    activo = models.BooleanField(default=True)
    motivo_cambio = models.CharField(max_length=120, default="ASIGNACION")

    class Meta(_AppendOnlyHistoricalBase.Meta):
        db_table = '"historial"."historial_asignaciones_funcionario"'
        indexes = [
            models.Index(fields=["asignacion", "creado_en"], name="idx_hist_asig_fecha"),
        ]


class HistorialTipoTramites(_AppendOnlyHistoricalBase):
    """Snapshot temporal inmutable de cada versión, arancel o cambio de un TipoTramite."""

    tipo_tramite = models.ForeignKey(
        TipoTramite,
        on_delete=models.CASCADE,
        related_name="historial_versiones",
    )
    version = models.CharField(max_length=20)
    titulo = models.CharField(max_length=180)
    tipo_cobro = models.ForeignKey(
        TipoCobro,
        on_delete=models.PROTECT,
        related_name="historial_tramites",
    )
    monto_base_usd = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    canal = models.ForeignKey(
        CanalAtencion,
        on_delete=models.PROTECT,
        related_name="historial_tramites",
    )
    vigencia = models.ForeignKey(
        VigenciaTramite,
        on_delete=models.PROTECT,
        related_name="historial_tramites",
    )
    requiere_cita = models.BooleanField(default=True)
    activo = models.BooleanField(default=True)
    motivo_cambio = models.CharField(max_length=120, default="VERSIONADO")

    class Meta(_AppendOnlyHistoricalBase.Meta):
        db_table = '"historial"."historial_tipo_tramites"'
        indexes = [
            models.Index(fields=["tipo_tramite", "creado_en"], name="idx_hist_tramite_fecha"),
        ]
