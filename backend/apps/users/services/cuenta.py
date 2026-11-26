from typing import Any

from django.contrib.auth.models import User
from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.users.models import Perfil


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
    return perfil


@transaction.atomic
def cambiar_correo_cuenta(user: User, password_actual: str, nuevo_email: str) -> User:
    if not user.check_password(password_actual):
        raise ValidationError({"detail": "La contraseña actual es incorrecta."})

    correo_limpio = nuevo_email.strip().lower()
    if correo_limpio == user.email.lower():
        raise ValidationError({"detail": "El nuevo correo coincide con tu correo actual."})

    if User.objects.filter(email__iexact=correo_limpio).exclude(id=user.id).exists():
        raise ValidationError({"detail": "Ese correo electrónico ya está asociado a otra cuenta."})

    user.email = correo_limpio
    user.save(update_fields=["email"])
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
