from django.db.models import QuerySet
from django.shortcuts import get_object_or_404
from apps.tramites.models import Inmueble
from apps.users.models import Perfil


def listar_inmuebles_perfil(perfil: Perfil) -> QuerySet[Inmueble]:
    return (
        Inmueble.objects.filter(propietario_perfil=perfil)
        .select_related("direccion__parroquia__municipio__estado", "propietario_perfil__tipo_documento")
    )


def obtener_inmueble_de_perfil(inmueble_id: str, perfil: Perfil) -> Inmueble:
    return get_object_or_404(
        Inmueble.objects.select_related("direccion__parroquia__municipio__estado"),
        id=inmueble_id,
        propietario_perfil=perfil,
    )
