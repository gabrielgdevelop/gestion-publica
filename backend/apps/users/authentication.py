import time
from typing import Any

from django.conf import settings
from django.core.cache import cache
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

ACCESS_COOKIE_NAME = "tramitesve_access"
REFRESH_COOKIE_NAME = "tramitesve_refresh"
REVOCACION_PREFIX = "jwt_revocado:"


def _clave_revocacion(jti: str) -> str:
    return f"{REVOCACION_PREFIX}{jti}"


def esta_token_revocado(jti: str | None) -> bool:
    if not jti:
        return False
    return bool(cache.get(_clave_revocacion(str(jti))))


def revocar_token_en_cache(raw_token: str | None, *, es_refresh: bool = False) -> None:
    """Registra el JTI del token en Redis hasta su expiración para invalidarlo al instante."""
    if not raw_token:
        return
    try:
        token = RefreshToken(raw_token) if es_refresh else AccessToken(raw_token)
    except TokenError:
        return

    jti = token.get("jti")
    exp = token.get("exp")
    if not jti:
        return

    ttl = max(int(exp - time.time()), 60) if exp else 86400
    cache.set(_clave_revocacion(str(jti)), True, timeout=ttl)


def adjuntar_cookies_sesion(
    response: Response,
    access_token: str,
    refresh_token: str | None = None,
) -> Response:
    """Adjunta JWTs exclusivamente en cookies HttpOnly gestionadas por Django."""
    secure = not settings.DEBUG
    access_max_age = int(settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds())
    refresh_max_age = int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds())

    response.set_cookie(
        key=ACCESS_COOKIE_NAME,
        value=access_token,
        max_age=access_max_age,
        httponly=True,
        secure=secure,
        samesite="Lax",
        path="/",
    )
    if refresh_token:
        response.set_cookie(
            key=REFRESH_COOKIE_NAME,
            value=refresh_token,
            max_age=refresh_max_age,
            httponly=True,
            secure=secure,
            samesite="Lax",
            path="/",
        )
    return response


def limpiar_cookies_sesion(response: Response) -> Response:
    response.delete_cookie(ACCESS_COOKIE_NAME, path="/", samesite="Lax")
    response.delete_cookie(REFRESH_COOKIE_NAME, path="/", samesite="Lax")
    return response


class CookieJWTAuthentication(JWTAuthentication):
    """Autenticación JWT desde cookie HttpOnly (con soporte opcional Bearer para APIs/tests) y revocación Redis."""

    def authenticate(self, request: Request) -> tuple[Any, Any] | None:
        header = self.get_header(request)
        if header is not None:
            raw_token = self.get_raw_token(header)
        else:
            raw_cookie = request.COOKIES.get(ACCESS_COOKIE_NAME)
            raw_token = raw_cookie.encode("utf-8") if raw_cookie else None

        if raw_token is None:
            return None

        validated_token = self.get_validated_token(raw_token)
        if esta_token_revocado(validated_token.get("jti")):
            raise AuthenticationFailed("Tu sesión fue cerrada. Inicia sesión nuevamente.")

        return self.get_user(validated_token), validated_token
