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
    DocumentoSolicitud,
    EstadoDocumento,
    HistorialEstadosSolicitud,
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


def _generar_codigo_expediente(tramite: TipoTramite, perfil: Perfil | None = None) -> str:
    from apps.tramites.services.gobernanza_service import generar_codigo_expediente_tve

    cod_estado = "DC"
    if perfil and perfil.direccion:
        cod_estado = perfil.direccion.parroquia.municipio.estado.codigo_estado or "DC"
    return generar_codigo_expediente_tve(tramite.institucion.siglas, cod_estado)


def _generar_qr_token_hash(codigo_expediente: str, perfil: Perfil) -> str:
    semilla = f"{codigo_expediente}:{perfil.id}:{secrets.token_hex(16)}"
    return hashlib.blake2b(semilla.encode("utf-8"), digest_size=32, person=b"TramitesVE-QR").hexdigest()


@transaction.atomic
def crear_solicitud_tramite(
    perfil: Perfil,
    tramite: TipoTramite,
    *,
    respuestas_reglas: dict[str, Any] | None = None,
    sede_asignada_id: str | None = None,
) -> SolicitudTramite:
    respuestas = respuestas_reglas or {}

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

    contexto_firma = f"{solicitud.id}:{doc.requisito_id}"
    digest_blake2b, sello_hmac = validar_y_hashear_archivo(
        archivo,
        formatos_permitidos=doc.requisito.formatos_permitidos,
        tamano_max_mb=doc.requisito.tamano_max_mb,
        contexto_firma=contexto_firma,
    )

    from apps.tramites.models import AlgoritmoHash, VersionDocumento

    estado_cargado = obtener_estado_documento("CARGADO")
    fecha_vencimiento = None
    if fecha_emision and doc.requisito.tipo_recaudo.vigencia_dias:
        fecha_vencimiento = fecha_emision + timedelta(days=doc.requisito.tipo_recaudo.vigencia_dias)

    algoritmo, _ = AlgoritmoHash.objects.get_or_create(
        codigo="BLAKE2B_HMAC_SHA3",
        defaults={"nombre": "BLAKE2b-256+HMAC-SHA3"},
    )
    nueva_v = (doc.version_actual or 0) + 1
    version = VersionDocumento.objects.create(
        documento=doc,
        numero_version=nueva_v,
        archivo=archivo,
        nombre_original=sanitizar_nombre_archivo(archivo.name),
        tamano_bytes=archivo.size,
        sha256_hash=digest_blake2b,
        sello_hmac=sello_hmac,
        algoritmo_hash=algoritmo,
        subido_por_perfil=actor_perfil,
        observacion=f"Carga digital v{nueva_v}.",
    )

    doc.version_vigente = version
    doc.estado = estado_cargado
    doc.fecha_emision_doc = fecha_emision
    doc.fecha_vencimiento_doc = fecha_vencimiento
    doc.observacion_revision = ""
    doc.save()

    if solicitud.estado_actual.codigo in ("BORRADOR", "OBSERVADA", "SUBSANACION_REQUERIDA"):
        if _todos_los_documentos_listos_para_revision(solicitud):
            transicionar_estado_solicitud(
                solicitud,
                "EN_REVISION_DOCS",
                actor_perfil,
                institucion=solicitud.tipo_tramite.institucion,
                observacion="Todos los recaudos requeridos han sido consignados y enviados a revisión.",
            )
            from apps.tramites.services.notificaciones_tramite import notificar_tramite_en_proceso

            notificar_tramite_en_proceso(solicitud)

    return doc


def evaluar_promocion_prevalidada(solicitud: SolicitudTramite, actor_perfil: Perfil) -> None:
    if (
        solicitud.estado_actual.codigo
        in (
            "BORRADOR",
            "PENDIENTE_PAGO",
            "EN_REVISION",
            "EN_REVISION_DOCS",
            "OBSERVADA",
            "SUBSANACION_REQUERIDA",
        )
        and _todos_los_documentos_prevalidados(solicitud)
    ):
        transicionar_estado_solicitud(
            solicitud,
            "PREVALIDADA_QR",
            actor_perfil,
            institucion=solicitud.tipo_tramite.institucion,
            observacion="Todos los recaudos fueron validados o exonerados por interoperabilidad. QR habilitado.",
        )
