"""Patrón Transactional Outbox con bloqueo skip_locked e idempotencia hacia gov-interop-ms."""

from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from apps.core.models import EstadoOutbox, EventoOutbox
from apps.interoperabilidad.services.gov_client import (
    InteropUnavailableError,
    registrar_recepcion_ente,
)


def _estado_outbox(codigo: str) -> EstadoOutbox:
    obj, _ = EstadoOutbox.objects.get_or_create(codigo=codigo, defaults={"nombre": codigo})
    return obj


def encolar_evento_outbox(
    *,
    idempotency_key: str,
    ente_destino: str,
    tipo_evento: str,
    entidad_origen: str,
    entidad_id: str,
    institucion_id: int | None,
    payload: dict,
) -> EventoOutbox:
    evento, _ = EventoOutbox.objects.get_or_create(
        idempotency_key=idempotency_key,
        defaults={
            "ente_destino": ente_destino.upper(),
            "tipo_evento": tipo_evento,
            "entidad_origen": entidad_origen,
            "entidad_id": str(entidad_id),
            "institucion_id_ref": institucion_id,
            "payload": payload,
            "estado": _estado_outbox(EventoOutbox.EstadoOutbox.PENDIENTE),
        },
    )
    return evento


def _despachar_evento_unico(evento: EventoOutbox) -> EventoOutbox:
    evento.intentos += 1
    try:
        resp = registrar_recepcion_ente(
            ente=evento.ente_destino,
            expediente_codigo=evento.payload.get("codigo_expediente", evento.entidad_id),
            payload=evento.payload,
            idempotency_key=evento.idempotency_key,
        )
        evento.estado = _estado_outbox(EventoOutbox.EstadoOutbox.ENVIADO)
        evento.respuesta_ente = resp
        evento.ultimo_error = ""
        evento.enviado_en = timezone.now()
        evento.save(
            update_fields=[
                "intentos",
                "estado",
                "respuesta_ente",
                "ultimo_error",
                "enviado_en",
                "actualizado_en",
            ]
        )
    except InteropUnavailableError as exc:
        evento.estado = _estado_outbox(EventoOutbox.EstadoOutbox.FALLIDO)
        evento.ultimo_error = str(exc)
        evento.proximo_reintento_en = timezone.now() + timedelta(seconds=30 * evento.intentos)
        evento.save(
            update_fields=[
                "intentos",
                "estado",
                "ultimo_error",
                "proximo_reintento_en",
                "actualizado_en",
            ]
        )
    return evento


def procesar_outbox(limit: int = 20) -> list[EventoOutbox]:
    """Procesa eventos PENDIENTE/FALLIDO de forma segura entre múltiples réplicas stateless."""
    procesados: list[EventoOutbox] = []
    with transaction.atomic():
        qs = (
            EventoOutbox.objects.select_for_update(skip_locked=True)
            .select_related("estado")
            .filter(
                estado__codigo__in=[
                    EventoOutbox.EstadoOutbox.PENDIENTE,
                    EventoOutbox.EstadoOutbox.FALLIDO,
                ]
            )
            .order_by("creado_en")[:limit]
        )
        for ev in qs:
            procesados.append(_despachar_evento_unico(ev))
    return procesados


def reintentar_evento_outbox(evento_id: int) -> EventoOutbox:
    with transaction.atomic():
        ev = EventoOutbox.objects.select_for_update().select_related("estado").get(pk=evento_id)
        return _despachar_evento_unico(ev)
