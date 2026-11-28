from rest_framework import status
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    parser_classes,
    permission_classes,
    throttle_classes,
)
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.mensajes import obtener_mensaje
from apps.core.services.auditoria import registrar_auditoria
from apps.core.throttles import AuthBurstThrottle
from apps.users.authentication import (
    ACCESS_COOKIE_NAME,
    REFRESH_COOKIE_NAME,
    adjuntar_cookies_sesion,
    esta_token_revocado,
    limpiar_cookies_sesion,
    revocar_token_en_cache,
)
from apps.users.selectors.usuario_selectors import (
    listar_asignaciones_activas_perfil,
    listar_roles_funcionario,
    listar_tipos_documento_activos,
    obtener_perfil_por_user,
)
from apps.users.serializers.auth_serializers import (
    ConfirmarRegistroSerializer,
    DireccionInputSerializer,
    IniciarRegistroSerializer,
    LoginEmailSerializer,
    RolFuncionarioSerializer,
    TipoDocumentoSerializer,
)
from apps.users.services.login import autenticar_por_correo
from apps.users.services.ocr_cedula import analizar_imagen_cedula
from apps.users.services.registro import (
    actualizar_direccion_perfil,
    confirmar_registro_otp,
    iniciar_registro_otp,
)
from apps.users.services.sesion import construir_payload_sesion, serializar_usuario_sesion


@api_view(["GET"])
@permission_classes([AllowAny])
def get_tipos_documento(request: Request) -> Response:
    tipo_persona = request.query_params.get("tipo_persona")
    tipos = listar_tipos_documento_activos(tipo_persona=tipo_persona)
    return Response(TipoDocumentoSerializer(tipos, many=True).data)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_roles_funcionario(request: Request) -> Response:
    return Response(RolFuncionarioSerializer(listar_roles_funcionario(), many=True).data)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([AuthBurstThrottle])
def post_iniciar_registro(request: Request) -> Response:
    serializer = IniciarRegistroSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    email = iniciar_registro_otp(serializer.validated_data)
    registrar_auditoria(request, "REGISTRO_OTP_INICIADO", "Perfil", detalle={"email": email})
    return Response(
        {
            "detail": "Te enviamos un código de verificación a tu correo electrónico.",
            "email": email,
        }
    )


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([AuthBurstThrottle])
def post_confirmar_registro(request: Request) -> Response:
    serializer = ConfirmarRegistroSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    payload = confirmar_registro_otp(email=data["email"], codigo=data["codigo"])
    registrar_auditoria(
        request,
        "REGISTRO_COMPLETADO",
        "Perfil",
        entidad_id=payload["usuario"]["uuid"],
    )
    resp = Response(
        {"usuario": payload["usuario"], "access": payload["access"]},
        status=status.HTTP_201_CREATED,
    )
    return adjuntar_cookies_sesion(resp, payload["access"], payload["refresh"])


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([AuthBurstThrottle])
def post_login(request: Request) -> Response:
    serializer = LoginEmailSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    payload = autenticar_por_correo(email=data["email"], password=data["password"])
    registrar_auditoria(
        request,
        "LOGIN_EXITOSO",
        "Perfil",
        entidad_id=payload["usuario"]["uuid"],
    )
    resp = Response({"usuario": payload["usuario"], "access": payload["access"]})
    return adjuntar_cookies_sesion(resp, payload["access"], payload["refresh"])


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def post_switch_context(request: Request) -> Response:
    """Contexto Dual JWT: alterna entre CIUDADANO y cualquier asignación institucional activa."""
    perfil = obtener_perfil_por_user(request.user)
    if not perfil:
        return Response({"detail": "Perfil no encontrado."}, status=status.HTTP_404_NOT_FOUND)

    target_scope = (request.data.get("target_scope") or "").strip().upper()
    if target_scope == "CIUDADANO":
        nuevo_scope = "CIUDADANO"
    else:
        asignaciones = list(listar_asignaciones_activas_perfil(perfil))
        encontrada = None
        for a in asignaciones:
            scope_cand = f"FUNCIONARIO:{a.institucion.siglas.upper()}:{a.rol.codigo.upper()}"
            if target_scope in (scope_cand, a.institucion.siglas.upper(), "FUNCIONARIO"):
                encontrada = scope_cand
                break
        if not encontrada:
            return Response(
                obtener_mensaje("MSG_SIN_PERMISO_ENTE"),
                status=status.HTTP_403_FORBIDDEN,
            )
        nuevo_scope = encontrada

    payload = construir_payload_sesion(request.user, perfil, active_scope=nuevo_scope)
    registrar_auditoria(
        request,
        "SWITCH_CONTEXT_JWT",
        "Perfil",
        entidad_id=str(perfil.id),
        detalle={"active_scope": nuevo_scope},
    )
    resp = Response(
        {
            "usuario": payload["usuario"],
            "active_scope": nuevo_scope,
            "access": payload["access"],
        }
    )
    return adjuntar_cookies_sesion(resp, payload["access"], payload["refresh"])


