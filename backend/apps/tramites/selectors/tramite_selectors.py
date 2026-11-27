from django.db.models import Q, QuerySet
from django.shortcuts import get_object_or_404
from apps.tramites.models import CategoriaTramite, EstadoDocumento, EstadoSolicitud, TipoTramite


def listar_categorias_tramite() -> QuerySet[CategoriaTramite]:
    return CategoriaTramite.objects.all()


def listar_estados_solicitud() -> QuerySet[EstadoSolicitud]:
    return EstadoSolicitud.objects.all()


def listar_estados_documento() -> QuerySet[EstadoDocumento]:
    return EstadoDocumento.objects.all()


def listar_tramites_catalogo(
    categoria: str = "",
    busqueda: str = "",
    tipo_entidad: str = "",
    institucion_siglas: str = "",
) -> QuerySet[TipoTramite]:
    qs = TipoTramite.objects.filter(activo=True).select_related(
        "institucion__tipo_entidad",
        "categoria",
        "tipo_cobro",
        "moneda_base",
        "canal",
        "vigencia",
        "tiempo_estimado",
        "politica_edad",
        "clasificacion",
    )
    if categoria and categoria.lower() != "todas":
        qs = qs.filter(
            Q(categoria__nombre__iexact=categoria) | Q(categoria__slug__iexact=categoria)
        )
    if tipo_entidad:
        qs = qs.filter(institucion__tipo_entidad__codigo__iexact=tipo_entidad.strip())
    if institucion_siglas:
        qs = qs.filter(institucion__siglas__iexact=institucion_siglas.strip())
    if busqueda:
        qs = qs.filter(
            Q(titulo__icontains=busqueda)
            | Q(descripcion_corta__icontains=busqueda)
            | Q(institucion__siglas__icontains=busqueda)
            | Q(institucion__nombre__icontains=busqueda)
            | Q(categoria__nombre__icontains=busqueda)
        )
    return qs


def obtener_tramite_por_slug(slug: str) -> TipoTramite:
    return get_object_or_404(
        TipoTramite.objects.select_related(
            "institucion__tipo_entidad",
            "categoria",
            "tipo_cobro",
            "moneda_base",
            "canal",
            "vigencia",
            "tiempo_estimado",
            "politica_edad",
            "clasificacion",
        ).prefetch_related(
            "reglas__opciones",
            "tramite_requisitos__requisito__tipo_recaudo",
            "tramite_requisitos__requisito__institucion_emisora__tipo_entidad",
            "tramite_requisitos__opcion_activadora__regla",
            "conceptos_pago__opcion_activadora__regla",
            "conceptos_pago__moneda",
        ),
        slug=slug,
        activo=True,
    )
