from django.urls import path
from apps.instituciones.views.institucion_views import (
    get_instituciones,
    get_sedes_institucion,
    get_tipos_entidad,
)

urlpatterns = [
    path("tipos-entidad/", get_tipos_entidad),
    path("", get_instituciones),
    path("<uuid:institucion_id>/sedes/", get_sedes_institucion),
]
