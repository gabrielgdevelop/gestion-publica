from django.contrib.auth.models import User
from django.db.models import Q, QuerySet
from apps.users.models import AsignacionFuncionario, Perfil, RolFuncionario, TipoDocumentoIdentidad


def listar_tipos_documento_activos(tipo_persona: str | None = None) -> QuerySet[TipoDocumentoIdentidad]:
    qs = TipoDocumentoIdentidad.objects.filter(activo=True)
    if tipo_persona in (Perfil.TipoPersona.NATURAL, Perfil.TipoPersona.ORGANIZACION):
        qs = qs.filter(
            Q(aplica_a=TipoDocumentoIdentidad.AplicaA.AMBOS) | Q(aplica_a=tipo_persona)
        )
    return qs


def listar_roles_funcionario() -> QuerySet[RolFuncionario]:
    return RolFuncionario.objects.all()


def listar_asignaciones_activas_perfil(perfil: Perfil) -> QuerySet[AsignacionFuncionario]:
    return (
        AsignacionFuncionario.objects.filter(perfil=perfil, activo=True)
        .select_related(
            "institucion__tipo_entidad",
            "sede__direccion__parroquia__municipio__estado",
            "rol",
        )
    )


def existe_correo(email: str) -> bool:
    return User.objects.filter(email__iexact=email).exists()


def existe_documento(tipo_doc: TipoDocumentoIdentidad, numero_doc: str) -> bool:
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


def obtener_perfil_por_user(user: User) -> Perfil | None:
    return (
        Perfil.objects.filter(user=user)
        .select_related(
            "tipo_documento",
            "direccion__parroquia__municipio__estado",
        )
        .first()
    )
