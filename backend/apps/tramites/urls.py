from django.urls import path

from apps.tramites.views.backoffice_views import (
    get_backoffice_detalle_solicitud,
    get_backoffice_solicitudes,
    patch_backoffice_revisar_documento,
    patch_backoffice_versionar_tramite,
    post_backoffice_agendar_cita,
    post_backoffice_autorizar_cita_superior,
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
    post_agendar_cita,
    post_crear_solicitud,
)
from apps.tramites.views.master_y_gobernanza_views import (
    get_backoffice_bandeja_v2,
    get_backoffice_outbox,
    get_comprobante_pdf_solicitud,
    get_investigaciones_alertas,
    get_investigaciones_auditoria,
    get_mi_boveda,
    get_mis_alertas_vencimiento,
    get_verificar_qr_imagen,
    get_verificar_qr_pdf,
    get_verificar_qr_polimorfico,
    master_crear_tramite,
    master_dag,
    master_instituciones,
    master_versionar_tramite,
    mensajes_expediente,
    post_autoevaluar_tramite,
    post_autogestion_ejecutiva,
    post_backoffice_aprobar_expediente,
    post_backoffice_revisar_doc_v2,
    post_diagnosticar_recuperacion,
    post_iniciar_expediente_v2,
    post_reintentar_outbox,
    post_solicitar_otp_ejecutivo,
    post_subir_o_subsanar_documento,
)

urlpatterns = [
    path("", get_catalogo_tramites),
    path("categorias/", get_categorias_tramite),
    path("estados-solicitud/", get_estados_solicitud),
    path("recuperar/diagnosticar/", post_diagnosticar_recuperacion),
    path("verificar/<str:token>/", get_verificar_qr_polimorfico),
    path("verificar/<str:token>/qr/", get_verificar_qr_imagen),
    path("verificar/<str:token>/pdf/", get_verificar_qr_pdf),
    path("boveda/", get_mi_boveda),
    path("boveda/vencimientos/", get_mis_alertas_vencimiento),
    # Expedientes ciudadanos
    path("solicitudes/", get_mis_solicitudes),
    path("solicitudes/iniciar/", post_iniciar_expediente_v2),
    path("solicitudes/<int:solicitud_id>/", get_detalle_solicitud),
    path("solicitudes/<int:solicitud_id>/comprobante-pdf/", get_comprobante_pdf_solicitud),
    path("solicitudes/<int:solicitud_id>/documentos/", post_subir_documento_solicitud),
    path("solicitudes/<int:solicitud_id>/subsanar/", post_subir_o_subsanar_documento),
    path("solicitudes/<int:solicitud_id>/mensajes/", mensajes_expediente),
    path("solicitudes/<int:solicitud_id>/cita/", post_agendar_cita),
    path("documentos/<str:documento_id>/descargar/", get_descargar_documento_seguro),
    # Backoffice multi-institucional + Outbox + Autogestión Presidencial OTP
    path("backoffice/bandeja/", get_backoffice_bandeja_v2),
    path("backoffice/solicitudes/", get_backoffice_solicitudes),
    path("backoffice/solicitudes/<int:solicitud_id>/", get_backoffice_detalle_solicitud),
    path("backoffice/solicitudes/<int:solicitud_id>/estado/", post_backoffice_cambiar_estado),
    path("backoffice/solicitudes/<int:solicitud_id>/cita/", post_backoffice_agendar_cita),
    path("backoffice/solicitudes/<int:solicitud_id>/cita/autorizar/", post_backoffice_autorizar_cita_superior),
    path("backoffice/expedientes/<int:solicitud_id>/aprobar/", post_backoffice_aprobar_expediente),
    path("backoffice/expedientes/<int:solicitud_id>/solicitar-otp-ejecutivo/", post_solicitar_otp_ejecutivo),
    path("backoffice/expedientes/<int:solicitud_id>/autogestion-ejecutiva/", post_autogestion_ejecutiva),
    path("backoffice/documentos/<int:documento_id>/revisar/", patch_backoffice_revisar_documento),
    path("backoffice/documentos/<int:documento_id>/revisar-v2/", post_backoffice_revisar_doc_v2),
    path("backoffice/tramites/<slug:slug>/versionar/", patch_backoffice_versionar_tramite),
    path("backoffice/outbox/", get_backoffice_outbox),
    path("backoffice/outbox/<int:evento_id>/reintentar/", post_reintentar_outbox),
    # Inspectoría anticorrupción (solo lectura)
    path("investigaciones/alertas/", get_investigaciones_alertas),
    path("investigaciones/auditoria/", get_investigaciones_auditoria),
    # Ministro Master (creación en vivo de entes, trámites, versiones y DAG)
    path("master/instituciones/", master_instituciones),
    path("master/tramites/", master_crear_tramite),
    path("master/tramites/<slug:slug>/versionar/", master_versionar_tramite),
    path("master/dag/", master_dag),
    # Catálogo y motor de reglas por slug (al final para no capturar rutas estáticas)
    path("<slug:slug>/", get_detalle_tramite),
    path("<slug:slug>/evaluar/", post_evaluar_caso_exacto),
    path("<slug:slug>/autoevaluar/", post_autoevaluar_tramite),
    path("<slug:slug>/solicitudes/", post_crear_solicitud),
]
