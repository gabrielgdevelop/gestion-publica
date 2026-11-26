import hashlib
import secrets
from datetime import date, timedelta
from typing import Any

from django.core.files.uploadedfile import UploadedFile
from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.core.services.validacion_archivos import (
    sanitizar_nombre_archivo,
    validar_y_hashear_archivo,
)
from apps.instituciones.models import Sede
from apps.tramites.models import (
    CitaTaquilla,
    DocumentoSolicitud,
    EstadoDocumento,
    HistorialEstadosSolicitud,
    Inmueble,
    SolicitudTramite,
    TipoTramite,
)
from apps.tramites.services.maquina_estados import (
    obtener_estado_solicitud,
    transicionar_estado_solicitud,
)
from apps.tramites.services.motor_reglas import obtener_requisitos_modelo_aplicables
from apps.users.models import Perfil


def obtener_estado_documento(codigo: str) -> EstadoDocumento:
    try:
        return EstadoDocumento.objects.get(codigo=codigo)
    except EstadoDocumento.DoesNotExist:
        raise ValidationError({"detail": f"Estado de documento '{codigo}' no configurado."})


def _generar_codigo_expediente(tramite: TipoTramite) -> str:
    prefijo = tramite.institucion.siglas[:6].upper()
    return f"EXP-2026-{prefijo}-{secrets.token_hex(3).upper()}"


def _generar_qr_token_hash(codigo_expediente: str, perfil: Perfil) -> str:
    semilla = f"{codigo_expediente}:{perfil.id}:{secrets.token_hex(16)}"
    return hashlib.sha256(semilla.encode("utf-8")).hexdigest()


@transaction.atomic
def crear_solicitud_tramite(
    perfil: Perfil,
    tramite: TipoTramite,
    *,
    respuestas_reglas: dict[str, Any] | None = None,
    sede_asignada_id: str | None = None,
    inmueble_id: str | None = None,
) -> SolicitudTramite:
    respuestas = respuestas_reglas or {}

    inmueble: Inmueble | None = None
    if tramite.requiere_inmueble:
        if not inmueble_id:
            raise ValidationError(
                {"detail": "Este trámite requiere asociar un inmueble registrado."}
            )
        try:
            inmueble = Inmueble.objects.get(id=inmueble_id, propietario_perfil=perfil)
        except Inmueble.DoesNotExist:
            raise ValidationError({"detail": "El inmueble indicado no pertenece al solicitante."})
    elif inmueble_id:
        inmueble = Inmueble.objects.filter(id=inmueble_id, propietario_perfil=perfil).first()

    sede: Sede | None = None
    if sede_asignada_id:
        try:
            sede = Sede.objects.get(id=sede_asignada_id, institucion=tramite.institucion, activa=True)
        except Sede.DoesNotExist:
            raise ValidationError(
                {"detail": "La sede seleccionada no pertenece a la institución del trámite o está inactiva."}
            )

    estado_borrador = obtener_estado_solicitud("BORRADOR")
    estado_doc_pendiente = obtener_estado_documento("PENDIENTE")

    codigo = _generar_codigo_expediente(tramite)
    qr_hash = _generar_qr_token_hash(codigo, perfil)

    solicitud = SolicitudTramite.objects.create(
        codigo_expediente=codigo,
        solicitante_perfil=perfil,
        tipo_tramite=tramite,
        version_tramite=tramite.version,
        estado_actual=estado_borrador,
        sede_asignada=sede,
        inmueble=inmueble,
        respuestas_reglas=respuestas,
        qr_token_hash=qr_hash,
    )

    HistorialEstadosSolicitud.objects.create(
        solicitud=solicitud,
        estado_anterior=None,
        estado_nuevo=estado_borrador,
        actor_perfil=perfil,
        institucion=tramite.institucion,
        observacion="Expediente iniciado por el solicitante.",
    )

    requisitos_aplicables = obtener_requisitos_modelo_aplicables(tramite, respuestas)
    for requisito, _es_obligatorio in requisitos_aplicables:
        DocumentoSolicitud.objects.create(
            solicitud=solicitud,
            requisito=requisito,
            estado=estado_doc_pendiente,
        )

    return solicitud


def _todos_los_documentos_listos_para_revision(solicitud: SolicitudTramite) -> bool:
    estados_cubiertos = {"CARGADO", "EXONERADO_INTEROPERABILIDAD", "APROBADO"}
    docs = list(solicitud.documentos.select_related("estado").all())
    if not docs:
        return True
    return all(doc.estado.codigo in estados_cubiertos for doc in docs)


def _todos_los_documentos_prevalidados(solicitud: SolicitudTramite) -> bool:
    estados_aprobados = {"EXONERADO_INTEROPERABILIDAD", "APROBADO"}
    docs = list(solicitud.documentos.select_related("estado").all())
    if not docs:
        return True
    return all(doc.estado.codigo in estados_aprobados for doc in docs)


