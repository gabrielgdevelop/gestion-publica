"""Verificación QR polimórfica sellada con HMAC-SHA256 y caché Redis (<50ms)."""

import hashlib
import hmac
from django.conf import settings
from django.core.cache import cache
from apps.tramites.models import CertificadoEmitido, SolicitudTramite

QR_CACHE_TTL_SECONDS = 3600


def firmar_qr_hmac(codigo_expediente: str, verification_token: str, estado_codigo: str) -> str:
    secret = getattr(settings, "QR_HMAC_SECRET", "tramitesve-qr-hmac-dev-key-2026")
    msg = f"{codigo_expediente}|{verification_token}|{estado_codigo}".encode("utf-8")
    return hmac.new(secret.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def construir_payload_qr_publico(solicitud: SolicitudTramite) -> dict:
    sello = solicitud.qr_sello_hmac or firmar_qr_hmac(
        solicitud.codigo_expediente,
        solicitud.qr_token_hash,
        solicitud.estado_actual.codigo,
    )
    return {
        "valido": True,
        "codigo_expediente": solicitud.codigo_expediente,
        "tramite": solicitud.tipo_tramite.titulo,
        "institucion": solicitud.tipo_tramite.institucion.siglas,
        "institucion_nombre": solicitud.tipo_tramite.institucion.nombre,
        "estado_codigo": solicitud.estado_actual.codigo,
        "estado_nombre": solicitud.estado_actual.nombre,
        "titular_enmascarado": f"{solicitud.solicitante_perfil.nombres[:1]}*** {solicitud.solicitante_perfil.apellidos[:1]}***",
        "prioridad_adulto_mayor": solicitud.prioridad_adulto_mayor,
        "sello_hmac": sello,
        "numero_registro_ente": solicitud.numero_registro_ente,
        "emitido_en": solicitud.creado_en.isoformat(),
    }


def cachear_qr_en_redis(solicitud: SolicitudTramite) -> dict:
    payload = construir_payload_qr_publico(solicitud)
    cache.set(f"qr:{solicitud.qr_token_hash}", payload, timeout=QR_CACHE_TTL_SECONDS)
    return payload


def invalidar_cache_qr(verification_token: str) -> None:
    cache.delete(f"qr:{verification_token}")


def consultar_qr_polimorfico(
    verification_token: str,
    es_funcionario_del_ente: bool = False,
    perfil_solicitante_id: int | None = None,
) -> dict | None:
    """Consulta en <50ms vía Redis para vista anónima; muestra titular real al propio titular o funcionario."""
    token_limpio = (verification_token or "").strip()
    cache_key = f"qr:{token_limpio}"
    cached = cache.get(cache_key)

    if cached and not es_funcionario_del_ente and not perfil_solicitante_id:
        return {**cached, "origen_consulta": "REDIS_EDGE", "modo_vista": "PUBLICO"}

    solicitud = (
        SolicitudTramite.objects.select_related(
            "tipo_tramite__institucion",
            "estado_actual",
            "solicitante_perfil__tipo_documento",
        )
        .filter(qr_token_hash=token_limpio)
        .first()
    )
    if not solicitud:
        solicitud = (
            SolicitudTramite.objects.select_related(
                "tipo_tramite__institucion",
                "estado_actual",
                "solicitante_perfil__tipo_documento",
            )
            .filter(codigo_expediente__iexact=token_limpio)
            .first()
        )
    if not solicitud:
        cert = (
            CertificadoEmitido.objects.select_related(
                "solicitud__tipo_tramite__institucion",
                "solicitud__estado_actual",
                "solicitud__solicitante_perfil__tipo_documento",
            )
            .filter(verification_token=token_limpio, vigente=True)
            .first()
        )
        solicitud = cert.solicitud if cert else None

    if not solicitud:
        return None

    payload = cachear_qr_en_redis(solicitud)
    es_titular_dueno = bool(
        perfil_solicitante_id and solicitud.solicitante_perfil_id == perfil_solicitante_id
    )

    if es_funcionario_del_ente or es_titular_dueno:
        documentos_hashes = list(
            solicitud.documentos.values(
                "documento_uuid", "requisito__nombre", "estado__codigo", "sha256_hash", "version_actual"
            )
        )
        for d in documentos_hashes:
            d["documento_uuid"] = str(d["documento_uuid"])
        return {
            **payload,
            "origen_consulta": "POSTGRES_VERIFIED",
            "modo_vista": "FUNCIONARIO_TAQUILLA" if es_funcionario_del_ente else "TITULAR",
            "titular_completo": solicitud.solicitante_perfil.nombre_mostrar,
            "documento_titular": solicitud.solicitante_perfil.documento_formateado,
            "documentos": documentos_hashes,
        }

    return {**payload, "origen_consulta": "POSTGRES_WARMED", "modo_vista": "PUBLICO"}
