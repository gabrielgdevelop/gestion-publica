from django.db.models import Q, QuerySet
from django.shortcuts import get_object_or_404
from apps.tramites.models import TipoTramite


def listar_tramites_catalogo(categoria: str = "", busqueda: str = "") -> QuerySet[TipoTramite]:
    qs = TipoTramite.objects.filter(activo=True).select_related("institucion", "categoria")
    if categoria and categoria.lower() != "todas":
        qs = qs.filter(categoria__nombre__iexact=categoria)
    if busqueda:
        qs = qs.filter(
            Q(titulo__icontains=busqueda)
            | Q(descripcion_corta__icontains=busqueda)
            | Q(institucion__siglas__icontains=busqueda)
            | Q(institucion__nombre__icontains=busqueda)
        )
    return qs


def obtener_tramite_por_slug(slug: str) -> TipoTramite:
    return get_object_or_404(
        TipoTramite.objects.select_related("institucion", "categoria").prefetch_related(
            "reglas__opciones",
            "tramite_requisitos__requisito__institucion_emisora",
            "tramite_requisitos__opcion_activadora__regla",
        ),
        slug=slug,
        activo=True,
    )