from django.contrib.auth.models import User
from django.db.models import QuerySet
from django.shortcuts import get_object_or_404
from apps.tramites.models import ComprobantePrevalidacion


def listar_comprobantes_usuario(user: User) -> QuerySet[ComprobantePrevalidacion]:
    return (
        ComprobantePrevalidacion.objects.filter(usuario=user)
        .select_related("tipo_tramite__institucion")
        .prefetch_related("documentos")
    )


def obtener_comprobante_publico(uuid_comprobante: str) -> ComprobantePrevalidacion:
    return get_object_or_404(
        ComprobantePrevalidacion.objects.select_related(
            "tipo_tramite__institucion",
            "usuario__perfil__tipo_documento",
        ).prefetch_related("documentos"),
        id=uuid_comprobante,
    )