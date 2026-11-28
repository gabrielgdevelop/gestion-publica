from decimal import Decimal
from apps.core.models import ConfiguracionTasaBCV, EstadoCorreo, EstadoOutbox, Moneda
from apps.pagos.models import BancoSudeban, EstadoOrdenPago
from apps.users.models import (
    Estado,
    Municipio,
    Parroquia,
    Permiso,
    RolFuncionario,
    RolPermiso,
    Sexo,
    TipoDocumentoIdentidad,
    TipoPersona,
)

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

PERMISOS_SISTEMA = [
    ("APROBAR_DOCS", "Revisar y aprobar recaudos documentales"),
    ("EMITIR_RESOLUCION", "Emitir resolución final de expedientes"),
    ("VERSIONAR_TRAMITES", "Versionar y actualizar trámites del catálogo"),
    ("AUTOGESTION_EJECUTIVA", "Ejecutar autogestión presidencial auditada con OTP"),
    ("SOLO_LECTURA_AUDITORIA", "Consultar alertas anticorrupción y bitácora en solo lectura"),
    ("MINISTRO_MASTER", "Gobernanza nacional de instituciones, catálogo y prerrequisitos"),
    ("GESTIONAR_SEDES", "Administrar sedes y taquillas de atención"),
]


def seed_identidad_y_finanzas() -> dict:
    # 0. Catálogos fijos de Core y Pagos
    monedas = {}
    for cod, nom, simb in [
        ("USD", "Dólar Estadounidense", "$"),
        ("EUR", "Euro", "€"),
        ("VES", "Bolívar Digital", "Bs."),
    ]:
        obj, _ = Moneda.objects.update_or_create(codigo=cod, defaults={"nombre": nom, "simbolo": simb})
        monedas[cod] = obj

    for cod, nom in [
        ("PENDIENTE", "Pendiente de despacho"),
        ("EN_PROCESO", "En proceso"),
        ("ENVIADO", "Enviado y confirmado"),
        ("FALLIDO", "Fallido (requiere reintento)"),
    ]:
        EstadoOutbox.objects.update_or_create(codigo=cod, defaults={"nombre": nom})

    for cod, nom in [
        ("ENVIADO", "Enviado correctamente"),
        ("ERROR", "Error de envío SMTP"),
    ]:
        EstadoCorreo.objects.update_or_create(codigo=cod, defaults={"nombre": nom})

    for cod, nom in [
        ("PENDIENTE", "Pendiente de pago"),
        ("REPORTADA", "Pago reportado"),
        ("CONCILIADA", "Conciliada y aprobada"),
        ("EXPIRADA", "Expirada (>24h)"),
        ("BLOQUEADA_INTENTOS", "Bloqueada por exceso de intentos"),
    ]:
        EstadoOrdenPago.objects.update_or_create(codigo=cod, defaults={"nombre": nom})

    # 1. Tasa oficial BCV (referencia 2026)
    if not ConfiguracionTasaBCV.objects.filter(activa=True).exists():
        ConfiguracionTasaBCV.objects.create(
            moneda_base=monedas["USD"],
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

    # 3. Catálogos fijos de Identidad: Tipos de Persona y Sexos
    tipos_persona = {}
    for cod, nom in [
        ("NATURAL", "Persona Natural"),
        ("ORGANIZACION", "Organización"),
    ]:
        obj, _ = TipoPersona.objects.update_or_create(codigo=cod, defaults={"nombre": nom})
        tipos_persona[cod] = obj

    sexos = {}
    for cod, nom in [("M", "Masculino"), ("F", "Femenino")]:
        obj, _ = Sexo.objects.update_or_create(codigo=cod, defaults={"nombre": nom})
        sexos[cod] = obj

    # 4. Tipos de documento de identidad (FK a TipoPersona)
    tipos_doc = {}
    for codigo, nombre, regex, tp_cod in [
        ("V", "Venezolano", r"^\d{6,9}$", "NATURAL"),
        ("E", "Extranjero", r"^\d{6,10}$", "NATURAL"),
        ("P", "Pasaporte", r"^[A-Z0-9]{6,15}$", "NATURAL"),
        ("J", "Persona Jurídica (RIF)", r"^\d{8,10}$", "ORGANIZACION"),
        ("G", "Ente Gubernamental (RIF)", r"^\d{8,10}$", "ORGANIZACION"),
    ]:
        obj, _ = TipoDocumentoIdentidad.objects.update_or_create(
            codigo=codigo,
            defaults={
                "nombre": nombre,
                "regex_validacion": regex,
                "tipo_persona": tipos_persona[tp_cod],
                "activo": True,
            },
        )
        tipos_doc[codigo] = obj

    # 5. Geografía de Venezuela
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

    # 6. Catálogo de Permisos Atómicos + Matriz RBAC N:M (roles_funcionario <-> roles_permisos <-> permisos)
    permisos = {}
    for cod, nom in PERMISOS_SISTEMA:
        p, _ = Permiso.objects.update_or_create(codigo=cod, defaults={"nombre": nom})
        permisos[cod] = p

    roles_cfg = [
        ("CIUDADANO", "Ciudadano", []),
        ("REPRESENTANTE_ORG", "Representante Legal de Organización", []),
        ("FUNCIONARIO_N1", "Funcionario Analista Nivel 1", ["APROBAR_DOCS"]),
        ("FUNCIONARIO_N2", "Funcionario Revisor Nivel 2", ["APROBAR_DOCS", "EMITIR_RESOLUCION"]),
        (
            "JEFE_SEDE_DIRECTOR",
            "Jefe de Sede / Director",
            ["APROBAR_DOCS", "EMITIR_RESOLUCION", "VERSIONAR_TRAMITES", "GESTIONAR_SEDES"],
        ),
        (
            "PRESIDENTE_INSTITUCION",
            "Presidente de Institución",
            ["APROBAR_DOCS", "EMITIR_RESOLUCION", "VERSIONAR_TRAMITES", "AUTOGESTION_EJECUTIVA", "GESTIONAR_SEDES"],
        ),
        ("INSPECTOR_INVESTIGACIONES", "Inspector de Investigaciones (Solo Lectura)", ["SOLO_LECTURA_AUDITORIA"]),
        (
            "MINISTRO_MASTER",
            "Ministro Master (Gobernanza Catálogo y Prerrequisitos)",
            ["VERSIONAR_TRAMITES", "MINISTRO_MASTER", "GESTIONAR_SEDES"],
        ),
    ]
    roles = {}
    for cod, nom, perms_cods in roles_cfg:
        rol, _ = RolFuncionario.objects.update_or_create(
            codigo=cod,
            defaults={"nombre": nom},
        )
        for p_cod in perms_cods:
            RolPermiso.objects.get_or_create(rol=rol, permiso=permisos[p_cod])
        roles[cod] = rol

    return {
        "monedas": monedas,
        "tipos_persona": tipos_persona,
        "sexos": sexos,
        "tipos_doc": tipos_doc,
        "parroquias": parroquias,
        "roles": roles,
        "permisos": permisos,
    }
