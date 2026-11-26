from typing import Any
from django.http import HttpRequest
from apps.core.models import AuditLog


def obtener_ip_cliente(request: HttpRequest | None) -> str | None:
    if not request:
        return None
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def registrar_auditoria(
    request: HttpRequest | None,
    accion: str,
    entidad: str,
    entidad_id: Any = "",
    detalle: dict[str, Any] | None = None,
) -> None:
    usuario = (
        request.user
        if (request and getattr(request.user, "is_authenticated", False))
        else None
    )
    AuditLog.objects.create(
        usuario=usuario,
        ip_origen=obtener_ip_cliente(request),
        accion=accion,
        entidad=entidad,
        entidad_id=str(entidad_id),
        detalle=detalle or {},
    )