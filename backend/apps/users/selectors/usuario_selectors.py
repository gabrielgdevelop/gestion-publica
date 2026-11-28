from django.contrib.auth.models import User
from django.db.models import QuerySet
from apps.users.models import (
    AsignacionFuncionario,
    Perfil,
    RolFuncionario,
    TipoDocumentoIdentidad,
    normalizar_numero_documento,
)


def listar_tipos_documento_activos(tipo_persona: str | None = None) -> QuerySet[TipoDocumentoIdentidad]:
    qs = TipoDocumentoIdentidad.objects.select_related("tipo_persona").filter(activo=True)
    if tipo_persona in (Perfil.TipoPersona.NATURAL, Perfil.TipoPersona.ORGANIZACION):
        qs = qs.filter(tipo_persona__codigo=tipo_persona)
    return qs


def listar_roles_funcionario() -> QuerySet[RolFuncionario]:
    return RolFuncionario.objects.prefetch_related("permisos").all()


def listar_asignaciones_activas_perfil(perfil: Perfil) -> QuerySet[AsignacionFuncionario]:
    return (
        AsignacionFuncionario.objects.filter(perfil=perfil, activo=True)
        .select_related(
            "institucion__tipo_entidad",
            "sede__direccion__parroquia__municipio__estado",
            "rol",
        )
        .prefetch_related("rol__permisos")
    )


def existe_correo(email: str) -> bool:
    return User.objects.filter(email__iexact=email).exists()


def existe_documento(tipo_doc: TipoDocumentoIdentidad, numero_doc: str) -> bool:
    numero_limpio = normalizar_numero_documento(numero_doc, tipo_doc.codigo)
    return Perfil.objects.filter(
        tipo_documento=tipo_doc,
        numero_documento=numero_limpio,
    ).exists()


def obtener_usuario_por_correo(email: str) -> User | None:
    return (
        User.objects.filter(email__iexact=email)
        .select_related(
            "perfil__tipo_documento__tipo_persona",
            "perfil__sexo",
        )
        .prefetch_related(
            "perfil__perfiles_direcciones__direccion__parroquia__municipio__estado",
            "perfil__perfiles_registros_fiscales__registro_fiscal__tipo_documento",
        )
        .first()
    )


def obtener_perfil_por_user(user: User) -> Perfil | None:
    return (
        Perfil.objects.filter(user=user)
        .select_related(
            "tipo_documento__tipo_persona",
            "sexo",
        )
        .prefetch_related(
            "perfiles_direcciones__direccion__parroquia__municipio__estado",
            "perfiles_registros_fiscales__registro_fiscal__tipo_documento",
        )
        .first()
    )
