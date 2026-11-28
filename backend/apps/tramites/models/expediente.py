import secrets
from django.core.exceptions import PermissionDenied
from django.db import models
from apps.core.models import ImmutableQuerySet, TimeStampedModel
from apps.instituciones.models import Institucion, Sede
from apps.users.models import Perfil
from .catalogos_fijos import BloqueHorario, EstadoCita, SeveridadAlerta, TipoAlerta
from .estado import EstadoDocumento, EstadoSolicitud
from .recaudo import CampoRecaudo, Requisito
from .tramite import TipoTramite


def generar_verification_token() -> str:
    """Nivel 4: Token opaco de 32 bytes URL-safe para verificación pública QR."""
    return secrets.token_urlsafe(32)


class SolicitudTramite(TimeStampedModel):
    codigo_expediente = models.CharField(max_length=40, unique=True, db_index=True)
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
    funcionario_asignado = models.ForeignKey(
        Perfil,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expedientes_asignados",
    )
    prioridad_adulto_mayor = models.BooleanField(default=False, db_index=True)
    respuestas_reglas = models.JSONField(default=dict)
    version_catalogo_snapshot = models.JSONField(default=dict, blank=True)
    qr_token_hash = models.CharField(max_length=96, unique=True, default=generar_verification_token)
    qr_sello_hmac = models.CharField(max_length=64, blank=True, default="")
    numero_registro_ente = models.CharField(max_length=64, blank=True, default="")

    class Meta:
        db_table = '"expedientes"."solicitudes_tramite"'
        ordering = ["-prioridad_adulto_mayor", "-creado_en"]
        indexes = [
            models.Index(fields=["estado_actual", "-creado_en"], name="idx_sol_estado_fecha"),
            models.Index(fields=["solicitante_perfil", "-creado_en"], name="idx_sol_perfil_fecha"),
            models.Index(fields=["tipo_tramite", "estado_actual"], name="idx_sol_tramite_estado"),
            models.Index(fields=["funcionario_asignado", "estado_actual"], name="idx_sol_func_estado"),
        ]

    @property
    def verification_token(self) -> str:
        return self.qr_token_hash

    def __str__(self) -> str:
        return f"{self.codigo_expediente} · {self.tipo_tramite.slug} [{self.estado_actual.codigo}]"


