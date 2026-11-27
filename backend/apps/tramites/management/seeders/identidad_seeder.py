from decimal import Decimal
from apps.core.models import ConfiguracionTasaBCV
from apps.pagos.models import BancoSudeban
from apps.users.models import Estado, Municipio, Parroquia, RolFuncionario, TipoDocumentoIdentidad

BANCOS_SUDEBAN = [
    ("0102", "Banco de Venezuela, S.A. Banco Universal"),
    ("0104", "Banco Venezolano de Crédito, S.A."),
    ("0105", "Banco Mercantil, C.A. Banco Universal"),
    ("0108", "Banco Provincial, S.A. Banco Universal"),
    ("0114", "Bancaribe, C.A. Banco Universal"),
    ("0115", "Banco Exterior, C.A. Banco Universal"),
    ("0128", "Banco Caroní, C.A. Banco Universal"),
    ("0134", "Banesco Banco Universal, C.A."),
    ("0137", "Banco Sofitasa, Banco Universal"),
    ("0138", "Banco Plaza, Banco Universal"),
    ("0146", "Bangente, C.A."),
    ("0151", "BFC Banco Fondo Común, C.A."),
    ("0156", "100% Banco, Banco Universal"),
    ("0157", "DelSur Banco Universal, C.A."),
    ("0163", "Banco del Tesoro, C.A. Banco Universal"),
    ("0166", "Banco Agrícola de Venezuela, C.A."),
    ("0168", "Bancrecer, S.A. Banco Microfinanciero"),
    ("0169", "R4 Banco Microfinanciero, C.A."),
    ("0171", "Banco Activo, C.A. Banco Universal"),
    ("0172", "Bancamiga Banco Universal, C.A."),
    ("0173", "Banco Internacional de Desarrollo, C.A."),
    ("0174", "Banplus Banco Universal, C.A."),
    ("0175", "Banco Digital de los Trabajadores (BDT)"),
    ("0177", "Banco de la Fuerza Armada Nacional Bolivariana (BANFANB)"),
    ("0178", "N58 Banco Digital, Banco Microfinanciero"),
    ("0191", "Banco Nacional de Crédito (BNC)"),
    ("0601", "Instituto Municipal de Crédito Popular"),
]


def seed_identidad_y_finanzas() -> dict:
    # 1. Tasa oficial BCV (referencia 2026)
    if not ConfiguracionTasaBCV.objects.filter(activa=True).exists():
        ConfiguracionTasaBCV.objects.create(
            moneda_base="USD",
            tasa_bs=Decimal("924.3500"),
            activa=True,
            fuente="Banco Central de Venezuela (BCV)",
        )

    # 2. 27 Bancos SUDEBAN
    for codigo, nombre in BANCOS_SUDEBAN:
        BancoSudeban.objects.update_or_create(
            codigo=codigo,
            defaults={"nombre": nombre, "activo": True},
        )

    # 3. Tipos de documento de identidad
    tipos_doc = {}
    for codigo, nombre, regex, aplica_a in [
        ("V", "Venezolano", r"^\d{6,9}$", "NATURAL"),
        ("E", "Extranjero", r"^\d{6,10}$", "NATURAL"),
        ("P", "Pasaporte", r"^[A-Z0-9]{6,15}$", "NATURAL"),
        ("J", "Persona Jurídica (RIF)", r"^\d{8,10}$", "ORGANIZACION"),
        ("G", "Ente Gubernamental (RIF)", r"^\d{8,10}$", "ORGANIZACION"),
    ]:
        obj, _ = TipoDocumentoIdentidad.objects.update_or_create(
            codigo=codigo,
            defaults={"nombre": nombre, "regex_validacion": regex, "aplica_a": aplica_a, "activo": True},
        )
        tipos_doc[codigo] = obj

    # 4. Geografía de Venezuela
    geografia = [
        ("DC", "Distrito Capital", [("Libertador", ["La Candelaria", "Altagracia", "El Recreo", "Catedral"])]),
        ("MIR", "Miranda", [("Baruta", ["Las Minas", "El Cafetal"]), ("Chacao", ["Chacao"]), ("Sucre", ["Petare"])]),
        ("CAR", "Carabobo", [("Valencia", ["San José", "Candelaria"])]),
        ("ZUL", "Zulia", [("Maracaibo", ["Chiquinquirá", "Olegario Villalobos"])]),
        ("BOL", "Bolívar", [("Caroní", ["Cachamay", "Universidad"])]),
        ("LAR", "Lara", [("Iribarren", ["Catedral", "Concepción"])]),
        ("ARA", "Aragua", [("Girardot", ["Madre María de San José", "Las Delicias"])]),
    ]
    parroquias = {}
    for cod_est, nom_est, municipios in geografia:
        est, _ = Estado.objects.update_or_create(nombre=nom_est, defaults={"codigo_estado": cod_est})
        for nom_mun, parrs in municipios:
            mun, _ = Municipio.objects.get_or_create(estado=est, nombre=nom_mun)
            for nom_parr in parrs:
                parr, _ = Parroquia.objects.get_or_create(municipio=mun, nombre=nom_parr)
                parroquias[f"{cod_est}:{nom_parr}"] = parr

    # 5. Matriz RBAC de 8 roles
    roles_cfg = [
        ("CIUDADANO", "Ciudadano", False, False, False, False, False, False, False),
        ("REPRESENTANTE_ORG", "Representante Legal de Organización", False, False, False, False, False, False, False),
        ("FUNCIONARIO_N1", "Funcionario Analista Nivel 1", True, False, False, False, False, False, False),
        ("FUNCIONARIO_N2", "Funcionario Revisor Nivel 2", True, True, False, False, False, False, False),
        ("JEFE_SEDE_DIRECTOR", "Jefe de Sede / Director", True, True, True, False, False, False, True),
        ("PRESIDENTE_INSTITUCION", "Presidente de Institución", True, True, True, True, False, False, True),
        ("INSPECTOR_INVESTIGACIONES", "Inspector de Investigaciones (Solo Lectura)", False, False, False, False, True, False, False),
        ("MINISTRO_MASTER", "Ministro Master (Gobernanza Catálogo y DAG)", False, False, True, False, False, True, True),
    ]
    roles = {}
    for cod, nom, apr, res, ver, auto, insp, master, sedes in roles_cfg:
        rol, _ = RolFuncionario.objects.update_or_create(
            codigo=cod,
            defaults={
                "nombre": nom,
                "puede_aprobar_docs": apr,
                "puede_emitir_resolucion": res,
                "puede_versionar_tramites": ver,
                "puede_autogestion_ejecutiva": auto,
                "solo_lectura_auditoria": insp,
                "es_ministro_master": master,
                "puede_gestionar_sedes": sedes,
            },
        )
        roles[cod] = rol

    return {"tipos_doc": tipos_doc, "parroquias": parroquias, "roles": roles}
