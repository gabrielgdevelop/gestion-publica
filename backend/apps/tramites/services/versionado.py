from typing import Any
from django.db import transaction
from apps.tramites.models import TipoTramite


def versionar_tramite_backoffice(tramite: TipoTramite, datos_actualizados: dict[str, Any]) -> TipoTramite:
    partes = tramite.version.lstrip("v").split(".")
    try:
        nueva_version = f"v{partes[0]}.{int(partes[1]) + 1}"
    except (IndexError, ValueError):
        nueva_version = f"{tramite.version}.1"

    campos_editables = [
        "titulo",
        "descripcion_corta",
        "tiempo_estimado",
        "costo",
        "vigencia",
        "canal",
        "ubicacion_oficinas",
        "activo",
    ]

    with transaction.atomic():
        for campo in campos_editables:
            if campo in datos_actualizados:
                setattr(tramite, campo, datos_actualizados[campo])
        tramite.version = nueva_version
        tramite.save()

    return tramite