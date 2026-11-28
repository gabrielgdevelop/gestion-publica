from django.contrib import admin
from django.urls import include, path
from apps.core.views import health_check
from apps.tramites.views.master_y_gobernanza_views import get_verificar_qr_polimorfico
from apps.users.views.auth_views import post_verificar_cedula_ocr

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health_check, name="api-health"),
    path("api/v1/health/", health_check, name="api-v1-health"),
    path("api/verificar/<str:token>/", get_verificar_qr_polimorfico, name="api-verificar-qr-publico"),
    path("api/users/verificar-cedula-ocr/", post_verificar_cedula_ocr, name="api-users-ocr"),
    path("api/v1/auth/", include("apps.users.urls")),
    path("api/v1/instituciones/", include("apps.instituciones.urls")),
    path("api/v1/tramites/", include("apps.tramites.urls")),
    path("api/v1/pagos/", include("apps.pagos.urls")),
    path("api/v1/interoperabilidad/", include("apps.interoperabilidad.urls")),
]
