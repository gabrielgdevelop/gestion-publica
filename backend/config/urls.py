from django.contrib import admin
from django.urls import include, path
from apps.core.views import health_check

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health_check, name="api-health"),
    path("api/v1/health/", health_check, name="api-v1-health"),
    path("api/v1/auth/", include("apps.users.urls")),
    path("api/v1/instituciones/", include("apps.instituciones.urls")),
    path("api/v1/tramites/", include("apps.tramites.urls")),
    path("api/v1/pagos/", include("apps.pagos.urls")),
    path("api/v1/interoperabilidad/", include("apps.interoperabilidad.urls")),
]
# Nota de seguridad: los documentos de expedientes NO se exponen públicamente por /media/.
# Toda descarga pasa por los endpoints autenticados con JWT, control de acceso y verificación SHA-256.
