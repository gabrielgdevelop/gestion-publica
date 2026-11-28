from rest_framework.permissions import BasePermission
from rest_framework.request import Request


def _asignaciones_activas(user):
    if not user or not user.is_authenticated:
        return None
    perfil = getattr(user, "perfil", None)
    if not perfil or not hasattr(perfil, "asignaciones_funcionario"):
        return None
    return (
        perfil.asignaciones_funcionario.filter(activo=True)
        .select_related("rol", "institucion__tipo_entidad", "sede")
        .prefetch_related("rol__permisos")
    )


class EsFuncionarioActivo(BasePermission):
    message = "Esta acción requiere una asignación activa como funcionario público."

    def has_permission(self, request: Request, view) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        qs = _asignaciones_activas(request.user)
        return bool(qs and qs.exists())


class PuedeAprobarDocumentos(BasePermission):
    message = "Tu rol de funcionario no tiene permisos para revisar o aprobar documentos."

    def has_permission(self, request: Request, view) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        qs = _asignaciones_activas(request.user)
        return bool(qs and qs.filter(rol__permisos__codigo="APROBAR_DOCS").exists())


class PuedeEmitirResolucion(BasePermission):
    message = "Tu rol de funcionario no tiene permisos para emitir resoluciones o cerrar expedientes."

    def has_permission(self, request: Request, view) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        qs = _asignaciones_activas(request.user)
        return bool(qs and qs.filter(rol__permisos__codigo="EMITIR_RESOLUCION").exists())


class PuedeVersionarTramites(BasePermission):
    message = "Tu rol de funcionario no tiene permisos para versionar trámites."

    def has_permission(self, request: Request, view) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        qs = _asignaciones_activas(request.user)
        return bool(qs and qs.filter(rol__permisos__codigo="VERSIONAR_TRAMITES").exists())
