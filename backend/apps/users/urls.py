from django.urls import path

from apps.users.views.auth_views import (
    get_mi_sesion,
    get_roles_funcionario,
    get_tipos_documento,
    patch_mi_direccion,
    post_confirmar_registro,
    post_iniciar_registro,
    post_login,
    post_logout,
    post_refresh_sesion,
    post_switch_context,
    post_verificar_cedula_ocr,
)
from apps.users.views.cuenta_views import (
    patch_cambiar_password,
    patch_mi_perfil,
    post_confirmar_cambio_correo,
    post_iniciar_cambio_correo,
)
from apps.users.views.recuperacion_views import (
    post_buscar_cuenta_recuperacion,
    post_completar_recuperacion_cuenta,
    post_confirmar_recuperacion_clave,
    post_solicitar_recuperacion_clave,
    post_verificar_cedula_recuperacion,
)
from apps.users.views.ubicacion_views import (
    get_estados,
    get_municipios,
    get_parroquias,
)

urlpatterns = [
    path("tipos-documento/", get_tipos_documento),
    path("roles-funcionario/", get_roles_funcionario),
    path("registro/iniciar/", post_iniciar_registro),
    path("registro/confirmar/", post_confirmar_registro),
    path("login/", post_login),
    path("logout/", post_logout),
    path("recuperar-clave/solicitar/", post_solicitar_recuperacion_clave),
    path("recuperar-clave/confirmar/", post_confirmar_recuperacion_clave),
    path("recuperar-cuenta/buscar/", post_buscar_cuenta_recuperacion),
    path("recuperar-cuenta/verificar-cedula/", post_verificar_cedula_recuperacion),
    path("recuperar-cuenta/restablecer/", post_completar_recuperacion_cuenta),
    path("switch-context/", post_switch_context),
    path("verificar-cedula-ocr/", post_verificar_cedula_ocr),
    path("me/", get_mi_sesion),
    path("mi-perfil/", patch_mi_perfil),
    path("mi-direccion/", patch_mi_direccion),
    path("seguridad/correo/iniciar/", post_iniciar_cambio_correo),
    path("seguridad/correo/confirmar/", post_confirmar_cambio_correo),
    path("seguridad/password/", patch_cambiar_password),
    path("token/refresh/", post_refresh_sesion),
    path("ubicaciones/estados/", get_estados),
    path("ubicaciones/estados/<int:estado_id>/municipios/", get_municipios),
    path("ubicaciones/municipios/<int:municipio_id>/parroquias/", get_parroquias),
]
