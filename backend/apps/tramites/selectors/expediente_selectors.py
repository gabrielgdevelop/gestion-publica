from django.contrib.auth.models import User
from django.db.models import Q, QuerySet
from django.shortcuts import get_object_or_404
from apps.tramites.models import SolicitudTramite
from apps.users.models import AsignacionFuncionario, Perfil


def _base_solicitud_qs() -> QuerySet[SolicitudTramite]:
    return SolicitudTramite.objects.select_related(
        "solicitante_perfil__tipo_documento__tipo_persona",
        "solicitante_perfil__sexo",
        "solicitante_perfil__direccion__parroquia__municipio__estado",
        "tipo_tramite__institucion__tipo_entidad",
        "tipo_tramite__categoria",
        "tipo_tramite__tipo_cobro",
        "tipo_tramite__canal",
        "estado_actual",
        "sede_asignada__direccion__parroquia__municipio__estado",
        "cita_taquilla__estado_cita",
        "cita_taquilla__bloque_horario",
        "cita_taquilla__sede__direccion__parroquia__municipio__estado",
        "cita_taquilla__atendido_por_perfil__tipo_documento__tipo_persona",
    ).prefetch_related(
        "documentos__requisito__tipo_recaudo",
        "documentos__requisito__institucion_emisora",
        "documentos__estado",
        "documentos__version_vigente__algoritmo_hash",
        "documentos__revisado_por_perfil__tipo_documento__tipo_persona",
        "historial_estados__estado_anterior",
        "historial_estados__estado_nuevo",
        "historial_estados__actor_perfil__tipo_documento__tipo_persona",
        "historial_estados__institucion",
        "verificaciones__tipo_verificacion",
        "verificaciones__resultado",
        "verificaciones__institucion_verificadora",
        "verificaciones__verificado_por_perfil__tipo_documento__tipo_persona",
        "documentos__valores_campos__campo__tipo_dato",
    )


def listar_solicitudes_ciudadano(perfil: Perfil) -> QuerySet[SolicitudTramite]:
    return _base_solicitud_qs().filter(solicitante_perfil=perfil)


def obtener_solicitud_por_id(solicitud_id: str) -> SolicitudTramite:
    return get_object_or_404(_base_solicitud_qs(), id=solicitud_id)


def obtener_solicitud_por_codigo_o_qr(codigo_o_token: str) -> SolicitudTramite:
    valor = codigo_o_token.strip()
    return get_object_or_404(
        _base_solicitud_qs(),
        Q(codigo_expediente__iexact=valor) | Q(qr_token_hash=valor),
    )


def obtener_asignaciones_funcionario(user: User) -> QuerySet[AsignacionFuncionario]:
    perfil = getattr(user, "perfil", None)
    if not perfil:
        return AsignacionFuncionario.objects.none()
    return (
        AsignacionFuncionario.objects.filter(perfil=perfil, activo=True)
        .select_related("institucion__tipo_entidad", "sede", "rol")
        .prefetch_related("rol__permisos")
    )


def es_admin_global(user: User, asignaciones: list[AsignacionFuncionario]) -> bool:
    if user.is_superuser:
        return True
    return any(a.rol.codigo == "ADMIN_GLOBAL" for a in asignaciones)


def listar_solicitudes_backoffice(
    user: User,
    *,
    estado_codigo: str = "",
    tipo_entidad_codigo: str = "",
    institucion_siglas: str = "",
    busqueda: str = "",
) -> QuerySet[SolicitudTramite]:
    asignaciones = list(obtener_asignaciones_funcionario(user))
    qs = _base_solicitud_qs()

    if not es_admin_global(user, asignaciones):
        institucion_ids = [a.institucion_id for a in asignaciones]
        if not institucion_ids:
            return SolicitudTramite.objects.none()
        qs = qs.filter(tipo_tramite__institucion_id__in=institucion_ids)

    if tipo_entidad_codigo:
        qs = qs.filter(tipo_tramite__institucion__tipo_entidad__codigo__iexact=tipo_entidad_codigo.strip())
    if institucion_siglas:
        qs = qs.filter(tipo_tramite__institucion__siglas__iexact=institucion_siglas.strip())
    if estado_codigo:
        qs = qs.filter(estado_actual__codigo__iexact=estado_codigo.strip())
    if busqueda:
        qs = qs.filter(
            Q(codigo_expediente__icontains=busqueda)
            | Q(solicitante_perfil__numero_documento__icontains=busqueda)
            | Q(solicitante_perfil__denominacion_principal__icontains=busqueda)
            | Q(solicitante_perfil__denominacion_secundaria__icontains=busqueda)
        )
    return qs
