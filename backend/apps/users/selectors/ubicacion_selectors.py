from django.db.models import QuerySet
from apps.users.models import Estado, Municipio, Parroquia


def listar_estados() -> QuerySet[Estado]:
    return Estado.objects.all()


def listar_municipios_por_estado(estado_id: str) -> QuerySet[Municipio]:
    return Municipio.objects.filter(estado_id=estado_id)


def listar_parroquias_por_municipio(municipio_id: str) -> QuerySet[Parroquia]:
    return Parroquia.objects.filter(municipio_id=municipio_id)