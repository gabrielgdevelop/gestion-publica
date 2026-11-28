"""Cliente HTTP firmado con HMAC-SHA256 para comunicación con gov-interop-ms.

Regla arquitectónica: Django NUNCA se conecta directamente a `db_entes_federados`.
Todo cruce de lectura o escritura atraviesa HTTP con firma HMAC-SHA256 e idempotencia.
"""

import hashlib
import hmac
import json
import time
import httpx
from django.conf import settings


class InteropUnavailableError(Exception):
    """El microservicio o ente federado no respondió o retornó 503 (chaos/offline)."""

    def __init__(self, message: str, status_code: int = 503):
        super().__init__(message)
        self.status_code = status_code


def _firmar_hmac(payload: str) -> tuple[str, str]:
    ts = str(int(time.time()))
    secret = getattr(settings, "GOV_INTEROP_HMAC_SECRET", "tramitesve-interop-hmac-secret-2026")
    sig = hmac.new(
        secret.encode("utf-8"),
        f"{ts}.{payload}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return ts, sig


def consultar_ente(ente: str, documento: str = "", codigo_dea: str = "") -> dict:
    base_url = getattr(settings, "GOV_INTEROP_BASE_URL", "http://gov-interop-ms:8090")
    timeout = getattr(settings, "GOV_INTEROP_TIMEOUT", 4.0)
    canonical = f"ente={ente}&documento={documento}&codigo_dea={codigo_dea}"
    ts, sig = _firmar_hmac(canonical)

    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.get(
                f"{base_url}/consulta",
                params={"ente": ente, "documento": documento, "codigo_dea": codigo_dea},
                headers={
                    "X-TramitesVE-Timestamp": ts,
                    "X-TramitesVE-Signature": sig,
                },
            )
    except httpx.RequestError as exc:
        raise InteropUnavailableError(f"Error de red consultando ente {ente}: {exc}", 503) from exc

    if resp.status_code >= 500:
        raise InteropUnavailableError(f"Ente {ente} fuera de línea (HTTP {resp.status_code})", resp.status_code)
    if resp.status_code >= 400:
        raise InteropUnavailableError(f"Error consultando ente {ente}: {resp.text}", resp.status_code)
    return resp.json()


def registrar_recepcion_ente(
    *,
    ente: str,
    expediente_codigo: str,
    payload: dict,
    idempotency_key: str,
) -> dict:
    base_url = getattr(settings, "GOV_INTEROP_BASE_URL", "http://gov-interop-ms:8090")
    timeout = getattr(settings, "GOV_INTEROP_TIMEOUT", 4.0)
    body_dict = {
        "ente": ente,
        "expediente_codigo": expediente_codigo,
        "payload": payload,
    }
    raw_body = json.dumps(body_dict, separators=(",", ":"), ensure_ascii=False)
    ts, sig = _firmar_hmac(raw_body)

    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(
                f"{base_url}/recepcion/registrar",
                content=raw_body.encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "X-TramitesVE-Timestamp": ts,
                    "X-TramitesVE-Signature": sig,
                    "X-Idempotency-Key": idempotency_key,
                },
            )
    except httpx.RequestError as exc:
        raise InteropUnavailableError(f"Error de red enviando a ente {ente}: {exc}", 503) from exc

    if resp.status_code >= 500:
        raise InteropUnavailableError(f"Ente {ente} no disponible (HTTP {resp.status_code})", resp.status_code)
    if resp.status_code >= 400:
        raise InteropUnavailableError(f"Rechazo del ente {ente}: {resp.text}", resp.status_code)
    return resp.json()
