from django.urls import path
from apps.instituciones.views.institucion_views import (
    get_instituciones,
    get_sedes_institucion,
    get_tipos_entidad,
)

urlpatterns = [
    path("", get_instituciones),
    path("tipos/", get_tipos_entidad),
    path("tipos-entidad/", get_tipos_entidad),
    path("<int:institucion_id>/sedes/", get_sedes_institucion),
]
