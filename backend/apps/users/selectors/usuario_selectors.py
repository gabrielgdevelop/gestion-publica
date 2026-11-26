from django.contrib.auth.models import User
from django.db.models import QuerySet
from apps.users.models import Perfil, TipoDocumento


def listar_tipos_documento_activos() -> QuerySet[TipoDocumento]:
    return TipoDocumento.objects.filter(activo=True)


def existe_correo(email: str) -> bool:
    return User.objects.filter(email__iexact=email).exists()


def existe_documento(tipo_doc: TipoDocumento, numero_doc: str) -> bool:
    return Perfil.objects.filter(
        tipo_documento=tipo_doc,
        numero_documento=numero_doc,
    ).exists()


def obtener_usuario_por_correo(email: str) -> User | None:
    return (
        User.objects.filter(email__iexact=email)
        .select_related(
            "perfil__tipo_documento",
            "perfil__direccion__parroquia__municipio__estado",
        )
        .first()
    )