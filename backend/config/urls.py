from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/auth/", include("apps.users.urls")),
    path("api/v1/instituciones/", include("apps.instituciones.urls")),
    path("api/v1/tramites/", include("apps.tramites.urls")),
    path("api/v1/interoperabilidad/", include("apps.interoperabilidad.urls")),
]
# Nota de seguridad: los documentos de expedientes NO se exponen públicamente por /media/.
# Toda descarga pasa por /api/v1/tramites/documentos/<uuid>/descargar/ con JWT, control de acceso y verificación SHA-256.
