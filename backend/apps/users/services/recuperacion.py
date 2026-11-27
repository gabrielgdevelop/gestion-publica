"""Servicios de Recuperación de Contraseña y Recuperación de Cuenta (con verificación de cédula + OTP)."""

import random
import re
from django.conf import settings
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.mail import send_mail
from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.users.models import Perfil
from .sesion import construir_payload_sesion

OTP_TTL_SECONDS = 600  # 10 minutos
MAX_OTP_INTENTOS = 5


def _solo_digitos(valor: str) -> str:
    return re.sub(r"\D+", "", str(valor or ""))


def _enmascarar_nombre(perfil: Perfil) -> str:
    base = (perfil.nombre_mostrar or "").strip()
    if not base:
        return "C***"
    partes = base.split()
    return " ".join(f"{p[:1]}***" if len(p) > 1 else p for p in partes[:3])


def _enmascarar_documento(perfil: Perfil) -> str:
    digitos = _solo_digitos(perfil.numero_documento)
    pref = perfil.tipo_documento.codigo if perfil.tipo_documento_id else "V"
    if len(digitos) <= 3:
        return f"{pref}-***"
    return f"{pref}-****{digitos[-3:]}"


def _buscar_usuario_por_correo(email: str) -> tuple[User, Perfil]:
    email_norm = (email or "").strip().lower()
    if not email_norm:
        raise ValidationError({"detail": "Debes ingresar tu correo electrónico."})
    user = (
        User.objects.select_related("perfil__tipo_documento")
        .filter(email__iexact=email_norm, is_active=True)
        .first()
    )
    if not user or not getattr(user, "perfil", None):
        raise ValidationError(
            {"detail": "No encontramos ninguna cuenta registrada con ese correo electrónico."}
        )
    return user, user.perfil


def _enviar_codigo_recuperacion(email: str, codigo: str, proposito: str) -> None:
    asunto = f"TrámitesVE · Código de seguridad para {proposito}: {codigo}"
    cuerpo = (
        f"Hola,\n\n"
        f"Recibimos una solicitud para {proposito} en tu cuenta de TrámitesVE.\n\n"
        f"Tu código de verificación es:\n\n"
        f"    {codigo}\n\n"
        f"Este código vence en 10 minutos. Si no realizaste esta solicitud, ignora este correo.\n\n"
        f"— Plataforma Oficial TrámitesVE"
    )
    send_mail(
        subject=asunto,
        message=cuerpo,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[email],
        fail_silently=False,
    )


def _validar_claves_coincidentes(nueva_password: str, confirmar_password: str) -> str:
    p1 = str(nueva_password or "")
    p2 = str(confirmar_password or "")
    if len(p1) < 8:
        raise ValidationError({"detail": "La nueva contraseña debe tener al menos 8 caracteres."})
    if p1 != p2:
        raise ValidationError({"detail": "Las contraseñas ingresadas no coinciden."})
    return p1


# ---------------------------------------------------------------------------
# FLUJO 1: RECUPERAR CONTRASEÑA (Correo -> OTP -> Nueva contraseña x2)
# ---------------------------------------------------------------------------

def solicitar_recuperacion_clave(email: str) -> dict:
    user, perfil = _buscar_usuario_por_correo(email)
    email_norm = user.email.strip().lower()
    codigo = f"{random.randint(0, 999999):06d}"
    cache.set(
        f"pwd_reset_otp:{email_norm}",
        {"codigo": codigo, "intentos": 0, "user_id": user.id},
        timeout=OTP_TTL_SECONDS,
    )
    _enviar_codigo_recuperacion(email_norm, codigo, "recuperar tu contraseña")
    return {
        "ok": True,
        "email": email_norm,
        "nombre_enmascarado": _enmascarar_nombre(perfil),
        "detail": "Te enviamos un código de 6 dígitos a tu correo electrónico.",
    }


