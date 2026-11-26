import os
import uuid
from django.db import models
from apps.core.models import TimeStampedUUIDModel
from apps.instituciones.models import Institucion, Sede
from apps.users.models import Perfil
from .estado import EstadoDocumento, EstadoSolicitud
from .inmueble import Inmueble
from .recaudo import Requisito
from .tramite import TipoTramite


def ruta_documento_segura(instance: "DocumentoSolicitud", filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    return f"expedientes/{instance.solicitud.id}/{uuid.uuid4()}{ext}"


class SolicitudTramite(TimeStampedUUIDModel):
    codigo_expediente = models.CharField(max_length=32, unique=True)
    solicitante_perfil = models.ForeignKey(
        Perfil,
        on_delete=models.CASCADE,
        related_name="solicitudes",
    )
    tipo_tramite = models.ForeignKey(
        TipoTramite,
        on_delete=models.PROTECT,
        related_name="solicitudes",
    )
    version_tramite = models.CharField(max_length=20)
    estado_actual = models.ForeignKey(
        EstadoSolicitud,
        on_delete=models.PROTECT,
        related_name="solicitudes",
    )
    sede_asignada = models.ForeignKey(
        Sede,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="solicitudes",
    )
    inmueble = models.ForeignKey(
        Inmueble,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="solicitudes",
    )
    respuestas_reglas = models.JSONField(default=dict)
    qr_token_hash = models.CharField(max_length=64, unique=True)

    class Meta:
        db_table = '"expedientes"."solicitudes_tramite"'
        ordering = ["-creado_en"]

    def __str__(self) -> str:
        return f"{self.codigo_expediente} · {self.tipo_tramite.slug} [{self.estado_actual.codigo}]"


class DocumentoSolicitud(TimeStampedUUIDModel):
    solicitud = models.ForeignKey(
        SolicitudTramite,
        on_delete=models.CASCADE,
        related_name="documentos",
    )
    requisito = models.ForeignKey(
        Requisito,
        on_delete=models.PROTECT,
        related_name="documentos_solicitud",
    )
    estado = models.ForeignKey(
        EstadoDocumento,
        on_delete=models.PROTECT,
        related_name="documentos",
    )
    archivo = models.FileField(upload_to=ruta_documento_segura, null=True, blank=True)
    nombre_original = models.CharField(max_length=200, blank=True, default="")
    tamano_bytes = models.PositiveIntegerField(default=0)
    sha256_hash = models.CharField(max_length=64, blank=True, default="")
    fecha_emision_doc = models.DateField(null=True, blank=True)
    fecha_vencimiento_doc = models.DateField(null=True, blank=True)
    observacion_revision = models.TextField(blank=True, default="")
    revisado_por_perfil = models.ForeignKey(
        Perfil,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="documentos_revisados",
    )

    class Meta:
        db_table = '"expedientes"."documentos_solicitud"'
        ordering = ["requisito__nombre"]
        constraints = [
            models.UniqueConstraint(
                fields=["solicitud", "requisito"],
                name="unique_requisito_por_solicitud",
            )
        ]

    def __str__(self) -> str:
        return f"{self.solicitud.codigo_expediente} · {self.requisito.nombre} [{self.estado.codigo}]"


class HistorialEstadosSolicitud(TimeStampedUUIDModel):
    """Registro inmutable de cada transición del expediente para tracking en tiempo real."""

    solicitud = models.ForeignKey(
        SolicitudTramite,
        on_delete=models.CASCADE,
        related_name="historial_estados",
    )
    estado_anterior = models.ForeignKey(
        EstadoSolicitud,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="transiciones_salida",
    )
    estado_nuevo = models.ForeignKey(
        EstadoSolicitud,
        on_delete=models.PROTECT,
        related_name="transiciones_entrada",
    )
    actor_perfil = models.ForeignKey(
        Perfil,
        on_delete=models.PROTECT,
        related_name="acciones_expedientes",
    )
    institucion = models.ForeignKey(
        Institucion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="movimientos_expedientes",
    )
    observacion = models.TextField(blank=True, default="")

    class Meta:
        db_table = '"expedientes"."historial_estados_solicitud"'
        ordering = ["creado_en"]

    def __str__(self) -> str:
        prev = self.estado_anterior.codigo if self.estado_anterior else "INICIO"
        return f"{self.solicitud.codigo_expediente}: {prev} -> {self.estado_nuevo.codigo}"


class CitaTaquilla(TimeStampedUUIDModel):
    class EstadoCita(models.TextChoices):
        PROGRAMADA = "PROGRAMADA", "Programada"
        ATENDIDA = "ATENDIDA", "Atendida"
        NO_ASISTIO = "NO_ASISTIO", "No asistió"
        REPROGRAMADA = "REPROGRAMADA", "Reprogramada"

    solicitud = models.OneToOneField(
        SolicitudTramite,
        on_delete=models.CASCADE,
        related_name="cita_taquilla",
    )
    sede = models.ForeignKey(
        Sede,
        on_delete=models.PROTECT,
        related_name="citas",
    )
    fecha = models.DateField()
    bloque_horario = models.CharField(max_length=40)
    estado_cita = models.CharField(
        max_length=20,
        choices=EstadoCita.choices,
        default=EstadoCita.PROGRAMADA,
    )
    atendido_por_perfil = models.ForeignKey(
        Perfil,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="citas_atendidas",
    )

    class Meta:
        db_table = '"expedientes"."citas_taquilla"'
        ordering = ["fecha", "bloque_horario"]

    def __str__(self) -> str:
        return f"{self.solicitud.codigo_expediente} · {self.sede.nombre} ({self.fecha} {self.bloque_horario})"
