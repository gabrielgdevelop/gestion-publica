"""Verificación QR polimórfica sellada con HMAC-SHA256 y caché Redis (<50ms)."""

import hashlib
import hmac
from django.conf import settings
from django.core.cache import cache
from apps.tramites.models import CertificadoEmitido, SolicitudTramite, VerificacionRegistro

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


def resolver_solicitud_por_identificador(identificador: str) -> SolicitudTramite | None:
    """Resuelve un expediente desde cualquiera de sus códigos válidos:
    - qr_token_hash (completo o prefijo >= 12 chars)
    - codigo_expediente (TVE-2026-... o EXP-2026-...)
    - numero_registro_ente
    - CertificadoEmitido.verification_token
    - VerificacionRegistro.codigo_verificacion (ej. SAIME-8A34A3882D)
    - qr_sello_hmac (prefijo >= 16 chars)
    """
    token = (identificador or "").strip()
    if not token:
        return None

    base_qs = SolicitudTramite.objects.select_related(
        "tipo_tramite__institucion",
        "estado_actual",
        "solicitante_perfil__tipo_documento",
    )

    solicitud = base_qs.filter(qr_token_hash__iexact=token).first()
    if solicitud:
        return solicitud

    solicitud = base_qs.filter(codigo_expediente__iexact=token).first()
    if solicitud:
        return solicitud

    solicitud = base_qs.filter(numero_registro_ente__iexact=token).first()
    if solicitud:
        return solicitud

    cert = (
        CertificadoEmitido.objects.select_related(
            "solicitud__tipo_tramite__institucion",
            "solicitud__estado_actual",
            "solicitud__solicitante_perfil__tipo_documento",
        )
        .filter(verification_token__iexact=token, vigente=True)
        .first()
    )
    if cert:
        return cert.solicitud

    verif = (
        VerificacionRegistro.objects.select_related(
            "solicitud__tipo_tramite__institucion",
            "solicitud__estado_actual",
            "solicitud__solicitante_perfil__tipo_documento",
        )
        .filter(codigo_verificacion__iexact=token)
        .order_by("-creado_en")
        .first()
    )
    if verif:
        return verif.solicitud

    if len(token) >= 12:
        solicitud = base_qs.filter(qr_token_hash__istartswith=token).first()
        if solicitud:
            return solicitud

    if len(token) >= 16:
        solicitud = base_qs.filter(qr_sello_hmac__istartswith=token).first()
        if solicitud:
            return solicitud

    return None


def consultar_qr_polimorfico(
    verification_token: str,
    es_funcionario_del_ente: bool = False,
    perfil_solicitante_id: int | None = None,
) -> dict | None:
    """Consulta rápida vía Redis para vista anónima; muestra titular real al propio titular o funcionario."""
    token_limpio = (verification_token or "").strip()
    cache_key = f"qr:{token_limpio}"
    cached = cache.get(cache_key)

    if cached and not es_funcionario_del_ente and not perfil_solicitante_id:
        return {**cached, "origen_consulta": "REDIS_EDGE", "modo_vista": "PUBLICO"}

    solicitud = resolver_solicitud_por_identificador(token_limpio)
    if not solicitud:
        return None

    payload = cachear_qr_en_redis(solicitud)

    # En la vista web pública se mantiene oculto el titular para evitar suplantación;
    # solo el funcionario de taquilla ve datos completos en pantalla, y el titular verdadero
    # obtiene sus datos completos al descargar/imprimir su comprobante PDF oficial.
    if es_funcionario_del_ente:
        documentos_hashes = [
            {
                "documento_uuid": str(d.documento_uuid) if d.documento_uuid else None,
                "requisito__nombre": d.requisito.nombre,
                "estado__codigo": d.estado.codigo,
                "sha256_hash": d.sha256_hash,
                "version_actual": d.version_actual,
            }
            for d in solicitud.documentos.select_related("requisito", "estado", "version_vigente").all()
        ]
        return {
            **payload,
            "origen_consulta": "POSTGRES_VERIFIED",
            "modo_vista": "FUNCIONARIO_TAQUILLA",
            "titular_completo": solicitud.solicitante_perfil.nombre_mostrar,
            "documento_titular": solicitud.solicitante_perfil.documento_formateado,
            "documentos": documentos_hashes,
        }

    return {**payload, "origen_consulta": "POSTGRES_WARMED", "modo_vista": "PUBLICO"}
