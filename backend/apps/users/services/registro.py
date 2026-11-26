import random
import re
from typing import Any
from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.mail import send_mail
from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.users.models import Direccion, Parroquia, Perfil, TipoDocumentoIdentidad
from apps.users.selectors.usuario_selectors import existe_correo, existe_documento
from .sesion import construir_payload_sesion


def obtener_o_crear_direccion(dir_data: dict[str, Any]) -> Direccion:
    try:
        parroquia = Parroquia.objects.select_related("municipio__estado").get(
            id=dir_data["parroquia_id"]
        )
    except Parroquia.DoesNotExist:
        raise ValidationError({"detail": "La parroquia seleccionada no es válida."})

    detalle_limpio = " ".join(dir_data["detalle"].split())
    referencia_limpia = " ".join(dir_data.get("punto_referencia", "").split())

    direccion = Direccion.objects.filter(
        parroquia=parroquia,
        detalle__iexact=detalle_limpio,
    ).first()
    if not direccion:
        direccion = Direccion.objects.create(
            parroquia=parroquia,
            detalle=detalle_limpio,
            punto_referencia=referencia_limpia,
        )
    return direccion


@transaction.atomic
def actualizar_direccion_perfil(perfil: Perfil, dir_data: dict[str, Any]) -> Perfil:
    direccion = obtener_o_crear_direccion(dir_data)
    perfil.direccion = direccion
    perfil.save(update_fields=["direccion", "actualizado_en"])
    return perfil


def iniciar_registro_otp(datos: dict[str, Any]) -> str:
    email = datos["email"].strip().lower()
    numero_doc = datos["numero_documento"].strip()
    tipo_persona = datos["tipo_persona"]

    if existe_correo(email):
        raise ValidationError({"detail": "Este correo ya está registrado."})

    try:
        tipo_doc = TipoDocumentoIdentidad.objects.get(id=datos["tipo_documento_id"], activo=True)
    except TipoDocumentoIdentidad.DoesNotExist:
        raise ValidationError({"detail": "Tipo de documento inválido."})

    if tipo_doc.aplica_a not in (TipoDocumentoIdentidad.AplicaA.AMBOS, tipo_persona):
        raise ValidationError(
            {"detail": f"El tipo de documento {tipo_doc.codigo} no aplica para {tipo_persona}."}
        )

    if tipo_doc.regex_validacion and not re.fullmatch(tipo_doc.regex_validacion, numero_doc):
        raise ValidationError(
            {"detail": f"El formato del documento no cumple con la regla de {tipo_doc.nombre}."}
        )

    if existe_documento(tipo_doc, numero_doc):
        raise ValidationError({"detail": "Este documento ya tiene una cuenta registrada."})

    dir_data = datos.get("direccion")
    if dir_data and not Parroquia.objects.filter(id=dir_data["parroquia_id"]).exists():
        raise ValidationError({"detail": "La parroquia seleccionada no es válida."})

    codigo = f"{random.randint(0, 999999):06d}"

    cache.set(
        f"reg_otp:{email}",
        {
            "email": email,
            "password_hash": make_password(datos["password"]),
            "tipo_persona": tipo_persona,
            "tipo_doc_id": str(tipo_doc.id),
            "numero_doc": numero_doc,
            "telefono": datos.get("telefono", "").strip(),
            "nombres": datos.get("nombres", "").strip(),
            "apellidos": datos.get("apellidos", "").strip(),
            "nombre_organizacion": datos.get("nombre_organizacion", "").strip(),
            "firma_personal": datos.get("firma_personal", "").strip(),
            "direccion": dir_data,
            "codigo": codigo,
        },
        timeout=600,
    )

    smtp_activo = bool(getattr(settings, "EMAIL_HOST", ""))
    try:
        send_mail(
            subject="Código de verificación · TrámitesVE",
            message=(
                f"Hola,\n\nTu código de verificación para TrámitesVE es: {codigo}\n"
                "Expira en 10 minutos. Si no solicitaste este registro, ignora este mensaje."
            ),
            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@tramites.gob.ve"),
            recipient_list=[email],
            fail_silently=False,
        )
    except Exception as exc:
        if smtp_activo:
            raise ValidationError(
                {"detail": "No pudimos enviar el correo de verificación en este momento. Intenta nuevamente."}
            ) from exc

    # En desarrollo sin SMTP, el código solo se registra en los logs del servidor, nunca en la respuesta HTTP.
    if settings.DEBUG and not smtp_activo:
        print(f"\n[TrámitesVE · OTP {email}] -> {codigo}\n", flush=True)

    return email


def confirmar_registro_otp(email: str, codigo: str) -> dict[str, Any]:
    email = email.strip().lower()
    pendiente = cache.get(f"reg_otp:{email}")

    if not pendiente or pendiente["codigo"] != codigo.strip():
        raise ValidationError({"detail": "Código incorrecto o expirado."})

    tipo_doc = TipoDocumentoIdentidad.objects.get(id=pendiente["tipo_doc_id"])
    username_unico = f"{tipo_doc.codigo}-{pendiente['numero_doc']}"
    dir_data = pendiente.get("direccion")

    with transaction.atomic():
        user = User(
            username=username_unico,
            email=email,
            password=pendiente["password_hash"],
            first_name=pendiente["nombres"][:150],
            last_name=pendiente["apellidos"][:150],
        )
        user.save()

        direccion = obtener_o_crear_direccion(dir_data) if dir_data else None

        perfil = Perfil.objects.create(
            user=user,
            tipo_persona=pendiente["tipo_persona"],
            tipo_documento=tipo_doc,
            numero_documento=pendiente["numero_doc"],
            direccion=direccion,
            telefono=pendiente.get("telefono", ""),
            nombres=pendiente["nombres"],
            apellidos=pendiente["apellidos"],
            nombre_organizacion=pendiente["nombre_organizacion"],
            firma_personal=pendiente["firma_personal"],
        )

    cache.delete(f"reg_otp:{email}")
    return construir_payload_sesion(user, perfil)
