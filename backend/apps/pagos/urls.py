from django.urls import path
from apps.pagos.views import (
    get_bancos_sudeban,
    get_captura_pago_movil,
    get_detalle_orden_pago,
    post_crear_orden_pago,
    post_reportar_pago_movil,
    post_verificar_pago_movil,
)

urlpatterns = [
    path("bancos/", get_bancos_sudeban),
    path("ordenes/", post_crear_orden_pago),
    path("ordenes/<str:codigo_orden>/", get_detalle_orden_pago),
    path("ordenes/<str:codigo_orden>/reportar-pago/", post_reportar_pago_movil),
    path("ordenes/<str:codigo_orden>/verificar/", post_verificar_pago_movil),
    path("reportes/<int:reporte_id>/captura/", get_captura_pago_movil),
]
