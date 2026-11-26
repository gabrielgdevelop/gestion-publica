from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from apps.users.views.auth_views import (
    get_mi_sesion,
    get_roles_funcionario,
    get_tipos_documento,
    patch_mi_direccion,
    post_confirmar_registro,
    post_iniciar_registro,
    post_login,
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
    path("me/", get_mi_sesion),
    path("mi-direccion/", patch_mi_direccion),
    path("token/refresh/", TokenRefreshView.as_view()),
    path("ubicaciones/estados/", get_estados),
    path("ubicaciones/estados/<uuid:estado_id>/municipios/", get_municipios),
    path("ubicaciones/municipios/<uuid:municipio_id>/parroquias/", get_parroquias),
]
