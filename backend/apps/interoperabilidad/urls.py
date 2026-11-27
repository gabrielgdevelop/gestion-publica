from django.urls import path
from apps.interoperabilidad.views.interoperabilidad_views import (
    get_estado_entes,
    post_consultar_ente,
    post_cruzar_once_only_solicitud,
)

urlpatterns = [
    path("estado-entes/", get_estado_entes),
    path("consultar/", post_consultar_ente),
    path("solicitudes/<int:solicitud_id>/cruzar/", post_cruzar_once_only_solicitud),
]
