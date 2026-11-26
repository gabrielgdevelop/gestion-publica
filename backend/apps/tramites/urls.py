from django.urls import path
from apps.tramites.views.backoffice_views import patch_backoffice_versionar_tramite
from apps.tramites.views.catalogo_views import (
    get_catalogo_tramites,
    get_detalle_tramite,
    post_evaluar_caso_exacto,
)
from apps.tramites.views.prevalidacion_views import (
    get_mis_comprobantes,
    get_verificar_qr_publico,
    post_generar_comprobante,
    post_subir_documento_prevalidado,
)

urlpatterns = [
    path("", get_catalogo_tramites),
    path("mis-comprobantes/", get_mis_comprobantes),
    path("verificar/<uuid:comprobante_id>/", get_verificar_qr_publico),
    path("comprobantes/<uuid:comprobante_id>/documentos/", post_subir_documento_prevalidado),
    path("<slug:slug>/", get_detalle_tramite),
    path("<slug:slug>/evaluar/", post_evaluar_caso_exacto),
    path("<slug:slug>/comprobante/", post_generar_comprobante),
    path("backoffice/<slug:slug>/versionar/", patch_backoffice_versionar_tramite),
]