@transaction.atomic
def adjuntar_documento_solicitud(
    solicitud: SolicitudTramite,
    requisito_id: str,
    archivo: UploadedFile,
    actor_perfil: Perfil,
    *,
    fecha_emision: date | None = None,
) -> DocumentoSolicitud:
    if solicitud.estado_actual.es_estado_final:
        raise ValidationError({"detail": "No se pueden cargar documentos en un expediente finalizado."})

    try:
        doc = DocumentoSolicitud.objects.select_related(
            "requisito__tipo_recaudo",
            "estado",
        ).get(solicitud=solicitud, requisito_id=requisito_id)
    except DocumentoSolicitud.DoesNotExist:
        raise ValidationError({"detail": "El requisito indicado no forma parte de este expediente."})

    if doc.estado.codigo == "EXONERADO_INTEROPERABILIDAD":
        raise ValidationError(
            {"detail": "Este recaudo ya fue validado automáticamente por interoperabilidad estatal."}
        )

    sha256 = validar_y_hashear_archivo(
        archivo,
        formatos_permitidos=doc.requisito.formatos_permitidos,
        tamano_max_mb=doc.requisito.tamano_max_mb,
    )

    estado_cargado = obtener_estado_documento("CARGADO")
    fecha_vencimiento = None
    if fecha_emision and doc.requisito.tipo_recaudo.vigencia_dias:
        fecha_vencimiento = fecha_emision + timedelta(days=doc.requisito.tipo_recaudo.vigencia_dias)

    doc.archivo = archivo
    doc.nombre_original = sanitizar_nombre_archivo(archivo.name)
    doc.tamano_bytes = archivo.size
    doc.sha256_hash = sha256
    doc.estado = estado_cargado
    doc.fecha_emision_doc = fecha_emision
    doc.fecha_vencimiento_doc = fecha_vencimiento
    doc.observacion_revision = ""
    doc.save()

    if solicitud.estado_actual.codigo in ("BORRADOR", "OBSERVADA"):
        if _todos_los_documentos_listos_para_revision(solicitud):
            transicionar_estado_solicitud(
                solicitud,
                "EN_REVISION_DOCS",
                actor_perfil,
                institucion=solicitud.tipo_tramite.institucion,
                observacion="Todos los recaudos requeridos han sido consignados y enviados a revisión.",
            )

    return doc


@transaction.atomic
def agendar_cita_taquilla(
    solicitud: SolicitudTramite,
    sede_id: str,
    fecha_cita: date,
    bloque_horario: str,
    actor_perfil: Perfil,
) -> CitaTaquilla:
    if solicitud.estado_actual.codigo not in ("PREVALIDADA_QR", "CITA_AGENDADA"):
        raise ValidationError(
            {
                "detail": (
                    "Solo puedes agendar cita cuando tu expediente esté pre-validado (PREVALIDADA_QR)."
                )
            }
        )

    try:
        sede = Sede.objects.get(
            id=sede_id,
            institucion=solicitud.tipo_tramite.institucion,
            activa=True,
        )
    except Sede.DoesNotExist:
        raise ValidationError(
            {"detail": "La sede seleccionada no pertenece a la institución del trámite o está inactiva."}
        )

    citas_dia = CitaTaquilla.objects.filter(
        sede=sede,
        fecha=fecha_cita,
        estado_cita=CitaTaquilla.EstadoCita.PROGRAMADA,
    ).exclude(solicitud=solicitud).count()

    if citas_dia >= sede.capacidad_diaria_citas:
        raise ValidationError({"detail": "La sede alcanzó su capacidad diaria de citas para esa fecha."})

    cita_existente = getattr(solicitud, "cita_taquilla", None)
    if cita_existente:
        cita_existente.sede = sede
        cita_existente.fecha = fecha_cita
        cita_existente.bloque_horario = bloque_horario
        cita_existente.estado_cita = CitaTaquilla.EstadoCita.REPROGRAMADA
        cita_existente.save()
        cita = cita_existente
        nota = f"Cita reprogramada en {sede.nombre} para el {fecha_cita} ({bloque_horario})."
    else:
        cita = CitaTaquilla.objects.create(
            solicitud=solicitud,
            sede=sede,
            fecha=fecha_cita,
            bloque_horario=bloque_horario,
            estado_cita=CitaTaquilla.EstadoCita.PROGRAMADA,
        )
        nota = f"Cita agendada en {sede.nombre} para el {fecha_cita} ({bloque_horario})."

    solicitud.sede_asignada = sede
    solicitud.save(update_fields=["sede_asignada", "actualizado_en"])

    if solicitud.estado_actual.codigo == "PREVALIDADA_QR":
        transicionar_estado_solicitud(
            solicitud,
            "CITA_AGENDADA",
            actor_perfil,
            institucion=sede.institucion,
            observacion=nota,
        )
    else:
        HistorialEstadosSolicitud.objects.create(
            solicitud=solicitud,
            estado_anterior=solicitud.estado_actual,
            estado_nuevo=solicitud.estado_actual,
            actor_perfil=actor_perfil,
            institucion=sede.institucion,
            observacion=nota,
        )

    return cita


def evaluar_promocion_prevalidada(solicitud: SolicitudTramite, actor_perfil: Perfil) -> None:
    if (
        solicitud.estado_actual.codigo in ("BORRADOR", "EN_REVISION_DOCS", "OBSERVADA")
        and _todos_los_documentos_prevalidados(solicitud)
    ):
        transicionar_estado_solicitud(
            solicitud,
            "PREVALIDADA_QR",
            actor_perfil,
            institucion=solicitud.tipo_tramite.institucion,
            observacion="Todos los recaudos fueron validados o exonerados por interoperabilidad. QR habilitado.",
        )
