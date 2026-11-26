from django.urls import path
from apps.interoperabilidad.views.interoperabilidad_views import (
    post_consultar_ente,
    post_cruzar_once_only_solicitud,
)

urlpatterns = [
    path("consultar/", post_consultar_ente),
    path("solicitudes/<uuid:solicitud_id>/cruzar/", post_cruzar_once_only_solicitud),
]
