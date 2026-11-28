import random
import re
from typing import Any
from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import User
from django.core.cache import cache
from django.db import transaction
from rest_framework.exceptions import ValidationError

from datetime import date
from django.core.exceptions import ValidationError as DjangoValidationError
from apps.users.models import (
    Direccion,
    Parroquia,
    Perfil,
    Sexo,
    TipoDocumentoIdentidad,
    normalizar_numero_documento,
    parsear_rif_canonico,
)
from apps.users.selectors.usuario_selectors import existe_correo, existe_documento
from .correo_otp import enviar_correo_otp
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
    perfil.asignar_direccion(direccion, es_principal=True)
    return perfil


def iniciar_registro_otp(datos: dict[str, Any]) -> str:
    email = datos["email"].strip().lower()
    tipo_persona = datos["tipo_persona"]

    if existe_correo(email):
        raise ValidationError({"detail": "Este correo ya está registrado."})

    try:
        tipo_doc = TipoDocumentoIdentidad.objects.select_related("tipo_persona").get(
            id=datos["tipo_documento_id"], activo=True
        )
    except TipoDocumentoIdentidad.DoesNotExist:
        raise ValidationError({"detail": "Tipo de documento inválido."})

    numero_doc = normalizar_numero_documento(datos["numero_documento"], tipo_doc.codigo)

    if tipo_doc.tipo_persona.codigo != tipo_persona:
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

    es_org = tipo_persona == Perfil.TipoPersona.ORGANIZACION
    denom_principal = (
        datos.get("nombre_organizacion", "").strip() if es_org else datos.get("nombres", "").strip()
    )
    denom_secundaria = (
        datos.get("firma_personal", "").strip() if es_org else datos.get("apellidos", "").strip()
    )

    codigo = f"{random.randint(0, 999999):06d}"

    fecha_nac = datos.get("fecha_nacimiento")
    if fecha_nac and fecha_nac > date.today():
        raise ValidationError({"detail": "La fecha de nacimiento no puede ser futura."})

    sexo_cod = (datos.get("sexo") or "").strip().upper()
    rif_entrada = (datos.get("rif") or "").strip().upper()
    rif_limpio = ""
    if rif_entrada:
        try:
            letra_rif, num9_rif = parsear_rif_canonico(rif_entrada, codigo_tipo_default=tipo_doc.codigo)
            rif_limpio = f"{letra_rif}-{num9_rif[:8]}-{num9_rif[8]}"
        except DjangoValidationError as exc:
            raise ValidationError({"detail": exc.messages[0] if exc.messages else str(exc)}) from exc

    cache.set(
        f"reg_otp:{email}",
        {
            "email": email,
            "password_hash": make_password(datos["password"]),
            "tipo_doc_id": str(tipo_doc.id),
            "numero_doc": numero_doc,
            "telefono": datos.get("telefono", "").strip(),
            "denominacion_principal": denom_principal,
            "denominacion_secundaria": denom_secundaria,
            "fecha_nacimiento": fecha_nac.isoformat() if fecha_nac else None,
            "sexo": sexo_cod,
            "rif": rif_limpio,
            "identidad_verificada_ocr": bool(datos.get("identidad_verificada_ocr", False)),
            "direccion": dir_data,
            "codigo": codigo,
        },
        timeout=600,
    )

    smtp_activo = bool(getattr(settings, "EMAIL_HOST", ""))
    try:
        enviar_correo_otp(email, codigo, nombre=denom_principal)
    except Exception as exc:
        if smtp_activo:
            raise ValidationError(
                {"detail": "No pudimos enviar el correo de verificación en este momento. Intenta nuevamente."}
            ) from exc

    if settings.DEBUG and not smtp_activo:
        print(f"\n[TrámitesVE · OTP {email}] -> {codigo}\n", flush=True)

    return email


def confirmar_registro_otp(email: str, codigo: str) -> dict[str, Any]:
    email = email.strip().lower()
    pendiente = cache.get(f"reg_otp:{email}")

    if not pendiente or pendiente["codigo"] != codigo.strip():
        raise ValidationError({"detail": "Código incorrecto o expirado."})

    tipo_doc = TipoDocumentoIdentidad.objects.select_related("tipo_persona").get(
        id=pendiente["tipo_doc_id"]
    )
    username_unico = f"{tipo_doc.codigo}-{pendiente['numero_doc']}"
    dir_data = pendiente.get("direccion")
    denom_p = pendiente["denominacion_principal"]
    denom_s = pendiente["denominacion_secundaria"]

    with transaction.atomic():
        user = User(
            username=username_unico,
            email=email,
            password=pendiente["password_hash"],
            first_name=denom_p[:150],
            last_name=denom_s[:150],
        )
        user.save()

        direccion = obtener_o_crear_direccion(dir_data) if dir_data else None
        fecha_nac_str = pendiente.get("fecha_nacimiento")
        if not fecha_nac_str:
            # Recuperación silenciosa desde la captura de cédula verificada durante el registro
            clave_fnac = f"ocr_fnac:{pendiente['numero_doc']}"
            fecha_nac_str = cache.get(clave_fnac)
            if fecha_nac_str:
                cache.delete(clave_fnac)

        sexo_cod = (pendiente.get("sexo") or "").strip().upper()
        if (not fecha_nac_str or not sexo_cod) and tipo_doc.codigo in ("V", "E"):
            # Respaldo silencioso con registro SAIME federado si está disponible
            try:
                from apps.interoperabilidad.services.gov_client import consultar_ente

                saime_resp = consultar_ente("SAIME", documento=f"{tipo_doc.codigo}-{pendiente['numero_doc']}")
                datos_saime = saime_resp.get("datos") if isinstance(saime_resp, dict) else None
                if isinstance(datos_saime, dict):
                    if not fecha_nac_str and datos_saime.get("fecha_nacimiento"):
                        fecha_nac_str = str(datos_saime["fecha_nacimiento"])[:10]
                    if not sexo_cod and datos_saime.get("sexo"):
                        sexo_cod = str(datos_saime["sexo"]).strip().upper()[:1]
            except Exception:
                pass

        try:
            fecha_nac = date.fromisoformat(fecha_nac_str) if fecha_nac_str else None
        except ValueError:
            fecha_nac = None

        sexo_obj = None
        if sexo_cod in ("M", "F"):
            sexo_obj, _ = Sexo.objects.get_or_create(
                codigo=sexo_cod,
                defaults={"nombre": "Masculino" if sexo_cod == "M" else "Femenino"},
            )

        perfil = Perfil.objects.create(
            user=user,
            tipo_documento=tipo_doc,
            numero_documento=pendiente["numero_doc"],
            denominacion_principal=denom_p,
            denominacion_secundaria=denom_s,
            fecha_nacimiento=fecha_nac,
            sexo=sexo_obj,
            identidad_verificada_ocr=bool(pendiente.get("identidad_verificada_ocr", False)),
            telefono=pendiente.get("telefono", ""),
        )
        if pendiente.get("rif"):
            perfil.asignar_rif(pendiente["rif"], es_principal=True)
        if direccion:
            perfil.asignar_direccion(direccion, es_principal=True)

    cache.delete(f"reg_otp:{email}")
    return construir_payload_sesion(user, perfil)