@api_view(["POST"])
@permission_classes([AllowAny])
@parser_classes([MultiPartParser, FormParser])
def post_verificar_cedula_ocr(request: Request) -> Response:
    """IdentityGuard local (OpenCV + Tesseract SPA): verifica foto de cédula sin APIs externas."""
    archivo = request.FILES.get("imagen") or request.FILES.get("archivo")
    numero_doc = (request.data.get("numero_documento") or "").strip()

    if not archivo:
        return Response(
            obtener_mensaje("MSG_OCR_FALLIDO", detalle="Debes adjuntar la imagen de tu cédula."),
            status=status.HTTP_400_BAD_REQUEST,
        )

    if getattr(request.user, "is_authenticated", False) and not numero_doc:
        perfil = obtener_perfil_por_user(request.user)
        if perfil:
            numero_doc = perfil.numero_documento

    resultado = analizar_imagen_cedula(archivo.read(), numero_doc)
    fecha_nac_silenciosa = resultado.pop("fecha_nacimiento_detectada", None)

    if resultado["verificado"] and fecha_nac_silenciosa:
        import re
        from django.core.cache import cache

        doc_digits = re.sub(r"\D", "", str(resultado.get("documento_detectado") or numero_doc))
        if doc_digits:
            cache.set(f"ocr_fnac:{doc_digits}", fecha_nac_silenciosa, timeout=1200)

    if resultado["verificado"] and getattr(request.user, "is_authenticated", False):
        perfil = obtener_perfil_por_user(request.user)
        if perfil:
            campos_upd = ["identidad_verificada_ocr", "actualizado_en"]
            perfil.identidad_verificada_ocr = True
            if fecha_nac_silenciosa and not perfil.fecha_nacimiento:
                from datetime import date

                try:
                    perfil.fecha_nacimiento = date.fromisoformat(fecha_nac_silenciosa)
                    campos_upd.append("fecha_nacimiento")
                except ValueError:
                    pass
            perfil.save(update_fields=campos_upd)
            registrar_auditoria(
                request,
                "OCR_CEDULA_VERIFICADA",
                "Perfil",
                entidad_id=str(perfil.id),
                detalle={"confianza": resultado["confianza"]},
            )

    if not resultado["verificado"]:
        return Response(
            obtener_mensaje("MSG_OCR_FALLIDO", ocr=resultado),
            status=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )
    return Response({"ok": True, "ocr": resultado})


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def post_refresh_sesion(request: Request) -> Response:
    raw_refresh = request.COOKIES.get(REFRESH_COOKIE_NAME) or request.data.get("refresh")
    if not raw_refresh:
        return Response(
            {"detail": "Tu sesión venció. Inicia sesión nuevamente."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    try:
        refresh = RefreshToken(raw_refresh)
    except TokenError:
        resp = Response(
            {"detail": "Tu sesión venció. Inicia sesión nuevamente."},
            status=status.HTTP_401_UNAUTHORIZED,
        )
        return limpiar_cookies_sesion(resp)

    if esta_token_revocado(refresh.get("jti")):
        resp = Response(
            {"detail": "Tu sesión fue cerrada. Inicia sesión nuevamente."},
            status=status.HTTP_401_UNAUTHORIZED,
        )
        return limpiar_cookies_sesion(resp)

    nuevo_access = str(refresh.access_token)
    resp = Response({"detail": "Sesión renovada.", "access": nuevo_access})
    return adjuntar_cookies_sesion(resp, nuevo_access)


@api_view(["POST"])
@permission_classes([AllowAny])
def post_logout(request: Request) -> Response:
    revocar_token_en_cache(request.COOKIES.get(ACCESS_COOKIE_NAME), es_refresh=False)
    revocar_token_en_cache(request.COOKIES.get(REFRESH_COOKIE_NAME), es_refresh=True)

    auth_header = request.META.get("HTTP_AUTHORIZATION", "")
    if auth_header.startswith("Bearer "):
        revocar_token_en_cache(auth_header.split(" ", 1)[1].strip(), es_refresh=False)

    if getattr(request.user, "is_authenticated", False):
        registrar_auditoria(request, "LOGOUT_EXITOSO", "Perfil")

    resp = Response({"detail": "Sesión cerrada correctamente."})
    return limpiar_cookies_sesion(resp)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_mi_sesion(request: Request) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    if not perfil:
        return Response({"detail": "Perfil no encontrado."}, status=status.HTTP_404_NOT_FOUND)
    active_scope = None
    if getattr(request, "auth", None) and hasattr(request.auth, "get"):
        active_scope = request.auth.get("active_scope")
    return Response({"usuario": serializar_usuario_sesion(request.user, perfil, active_scope=active_scope)})


@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def patch_mi_direccion(request: Request) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    if not perfil:
        return Response({"detail": "Perfil no encontrado."}, status=status.HTTP_404_NOT_FOUND)

    serializer = DireccionInputSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    perfil_actualizado = actualizar_direccion_perfil(perfil, serializer.validated_data)
    registrar_auditoria(
        request,
        "DIRECCION_ACTUALIZADA",
        "Perfil",
        entidad_id=str(perfil_actualizado.id),
    )
    perfil_refrescado = obtener_perfil_por_user(request.user)
    return Response(
        {"usuario": serializar_usuario_sesion(request.user, perfil_refrescado or perfil_actualizado)}
    )
