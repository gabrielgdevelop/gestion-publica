from typing import Any
from django.contrib.auth.models import User
from django.db import transaction
from rest_framework.exceptions import PermissionDenied

from apps.tramites.models import TipoTramite
from apps.tramites.selectors.expediente_selectors import (
    es_admin_global,
    obtener_asignaciones_funcionario,
)


def versionar_tramite_backoffice(
    tramite: TipoTramite,
    datos_actualizados: dict[str, Any],
    *,
    user: User | None = None,
) -> TipoTramite:
    if user is not None:
        asignaciones = list(obtener_asignaciones_funcionario(user))
        if not es_admin_global(user, asignaciones):
            puede_en_ente = any(
                a.institucion_id == tramite.institucion_id and a.rol.puede_versionar_tramites
                for a in asignaciones
            )
            if not puede_en_ente:
                raise PermissionDenied(
                    f"No tienes permisos para versionar trámites de {tramite.institucion.siglas}."
                )

    partes = tramite.version.lstrip("v").split(".")
    try:
        nueva_version = f"v{partes[0]}.{int(partes[1]) + 1}"
    except (IndexError, ValueError):
        nueva_version = f"{tramite.version}.1"

    campos_editables = [
        "titulo",
        "descripcion_corta",
        "tiempo_estimado",
        "costo_base",
        "vigencia",
        "canal",
        "requiere_inmueble",
        "requiere_cita",
        "activo",
    ]

    with transaction.atomic():
        for campo in campos_editables:
            if campo in datos_actualizados:
                setattr(tramite, campo, datos_actualizados[campo])
        tramite.version = nueva_version
        tramite.save()

    return tramite
