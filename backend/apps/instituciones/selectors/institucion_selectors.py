from django.db.models import QuerySet
from apps.instituciones.models import Institucion, Sede, TipoEntidad


def listar_tipos_entidad() -> QuerySet[TipoEntidad]:
    return TipoEntidad.objects.all()


def listar_instituciones(
    tipo_entidad_codigo: str | None = None,
    solo_interoperables: bool = False,
) -> QuerySet[Institucion]:
    qs = Institucion.objects.select_related("tipo_entidad").all()
    if tipo_entidad_codigo:
        qs = qs.filter(tipo_entidad__codigo__iexact=tipo_entidad_codigo.strip())
    if solo_interoperables:
        qs = qs.filter(soporta_interoperabilidad=True)
    return qs


def obtener_institucion_por_siglas(siglas: str) -> Institucion | None:
    return (
        Institucion.objects.select_related("tipo_entidad")
        .filter(siglas__iexact=siglas.strip())
        .first()
    )


def listar_sedes_por_institucion(
    institucion_id: str,
    estado_id: str | None = None,
    municipio_id: str | None = None,
) -> QuerySet[Sede]:
    qs = Sede.objects.select_related(
        "institucion__tipo_entidad",
        "direccion__parroquia__municipio__estado",
    ).filter(institucion_id=institucion_id, activa=True)

    if estado_id:
        qs = qs.filter(direccion__parroquia__municipio__estado_id=estado_id)
    if municipio_id:
        qs = qs.filter(direccion__parroquia__municipio_id=municipio_id)
    return qs
