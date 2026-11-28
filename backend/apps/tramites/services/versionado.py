from decimal import Decimal
from typing import Any
from django.contrib.auth.models import User
from django.db import transaction
from rest_framework.exceptions import PermissionDenied

from apps.tramites.models import CanalAtencion, TiempoEstimado, TipoTramite, VigenciaTramite
from apps.tramites.selectors.expediente_selectors import (
    es_admin_global,
    obtener_asignaciones_funcionario,
)


def _resolver_canal(valor: Any) -> CanalAtencion:
    if isinstance(valor, CanalAtencion):
        return valor
    texto = str(valor or "").strip()
    canal = CanalAtencion.objects.filter(codigo__iexact=texto).first() or CanalAtencion.objects.filter(
        nombre__iexact=texto
    ).first()
    if canal:
        return canal
    if "zona" in texto.lower() or "cdce" in texto.lower():
        return CanalAtencion.objects.get_or_create(
            codigo="MIXTO_ZONA_EDUCATIVA", defaults={"nombre": "Digital + Zona Educativa (CDCE)"}
        )[0]
    if "taquilla" in texto.lower() or "sede" in texto.lower() or "registro" in texto.lower():
        return CanalAtencion.objects.get_or_create(
            codigo="MIXTO_TAQUILLA", defaults={"nombre": "Pre-validación Digital + Taquilla Presencial"}
        )[0]
    return CanalAtencion.objects.get_or_create(codigo="DIGITAL", defaults={"nombre": "100% Digital"})[0]


def _resolver_vigencia(valor: Any) -> VigenciaTramite:
    if isinstance(valor, VigenciaTramite):
        return valor
    texto = str(valor or "").strip()
    vig = VigenciaTramite.objects.filter(codigo__iexact=texto).first() or VigenciaTramite.objects.filter(
        nombre__iexact=texto
    ).first()
    if vig:
        return vig
    cod = texto.upper().replace(" ", "_")[:30] or "PERMANENTE"
    return VigenciaTramite.objects.get_or_create(codigo=cod, defaults={"nombre": texto or "Permanente"})[0]


def _resolver_tiempo(valor: Any) -> TiempoEstimado:
    if isinstance(valor, TiempoEstimado):
        return valor
    texto = str(valor or "").strip()
    t = TiempoEstimado.objects.filter(codigo__iexact=texto).first() or TiempoEstimado.objects.filter(
        nombre__iexact=texto
    ).first()
    if t:
        return t
    cod = texto.upper().replace(" ", "_")[:30] or "3_DIAS"
    return TiempoEstimado.objects.get_or_create(codigo=cod, defaults={"nombre": texto or "3 días hábiles"})[0]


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

    campos_directos = ["titulo", "descripcion_corta", "requiere_cita", "activo"]

    with transaction.atomic():
        for campo in campos_directos:
            if campo in datos_actualizados:
                setattr(tramite, campo, datos_actualizados[campo])
        if "monto_base_usd" in datos_actualizados:
            tramite.monto_base_usd = Decimal(str(datos_actualizados["monto_base_usd"]))
        if "canal" in datos_actualizados:
            tramite.canal = _resolver_canal(datos_actualizados["canal"])
        if "vigencia" in datos_actualizados:
            tramite.vigencia = _resolver_vigencia(datos_actualizados["vigencia"])
        if "tiempo_estimado" in datos_actualizados:
            tramite.tiempo_estimado = _resolver_tiempo(datos_actualizados["tiempo_estimado"])
        tramite.version = nueva_version
        tramite.save()

    return tramite
