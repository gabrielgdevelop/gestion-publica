from typing import Any
from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.tramites.models import Inmueble
from apps.users.models import Direccion, Parroquia, Perfil


@transaction.atomic
def registrar_inmueble(perfil: Perfil, datos: dict[str, Any]) -> Inmueble:
    try:
        parroquia = Parroquia.objects.select_related("municipio__estado").get(
            id=datos["parroquia_id"]
        )
    except Parroquia.DoesNotExist:
        raise ValidationError({"detail": "La parroquia indicada para el inmueble no es válida."})

    ficha = (datos.get("ficha_catastral") or "").strip() or None
    if ficha and Inmueble.objects.filter(ficha_catastral__iexact=ficha).exists():
        raise ValidationError({"detail": "Ya existe un inmueble registrado con esa ficha catastral."})

    detalle_limpio = " ".join(datos["detalle_direccion"].split())
    referencia_limpia = " ".join(datos.get("punto_referencia", "").split())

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

    return Inmueble.objects.create(
        direccion=direccion,
        propietario_perfil=perfil,
        tipo_inmueble=datos["tipo_inmueble"],
        ficha_catastral=ficha,
        matricula_registral=(datos.get("matricula_registral") or "").strip(),
        area_terreno_m2=datos.get("area_terreno_m2"),
        area_construccion_m2=datos.get("area_construccion_m2"),
    )
