"""Servicios de Recuperación de Contraseña y Recuperación de Cuenta (teléfono / última clave / OTP)."""

import random
import re
from django.contrib.auth.models import User
from django.core.cache import cache
from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.users.models import Perfil
from .correo_otp import enviar_correo_otp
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


def _enmascarar_telefono(telefono: str) -> str | None:
    digitos = _solo_digitos(telefono)
    if len(digitos) < 7:
        return None
    return f"{digitos[:4]}****{digitos[-3:]}"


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


def _enviar_codigo_recuperacion(email: str, codigo: str, motivo: str, nombre: str = "") -> None:
    enviar_correo_otp(
        email=email,
        codigo=codigo,
        nombre=nombre,
        motivo=motivo,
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
    _enviar_codigo_recuperacion(
        email_norm,
        codigo,
        motivo="recuperar_clave",
        nombre=perfil.nombres or perfil.nombre_mostrar,
    )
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
# FLUJO 2: RECUPERAR CUENTA (Sin exponer ni pedir cédula)
#   - Si tiene teléfono registrado -> verifica teléfono -> OTP al correo -> nueva clave
#   - Si no tiene teléfono -> verifica última contraseña (si la sabe, cambia directo)
#   - Si no recuerda teléfono ni contraseña -> OTP al correo -> nueva clave
# ---------------------------------------------------------------------------

def buscar_cuenta_para_recuperar(email: str) -> dict:
    user, perfil = _buscar_usuario_por_correo(email)
    tel_mask = _enmascarar_telefono(perfil.telefono)
    tiene_telefono = tel_mask is not None
    return {
        "existe": True,
        "email": user.email.strip().lower(),
        "nombre_enmascarado": _enmascarar_nombre(perfil),
        "tiene_telefono": tiene_telefono,
        "telefono_enmascarado": tel_mask,
        "metodo_sugerido": "telefono" if tiene_telefono else "ultima_clave",
        "detail": (
            "Cuenta encontrada. Confirma el número de teléfono asociado a tu cuenta."
            if tiene_telefono
            else "Cuenta encontrada. Ingresa la última contraseña que recuerdes o solicita un código a tu correo."
        ),
    }


def verificar_acceso_recuperacion(
    *,
    email: str,
    metodo: str,
    telefono: str = "",
    ultima_password: str = "",
) -> dict:
    user, perfil = _buscar_usuario_por_correo(email)
    email_norm = user.email.strip().lower()
    metodo_norm = (metodo or "").strip().lower()

    lock_key = f"acct_rec_fail:{email_norm}"
    fallos = int(cache.get(lock_key) or 0)
    if fallos >= MAX_OTP_INTENTOS:
        raise ValidationError(
            {"detail": "Has excedido los intentos de verificación. Intenta nuevamente en 10 minutos."}
        )

    if metodo_norm == "telefono":
        registrado = _solo_digitos(perfil.telefono)
        if len(registrado) < 7:
            raise ValidationError(
                {"detail": "Esta cuenta no tiene un número de teléfono registrado. Usa tu última contraseña o solicita un código al correo."}
            )
        ingresado = _solo_digitos(telefono)
        if not ingresado or ingresado != registrado:
            cache.set(lock_key, fallos + 1, timeout=OTP_TTL_SECONDS)
            raise ValidationError(
                {"detail": "El número de teléfono no coincide con el registrado en esta cuenta."}
            )

        cache.delete(lock_key)
        codigo = f"{random.randint(0, 999999):06d}"
        cache.set(
            f"acct_rec_otp:{email_norm}",
            {
                "codigo": codigo,
                "intentos": 0,
                "user_id": user.id,
                "identidad_verificada": True,
                "requiere_otp": True,
            },
            timeout=OTP_TTL_SECONDS,
        )
        _enviar_codigo_recuperacion(
            email_norm,
            codigo,
            motivo="recuperar_cuenta",
            nombre=perfil.nombres or perfil.nombre_mostrar,
        )
        return {
            "ok": True,
            "email": email_norm,
            "requiere_otp": True,
            "detail": "Teléfono confirmado. Te enviamos un código de 6 dígitos a tu correo para definir una nueva contraseña.",
        }

    if metodo_norm == "ultima_clave":
        clave_ingresada = str(ultima_password or "")
        if not clave_ingresada or not user.check_password(clave_ingresada):
            cache.set(lock_key, fallos + 1, timeout=OTP_TTL_SECONDS)
            raise ValidationError(
                {"detail": "La contraseña ingresada no coincide. Si no la recuerdas, solicita un código a tu correo."}
            )

        cache.delete(lock_key)
        cache.set(
            f"acct_rec_otp:{email_norm}",
            {
                "codigo": "",
                "intentos": 0,
                "user_id": user.id,
                "identidad_verificada": True,
                "requiere_otp": False,
            },
            timeout=OTP_TTL_SECONDS,
        )
        return {
            "ok": True,
            "email": email_norm,
            "requiere_otp": False,
            "detail": "Contraseña verificada. Ahora puedes establecer tu nueva contraseña e ingresar de inmediato.",
        }

    if metodo_norm == "otp_correo":
        codigo = f"{random.randint(0, 999999):06d}"
        cache.set(
            f"acct_rec_otp:{email_norm}",
            {
                "codigo": codigo,
                "intentos": 0,
                "user_id": user.id,
                "identidad_verificada": True,
                "requiere_otp": True,
            },
            timeout=OTP_TTL_SECONDS,
        )
        _enviar_codigo_recuperacion(
            email_norm,
            codigo,
            motivo="recuperar_cuenta",
            nombre=perfil.nombres or perfil.nombre_mostrar,
        )
        return {
            "ok": True,
            "email": email_norm,
            "requiere_otp": True,
            "detail": "Te enviamos un código de 6 dígitos a tu correo electrónico para cambiar tu contraseña y recuperar el acceso.",
        }

    raise ValidationError({"detail": "Método de verificación no válido."})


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
            {"detail": "Tu sesión de recuperación expiró. Vuelve a iniciar la verificación."}
        )

    if datos.get("requiere_otp", True):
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
