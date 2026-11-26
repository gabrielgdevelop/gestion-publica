from django.contrib import admin
from apps.core.models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("creado_en", "accion", "entidad", "entidad_id", "usuario", "ip_origen")
    list_filter = ("accion", "entidad")
    search_fields = ("accion", "entidad", "entidad_id", "ip_origen")
    readonly_fields = ("id", "usuario", "ip_origen", "accion", "entidad", "entidad_id", "detalle", "creado_en")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