@transaction.atomic
def confirmar_recuperacion_clave(
    *,
    email: str,
    codigo: str,
    nueva_password: str,
    confirmar_password: str,
) -> dict:
    user, _ = _buscar_usuario_por_correo(email)
    email_norm = user.email.strip().lower()
    clave_final = _validar_claves_coincidentes(nueva_password, confirmar_password)

    cache_key = f"pwd_reset_otp:{email_norm}"
    datos = cache.get(cache_key)
    if not datos:
        raise ValidationError(
            {"detail": "El código ha expirado o no fue solicitado. Pide un código nuevo."}
        )

    if str(codigo or "").strip() != str(datos["codigo"]):
        datos["intentos"] = int(datos.get("intentos", 0)) + 1
        if datos["intentos"] >= MAX_OTP_INTENTOS:
            cache.delete(cache_key)
            raise ValidationError(
                {"detail": "Demasiados intentos incorrectos. Solicita un nuevo código."}
            )
        cache.set(cache_key, datos, timeout=OTP_TTL_SECONDS)
        raise ValidationError({"detail": "El código de verificación es incorrecto."})

    user.set_password(clave_final)
    user.save(update_fields=["password"])
    cache.delete(cache_key)
    return {
        "ok": True,
        "detail": "Tu contraseña ha sido actualizada correctamente. Ya puedes iniciar sesión.",
    }


# ---------------------------------------------------------------------------
# FLUJO 2: RECUPERAR CUENTA (Correo -> Verificar Cédula -> OTP -> Clave + Login)
# ---------------------------------------------------------------------------

def buscar_cuenta_para_recuperar(email: str) -> dict:
    user, perfil = _buscar_usuario_por_correo(email)
    return {
        "existe": True,
        "email": user.email.strip().lower(),
        "nombre_enmascarado": _enmascarar_nombre(perfil),
        "tipo_documento": perfil.tipo_documento.codigo if perfil.tipo_documento_id else "V",
        "documento_enmascarado": _enmascarar_documento(perfil),
        "detail": "Cuenta encontrada. Ahora valida tu número de cédula o documento asociado.",
    }


def verificar_cedula_y_enviar_otp(email: str, numero_documento: str) -> dict:
    user, perfil = _buscar_usuario_por_correo(email)
    email_norm = user.email.strip().lower()

    lock_key = f"acct_rec_ced_fail:{email_norm}"
    fallos = int(cache.get(lock_key) or 0)
    if fallos >= MAX_OTP_INTENTOS:
        raise ValidationError(
            {"detail": "Has excedido los intentos de verificación de cédula. Intenta en 10 minutos."}
        )

    ingresado = _solo_digitos(numero_documento)
    registrado = _solo_digitos(perfil.numero_documento)
    if not ingresado or ingresado != registrado:
        cache.set(lock_key, fallos + 1, timeout=OTP_TTL_SECONDS)
        raise ValidationError(
            {"detail": "El número de cédula/documento no coincide con la cuenta encontrada."}
        )

    cache.delete(lock_key)
    codigo = f"{random.randint(0, 999999):06d}"
    cache.set(
        f"acct_rec_otp:{email_norm}",
        {"codigo": codigo, "intentos": 0, "user_id": user.id, "identidad_verificada": True},
        timeout=OTP_TTL_SECONDS,
    )
    _enviar_codigo_recuperacion(email_norm, codigo, "recuperar el acceso a tu cuenta")
    return {
        "ok": True,
        "email": email_norm,
        "detail": "Identidad confirmada. Te enviamos un código de 6 dígitos a tu correo para cambiar la contraseña y acceder.",
    }


@transaction.atomic
def completar_recuperacion_cuenta(
    *,
    email: str,
    codigo: str,
    nueva_password: str,
    confirmar_password: str,
) -> dict:
    user, perfil = _buscar_usuario_por_correo(email)
    email_norm = user.email.strip().lower()
    clave_final = _validar_claves_coincidentes(nueva_password, confirmar_password)

    cache_key = f"acct_rec_otp:{email_norm}"
    datos = cache.get(cache_key)
    if not datos or not datos.get("identidad_verificada"):
        raise ValidationError(
            {"detail": "Tu sesión de recuperación expiró. Vuelve a verificar tu correo y cédula."}
        )

    if str(codigo or "").strip() != str(datos["codigo"]):
        datos["intentos"] = int(datos.get("intentos", 0)) + 1
        if datos["intentos"] >= MAX_OTP_INTENTOS:
            cache.delete(cache_key)
            raise ValidationError(
                {"detail": "Demasiados intentos incorrectos. Reinicia la recuperación de cuenta."}
            )
        cache.set(cache_key, datos, timeout=OTP_TTL_SECONDS)
        raise ValidationError({"detail": "El código de verificación es incorrecto."})

    user.set_password(clave_final)
    user.save(update_fields=["password"])
    cache.delete(cache_key)
    return construir_payload_sesion(user, perfil)
