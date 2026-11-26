from apps.instituciones.models import Institucion, Sede, TipoEntidad
from apps.users.models import Parroquia
from .identidad_seeder import obtener_o_crear_direccion_seed


def seed_instituciones_y_sedes(
    parroquias: dict[str, Parroquia],
) -> tuple[dict[str, Institucion], dict[str, Sede]]:
    tipos_def = [
        ("IDENTIFICACION", "Identificación y Migración", "Emisión de cédulas, pasaportes y registro biométrico."),
        ("TRIBUTARIO", "Administración Tributaria", "Registro fiscal, RIF y solvencias tributarias."),
        ("REGISTRO_NOTARIA", "Registros Públicos y Notarías", "Protocolización de títulos, actas mercantiles y poderes."),
        ("RECTORIA_TECNOLOGICA", "Rectoría Tecnológica", "Coordinación de simplificación administrativa estatal."),
    ]
    tipos_entidad: dict[str, TipoEntidad] = {}
    for codigo, nombre, desc in tipos_def:
        obj, _ = TipoEntidad.objects.update_or_create(
            codigo=codigo,
            defaults={"nombre": nombre, "descripcion": desc},
        )
        tipos_entidad[codigo] = obj

    inst_def = [
        ("SAIME", "Servicio Administrativo de Identificación, Migración y Extranjería", "IDENTIFICACION", True),
        ("SENIAT", "Servicio Nacional Integrado de Administración Aduanera y Tributaria", "TRIBUTARIO", True),
        ("SAREN", "Servicio Autónomo de Registros y Notarías", "REGISTRO_NOTARIA", True),
        ("MINCYT", "Ministerio del Poder Popular para Ciencia y Tecnología", "RECTORIA_TECNOLOGICA", False),
    ]
    instituciones: dict[str, Institucion] = {}
    for siglas, nombre, tipo_cod, interop in inst_def:
        obj, _ = Institucion.objects.update_or_create(
            siglas=siglas,
            defaults={
                "nombre": nombre,
                "tipo_entidad": tipos_entidad[tipo_cod],
                "soporta_interoperabilidad": interop,
            },
        )
        instituciones[siglas] = obj

    parr_ccs = parroquias["Distrito Capital:Libertador:Catedral"]
    parr_recreo = parroquias["Distrito Capital:Libertador:El Recreo"]
    parr_univ = parroquias["Bolívar:Caroní:Universidad"]
    parr_chacao = parroquias["Miranda:Chacao:Chacao"]

    sedes_def = [
        ("SAIME_CCS", "SAIME", "Sede Central Plaza Miranda", parr_ccs, "Av. Baralt, Edif. SAIME", "Frente a Plaza Miranda", 120),
        ("SAIME_CARONI", "SAIME", "Oficina Puerto Ordaz", parr_univ, "Av. Guayana, C.C. Alta Vista", "Nivel Planta Baja", 80),
        ("SENIAT_CCS", "SENIAT", "Gerencia Regional Plaza Venezuela", parr_recreo, "Torre SENIAT, Plaza Venezuela", "Al lado de Torre La Previsora", 100),
        ("SENIAT_CHACAO", "SENIAT", "Sector de Tributos Internos Chacao", parr_chacao, "Av. Francisco de Miranda, Torre Este", "Nivel Mezzanina", 70),
        ("SAREN_CCS", "SAREN", "Registro Principal del Distrito Capital", parr_ccs, "Av. Urdaneta, Esquina Carmelitas", "Frente al BCV", 75),
        ("SAREN_CARONI", "SAREN", "Registro Mercantil Segundo de Bolívar", parr_univ, "Av. Guayana, Torre Empresarial Caroní", "Piso 3", 55),
        ("MINCYT_SEDE", "MINCYT", "Sede Central MINCYT", parr_ccs, "Av. Universidad, Esquina El Chorro", "Torre Ministerial", 30),
    ]
    sedes: dict[str, Sede] = {}
    for clave, inst_siglas, nombre, parr, det, ref, cap in sedes_def:
        direccion = obtener_o_crear_direccion_seed(parr, det, ref)
        sede, _ = Sede.objects.update_or_create(
            institucion=instituciones[inst_siglas],
            nombre=nombre,
            defaults={
                "direccion": direccion,
                "capacidad_diaria_citas": cap,
                "activa": True,
            },
        )
        sedes[clave] = sede

    return instituciones, sedes
