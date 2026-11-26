from django.urls import path

from apps.tramites.views.backoffice_views import (
    get_backoffice_detalle_solicitud,
    get_backoffice_solicitudes,
    patch_backoffice_revisar_documento,
    patch_backoffice_versionar_tramite,
    post_backoffice_cambiar_estado,
)
from apps.tramites.views.catalogo_views import (
    get_catalogo_tramites,
    get_categorias_tramite,
    get_detalle_tramite,
    get_estados_solicitud,
    post_evaluar_caso_exacto,
)
from apps.tramites.views.documento_views import (
    get_descargar_documento_seguro,
    post_subir_documento_solicitud,
)
from apps.tramites.views.expediente_views import (
    get_detalle_solicitud,
    get_mis_solicitudes,
    get_verificar_qr_publico,
    post_agendar_cita,
    post_crear_solicitud,
)
# from apps.tramites.views.inmueble_views import inmuebles_usuario_view  # [FASE 2]

urlpatterns = [
    path("", get_catalogo_tramites),
    path("categorias/", get_categorias_tramite),
    path("estados-solicitud/", get_estados_solicitud),
    # path("inmuebles/", inmuebles_usuario_view),  # [FASE 2]
    path("solicitudes/", get_mis_solicitudes),
    path("solicitudes/<uuid:solicitud_id>/", get_detalle_solicitud),
    path("solicitudes/<uuid:solicitud_id>/documentos/", post_subir_documento_solicitud),
    path("solicitudes/<uuid:solicitud_id>/cita/", post_agendar_cita),
    path("documentos/<uuid:documento_id>/descargar/", get_descargar_documento_seguro),
    path("verificar/<str:identificador>/", get_verificar_qr_publico),
    path("backoffice/solicitudes/", get_backoffice_solicitudes),
    path("backoffice/solicitudes/<uuid:solicitud_id>/", get_backoffice_detalle_solicitud),
    path("backoffice/solicitudes/<uuid:solicitud_id>/estado/", post_backoffice_cambiar_estado),
    path("backoffice/documentos/<uuid:documento_id>/revisar/", patch_backoffice_revisar_documento),
    path("backoffice/tramites/<slug:slug>/versionar/", patch_backoffice_versionar_tramite),
    path("<slug:slug>/", get_detalle_tramite),
    path("<slug:slug>/evaluar/", post_evaluar_caso_exacto),
    path("<slug:slug>/solicitudes/", post_crear_solicitud),
]
