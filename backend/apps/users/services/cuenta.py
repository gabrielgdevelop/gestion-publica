import secrets
from smtplib import SMTPException
from typing import Any

from django.contrib.auth.models import User
from django.core.cache import cache
from django.db import transaction
from rest_framework.exceptions import ValidationError

from datetime import date
from django.core.exceptions import ValidationError as DjangoValidationError
from apps.users.models import Perfil, Sexo
from .correo_otp import enviar_correo_otp


@transaction.atomic
def actualizar_datos_perfil(user: User, perfil: Perfil, datos: dict[str, Any]) -> Perfil:
    if perfil.tipo_persona == Perfil.TipoPersona.NATURAL:
        nombres = datos.get("nombres", perfil.nombres).strip()
        apellidos = datos.get("apellidos", perfil.apellidos).strip()
        if not nombres or not apellidos:
            raise ValidationError({"detail": "Ingresa tus nombres y apellidos."})
        perfil.nombres = nombres
        perfil.apellidos = apellidos
        user.first_name = nombres[:150]
        user.last_name = apellidos[:150]
        user.save(update_fields=["first_name", "last_name"])

        if "fecha_nacimiento" in datos:
            fecha_nac = datos["fecha_nacimiento"]
            if fecha_nac and fecha_nac > date.today():
                raise ValidationError({"detail": "La fecha de nacimiento no puede ser futura."})
            perfil.fecha_nacimiento = fecha_nac

        if "sexo" in datos:
            sexo_cod = (datos["sexo"] or "").strip().upper()
            if sexo_cod in ("M", "F"):
                sexo_obj, _ = Sexo.objects.get_or_create(
                    codigo=sexo_cod,
                    defaults={"nombre": "Masculino" if sexo_cod == "M" else "Femenino"},
                )
                perfil.sexo = sexo_obj
            elif sexo_cod == "":
                perfil.sexo = None
    else:
        org = datos.get("nombre_organizacion", perfil.nombre_organizacion).strip()
        firma = datos.get("firma_personal", perfil.firma_personal).strip()
        if not org or not firma:
            raise ValidationError({"detail": "Ingresa el nombre de la organización y su firma personal."})
        perfil.nombre_organizacion = org
        perfil.firma_personal = firma

    if "telefono" in datos:
        perfil.telefono = datos["telefono"].strip()

    perfil.save()

    if "rif" in datos:
        try:
            perfil.asignar_rif(datos["rif"] or "", es_principal=True)
        except DjangoValidationError as exc:
            raise ValidationError({"detail": exc.messages[0] if exc.messages else str(exc)}) from exc

    return perfil


def iniciar_cambio_correo_otp(user: User, perfil: Perfil, password_actual: str, nuevo_email: str) -> str:
    if not user.check_password(password_actual):
        raise ValidationError({"detail": "La contraseña actual es incorrecta."})

    correo_limpio = nuevo_email.strip().lower()
    if correo_limpio == user.email.lower():
        raise ValidationError({"detail": "El nuevo correo coincide con tu correo actual."})

    if User.objects.filter(email__iexact=correo_limpio).exclude(id=user.id).exists():
        raise ValidationError({"detail": "Ese correo electrónico ya está asociado a otra cuenta."})

    codigo = f"{secrets.randbelow(1_000_000):06d}"
    clave = f"cambio_correo_otp:{user.id}"
    cache.set(
        clave,
        {"nuevo_email": correo_limpio, "codigo": codigo},
        timeout=600,
    )

    try:
        enviar_correo_otp(
            correo_limpio,
            codigo,
            nombre=perfil.nombre_mostrar,
            para_cambio_correo=True,
        )
    except (OSError, SMTPException) as exc:
        cache.delete(clave)
        raise ValidationError(
            {"detail": "No pudimos enviar el código al nuevo correo. Intenta nuevamente."}
        ) from exc

    return correo_limpio


@transaction.atomic
def confirmar_cambio_correo_otp(user: User, codigo: str) -> User:
    clave = f"cambio_correo_otp:{user.id}"
    pendiente = cache.get(clave)
    if not pendiente or pendiente["codigo"] != codigo.strip():
        raise ValidationError({"detail": "Código incorrecto o expirado."})

    nuevo_email = pendiente["nuevo_email"]
    if User.objects.filter(email__iexact=nuevo_email).exclude(id=user.id).exists():
        raise ValidationError({"detail": "Ese correo electrónico ya fue registrado por otra cuenta."})

    user.email = nuevo_email
    user.save(update_fields=["email"])
    cache.delete(clave)
    return user


@transaction.atomic
def cambiar_password_cuenta(user: User, password_actual: str, nueva_password: str) -> User:
    if not user.check_password(password_actual):
        raise ValidationError({"detail": "La contraseña actual es incorrecta."})

    if password_actual == nueva_password:
        raise ValidationError({"detail": "La nueva contraseña debe ser distinta a la actual."})

    user.set_password(nueva_password)
    user.save(update_fields=["password"])
    return user