class DocumentoSolicitud(TimeStampedModel):
    """Recaudo lógico dentro de un expediente (3FN: NO duplica archivo, hashes ni versión actual).

    Todos los binarios, UUIDs y sellos criptográficos viven únicamente en `versiones_documento`,
    y `version_vigente` apunta a la versión activa.
    """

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
    version_vigente = models.ForeignKey(
        "tramites.VersionDocumento",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    inmutable = models.BooleanField(default=False)
    proviene_de_boveda = models.BooleanField(default=False)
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

    @property
    def documento_uuid(self):
        return self.version_vigente.documento_uuid if self.version_vigente_id else None

    @property
    def archivo(self):
        return self.version_vigente.archivo if self.version_vigente_id else None

    @property
    def nombre_original(self) -> str:
        return self.version_vigente.nombre_original if self.version_vigente_id else ""

    @property
    def tamano_bytes(self) -> int:
        return self.version_vigente.tamano_bytes if self.version_vigente_id else 0

    @property
    def sha256_hash(self) -> str:
        return self.version_vigente.sha256_hash if self.version_vigente_id else ""

    @property
    def sello_hmac(self) -> str:
        return self.version_vigente.sello_hmac if self.version_vigente_id else ""

    @property
    def algoritmo_hash(self) -> str:
        if self.version_vigente_id and self.version_vigente.algoritmo_hash_id:
            return self.version_vigente.algoritmo_hash.nombre
        return "SHA-256+HMAC-SHA256"

    @property
    def version_actual(self) -> int:
        return self.version_vigente.numero_version if self.version_vigente_id else 0

    def __str__(self) -> str:
        return f"{self.solicitud.codigo_expediente} · {self.requisito.nombre} v{self.version_actual} [{self.estado.codigo}]"


class ValorCampoDocumento(TimeStampedModel):
    documento = models.ForeignKey(
        DocumentoSolicitud,
        on_delete=models.CASCADE,
        related_name="valores_campos",
    )
    campo = models.ForeignKey(
        CampoRecaudo,
        on_delete=models.PROTECT,
        related_name="valores",
    )
    valor = models.CharField(max_length=255)

    class Meta:
        db_table = '"expedientes"."valores_campo_documento"'
        constraints = [
            models.UniqueConstraint(
                fields=["documento", "campo"],
                name="unique_valor_campo_por_documento",
            )
        ]
        indexes = [
            models.Index(fields=["campo", "valor"], name="idx_valcampo_busqueda"),
        ]

    def __str__(self) -> str:
        return f"{self.campo.clave}={self.valor}"


class HistorialEstadosSolicitud(models.Model):
    """Registro append-only inmutable en esquema `historial` de cada transición del expediente."""

    id = models.BigAutoField(primary_key=True)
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
    creado_en = models.DateTimeField(auto_now_add=True)

    objects = ImmutableQuerySet.as_manager()

    class Meta:
        db_table = '"historial"."historial_estados_solicitud"'
        ordering = ["creado_en"]
        indexes = [
            models.Index(fields=["solicitud", "creado_en"], name="idx_hist_sol_fecha"),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise PermissionDenied("HistorialEstadosSolicitud es inmutable (append-only).")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionDenied("HistorialEstadosSolicitud no puede eliminarse (append-only).")

    def __str__(self) -> str:
        prev = self.estado_anterior.codigo if self.estado_anterior else "INICIO"
        return f"{self.solicitud.codigo_expediente}: {prev} -> {self.estado_nuevo.codigo}"


class MensajeExpediente(TimeStampedModel):
    """Chat contextual entre ciudadano y funcionario asignado dentro del expediente."""

    solicitud = models.ForeignKey(
        SolicitudTramite,
        on_delete=models.CASCADE,
        related_name="mensajes",
    )
    autor_perfil = models.ForeignKey(
        Perfil,
        on_delete=models.PROTECT,
        related_name="mensajes_enviados",
    )
    es_funcionario = models.BooleanField(default=False)
    contenido = models.TextField()
    leido = models.BooleanField(default=False)

    class Meta:
        db_table = '"expedientes"."mensajes_expediente"'
        ordering = ["creado_en"]


class AlertaAnticorrupcion(models.Model):
    """Alertas automáticas append-only para la Dirección de Investigaciones (INSPECTOR_INVESTIGACIONES)."""

    class TipoAlertaCodigo:
        REINTENTOS_PAGO = "REINTENTOS_PAGO"
        AUTOGESTION_EJECUTIVA = "AUTOGESTION_EJECUTIVA"
        ACCESO_CROSS_ENTE = "ACCESO_CROSS_ENTE"
        DOCUMENTO_ALTERADO = "DOCUMENTO_ALTERADO"

    class SeveridadCodigo:
        MEDIA = "MEDIA"
        ALTA = "ALTA"
        CRITICA = "CRITICA"

    TipoAlerta = TipoAlertaCodigo
    Severidad = SeveridadCodigo

    id = models.BigAutoField(primary_key=True)
    tipo = models.ForeignKey(
        "tramites.TipoAlerta",
        on_delete=models.PROTECT,
        related_name="alertas",
    )
    severidad = models.ForeignKey(
        SeveridadAlerta,
        on_delete=models.PROTECT,
        related_name="alertas",
    )
    institucion = models.ForeignKey(
        Institucion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="alertas_anticorrupcion",
    )
    solicitud = models.ForeignKey(
        SolicitudTramite,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="alertas_anticorrupcion",
    )
    actor_perfil = models.ForeignKey(
        Perfil,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="alertas_generadas",
    )
    resumen = models.CharField(max_length=255)
    detalle = models.JSONField(default=dict, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    objects = ImmutableQuerySet.as_manager()

    class Meta:
        db_table = '"historial"."alertas_anticorrupcion"'
        ordering = ["-creado_en"]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise PermissionDenied("AlertaAnticorrupcion es inmutable (append-only).")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionDenied("AlertaAnticorrupcion no puede eliminarse (append-only).")


class CitaTaquilla(TimeStampedModel):
    class EstadoCitaCodigo:
        PROGRAMADA = "PROGRAMADA"
        ATENDIDA = "ATENDIDA"
        NO_ASISTIO = "NO_ASISTIO"
        REPROGRAMADA = "REPROGRAMADA"

    EstadoCita = EstadoCitaCodigo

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
    bloque_horario = models.ForeignKey(
        BloqueHorario,
        on_delete=models.PROTECT,
        related_name="citas",
    )
    estado_cita = models.ForeignKey(
        "tramites.EstadoCita",
        on_delete=models.PROTECT,
        related_name="citas",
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
        indexes = [
            models.Index(fields=["sede", "fecha", "estado_cita"], name="idx_cita_sede_fecha_est"),
        ]

    def __str__(self) -> str:
        return f"{self.solicitud.codigo_expediente} · {self.sede.nombre} ({self.fecha} {self.bloque_horario.etiqueta})"
