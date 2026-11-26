from apps.users.models import (
    Direccion,
    Estado,
    Municipio,
    Parroquia,
    RolFuncionario,
    TipoDocumentoIdentidad,
)


def seed_tipos_documento() -> dict[str, TipoDocumentoIdentidad]:
    definiciones = [
        ("V", "Venezolano (Cédula / RIF)", r"^\d{6,10}$", TipoDocumentoIdentidad.AplicaA.AMBOS),
        ("E", "Extranjero (Cédula / RIF)", r"^\d{6,10}$", TipoDocumentoIdentidad.AplicaA.NATURAL),
        ("P", "Pasaporte", r"^[A-Z0-9]{6,12}$", TipoDocumentoIdentidad.AplicaA.NATURAL),
        ("J", "Jurídico (RIF Empresa)", r"^\d{8,10}$", TipoDocumentoIdentidad.AplicaA.ORGANIZACION),
        ("G", "Gubernamental (RIF Ente)", r"^\d{8,10}$", TipoDocumentoIdentidad.AplicaA.ORGANIZACION),
        ("C", "Comuna / Consejo Comunal", r"^\d{7,10}$", TipoDocumentoIdentidad.AplicaA.ORGANIZACION),
    ]
    resultado: dict[str, TipoDocumentoIdentidad] = {}
    for codigo, nombre, regex, aplica_a in definiciones:
        obj, _ = TipoDocumentoIdentidad.objects.update_or_create(
            codigo=codigo,
            defaults={
                "nombre": nombre,
                "regex_validacion": regex,
                "aplica_a": aplica_a,
                "activo": True,
            },
        )
        resultado[codigo] = obj
    return resultado


def seed_geografia() -> dict[str, Parroquia]:
    mapa_geo = {
        "Distrito Capital": {
            "Libertador": ["Catedral", "El Recreo", "Altagracia", "San Bernardino"],
        },
        "Bolívar": {
            "Caroní": ["Cachamay", "Universidad", "Unare", "Simón Bolívar"],
            "Angostura del Orinoco": ["Catedral", "Vista Hermosa"],
        },
        "Miranda": {
            "Chacao": ["Chacao"],
            "Baruta": ["Nuestra Señora del Rosario de Baruta", "Las Minas"],
        },
        "Carabobo": {"Valencia": ["San José", "Catedral"]},
        "Zulia": {"Maracaibo": ["Chiquinquirá", "Olegario Villalobos"]},
        "Lara": {"Iribarren": ["Catedral", "Concepción"]},
    }
    parroquias: dict[str, Parroquia] = {}
    for nombre_estado, municipios in mapa_geo.items():
        estado, _ = Estado.objects.get_or_create(nombre=nombre_estado)
        for nombre_mun, lista_parroquias in municipios.items():
            municipio, _ = Municipio.objects.get_or_create(estado=estado, nombre=nombre_mun)
            for nombre_parr in lista_parroquias:
                parr, _ = Parroquia.objects.get_or_create(municipio=municipio, nombre=nombre_parr)
                parroquias[f"{nombre_estado}:{nombre_mun}:{nombre_parr}"] = parr
    return parroquias


def seed_roles_funcionario() -> dict[str, RolFuncionario]:
    roles_def = [
        ("TAQUILLA", "Operador de Taquilla", "Escanea QR y atiende citas presenciales en sede.", False, False, False),
        ("REVISOR_TECNICO", "Revisor Documental", "Audita recaudos digitales y observa expedientes.", True, False, False),
        ("SUPERVISOR_ENTE", "Supervisor de Ente", "Aprueba recaudos, emite resoluciones y versiona trámites.", True, True, True),
        ("ADMIN_GLOBAL", "Administrador Nacional MINCYT", "Supervisión transversal de todos los entes y catálogos.", True, True, True),
    ]
    resultado: dict[str, RolFuncionario] = {}
    for codigo, nombre, desc, aprueba, resuelve, versiona in roles_def:
        obj, _ = RolFuncionario.objects.update_or_create(
            codigo=codigo,
            defaults={
                "nombre": nombre,
                "descripcion": desc,
                "puede_aprobar_docs": aprueba,
                "puede_emitir_resolucion": resuelve,
                "puede_versionar_tramites": versiona,
            },
        )
        resultado[codigo] = obj
    return resultado


def obtener_o_crear_direccion_seed(parroquia: Parroquia, detalle: str, ref: str = "") -> Direccion:
    direccion, _ = Direccion.objects.get_or_create(
        parroquia=parroquia,
        detalle=detalle,
        defaults={"punto_referencia": ref},
    )
    return direccion
