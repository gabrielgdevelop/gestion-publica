from django.contrib.auth.models import User
from apps.instituciones.models import Institucion, Sede
from apps.users.models import (
    AsignacionFuncionario,
    Direccion,
    Parroquia,
    Perfil,
    RolFuncionario,
    TipoDocumentoIdentidad,
)
from .identidad_seeder import obtener_o_crear_direccion_seed


def _crear_perfil_usuario(
    *,
    email: str,
    password: str,
    tipo_persona: str,
    tipo_doc: TipoDocumentoIdentidad,
    numero_doc: str,
    direccion: Direccion,
    telefono: str = "",
    nombres: str = "",
    apellidos: str = "",
    nombre_organizacion: str = "",
    firma_personal: str = "",
    is_staff: bool = False,
    is_superuser: bool = False,
) -> Perfil:
    username = f"{tipo_doc.codigo}-{numero_doc}"
    user, created = User.objects.get_or_create(
        username=username,
        defaults={
            "email": email,
            "first_name": nombres[:150],
            "last_name": apellidos[:150],
            "is_staff": is_staff,
            "is_superuser": is_superuser,
        },
    )
    if created:
        user.set_password(password)
        user.save()
    else:
        user.email = email
        user.is_staff = is_staff
        user.is_superuser = is_superuser
        user.save(update_fields=["email", "is_staff", "is_superuser"])

    perfil, _ = Perfil.objects.update_or_create(
        user=user,
        defaults={
            "tipo_persona": tipo_persona,
            "tipo_documento": tipo_doc,
            "numero_documento": numero_doc,
            "direccion": direccion,
            "telefono": telefono,
            "nombres": nombres,
            "apellidos": apellidos,
            "nombre_organizacion": nombre_organizacion,
            "firma_personal": firma_personal,
        },
    )
    return perfil


def seed_cuentas_prueba(
    tipos_doc: dict[str, TipoDocumentoIdentidad],
    parroquias: dict[str, Parroquia],
    roles: dict[str, RolFuncionario],
    instituciones: dict[str, Institucion],
    sedes: dict[str, Sede],
) -> None:
    clave_demo = "TramitesVE2026*"
    parr_ccs = parroquias["Distrito Capital:Libertador:El Recreo"]
    parr_univ = parroquias["Bolívar:Caroní:Universidad"]

    dir_ccs = obtener_o_crear_direccion_seed(parr_ccs, "Av. Solano López, Res. El Recreo, Piso 4, Apto 4B", "Cerca de Metro Sabana Grande")
    dir_org = obtener_o_crear_direccion_seed(parr_univ, "Av. Guayana, Torre Empresarial Orinoco, Piso 6", "Alta Vista")

    _crear_perfil_usuario(
        email="ciudadano@tramites.ve", password=clave_demo,
        tipo_persona=Perfil.TipoPersona.NATURAL, tipo_doc=tipos_doc["V"], numero_doc="25481920",
        direccion=dir_ccs, telefono="+58 412-5550101", nombres="Carlos Eduardo", apellidos="Mendoza Rivas",
    )

    _crear_perfil_usuario(
        email="empresa@organizacion.ve", password=clave_demo,
        tipo_persona=Perfil.TipoPersona.ORGANIZACION, tipo_doc=tipos_doc["J"], numero_doc="401234567",
        direccion=dir_org, telefono="+58 286-9614420",
        nombre_organizacion="Soluciones Tecnológicas Orinoco C.A.", firma_personal="Soluciones Orinoco",
    )

    funcionarios = [
        ("funcionario.saime@saime.gob.ve", "18234567", "María Alejandra", "Pérez Delgado", "SAIME", "SAIME_CCS", "SUPERVISOR_ENTE", "SAIME-0412", False),
        ("funcionario.saren@saren.gob.ve", "16987432", "José Gregorio", "Salazar Rojas", "SAREN", "SAREN_CCS", "SUPERVISOR_ENTE", "SAREN-0089", False),
        ("funcionario.seniat@seniat.gob.ve", "19543210", "Luisa Fernanda", "Gómez Briceño", "SENIAT", "SENIAT_CCS", "REVISOR_TECNICO", "SENIAT-0118", False),
        ("admin@mincyt.gob.ve", "14111222", "Andrés Felipe", "Vásquez Torres", "MINCYT", "MINCYT_SEDE", "ADMIN_GLOBAL", "MINCYT-0001", True),
    ]
    for email, doc, nom, ape, ente, sede_key, rol_cod, cod_emp, is_super in funcionarios:
        perfil = _crear_perfil_usuario(
            email=email, password=clave_demo,
            tipo_persona=Perfil.TipoPersona.NATURAL, tipo_doc=tipos_doc["V"], numero_doc=doc,
            direccion=dir_ccs, nombres=nom, apellidos=ape, is_staff=True, is_superuser=is_super,
        )
        AsignacionFuncionario.objects.update_or_create(
            perfil=perfil, institucion=instituciones[ente], activo=True,
            defaults={"sede": sedes[sede_key], "rol": roles[rol_cod], "codigo_empleado": cod_emp},
        )
