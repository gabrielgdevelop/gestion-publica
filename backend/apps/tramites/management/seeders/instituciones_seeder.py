from apps.instituciones.models import Institucion, Sede, TipoEntidad
from apps.users.models import Direccion


def seed_instituciones(parroquias: dict) -> dict:
    tipos = {}
    for cod, nom in [
        ("SERVICIO_AUTONOMO", "Servicio Autónomo Nacional"),
        ("MINISTERIO", "Ministerio del Poder Popular"),
        ("ENTE_REGISTRAL", "Ente Registral y Notarial"),
        ("ENTE_TRIBUTARIO", "Administración Tributaria y Contratación"),
    ]:
        obj, _ = TipoEntidad.objects.update_or_create(codigo=cod, defaults={"nombre": nom})
        tipos[cod] = obj

    entes_cfg = [
        ("SAIME", "Servicio Administrativo de Identificación, Migración y Extranjería", "SERVICIO_AUTONOMO", "id-card", True, "DC:La Candelaria", "Sede Central SAIME Caracas"),
        ("SENIAT", "Servicio Nacional Integrado de Administración Aduanera y Tributaria", "ENTE_TRIBUTARIO", "receipt-text", True, "MIR:Chacao", "Sede Tributaria SENIAT Plaza Venezuela"),
        ("SAREN", "Servicio Autónomo de Registros y Notarías", "ENTE_REGISTRAL", "file-check-2", True, "DC:El Recreo", "Registro Principal SAREN Caracas"),
        ("INTT", "Instituto Nacional de Transporte Terrestre", "SERVICIO_AUTONOMO", "car", True, "MIR:Las Minas", "Sede Regional INTT La California"),
        ("SUNAVI_CAT", "SUNAVI y Catastro Municipal", "ENTE_REGISTRAL", "home", True, "MIR:El Cafetal", "Oficina de Catastro Baruta"),
        ("SAPI", "Servicio Autónomo de la Propiedad Intelectual", "SERVICIO_AUTONOMO", "shield-check", True, "DC:Catedral", "Sede Central SAPI Centro Simón Bolívar"),
        ("RNC_MUN", "Registro Nacional de Contratistas y Alcaldías", "ENTE_TRIBUTARIO", "briefcase", True, "DC:El Recreo", "Taquilla Única RNC Caracas"),
        ("MPPE_CDCE", "Ministerio de Educación · Zonas Educativas (CDCE)", "MINISTERIO", "graduation-cap", True, "DC:Altagracia", "CDCE Distrito Capital - Zona Educativa"),
    ]

    instituciones = {}
    sedes = {}
    for siglas, nombre, tipo_cod, icono, interop, parr_key, sede_nom in entes_cfg:
        inst, _ = Institucion.objects.update_or_create(
            siglas=siglas,
            defaults={
                "tipo_entidad": tipos[tipo_cod],
                "nombre": nombre,
                "icono_lucide": icono,
                "soporta_interoperabilidad": interop,
                "activo": True,
            },
        )
        instituciones[siglas] = inst

        parr = parroquias[parr_key]
        dir_obj, _ = Direccion.objects.get_or_create(
            parroquia=parr,
            detalle=f"Av. Principal · {sede_nom}",
            defaults={"punto_referencia": f"Edificio Institucional {siglas}"},
        )
        sede, _ = Sede.objects.update_or_create(
            institucion=inst,
            nombre=sede_nom,
            defaults={
                "direccion": dir_obj,
                "codigo_sede": f"{siglas}-01",
                "capacidad_diaria_citas": 80,
                "activa": True,
            },
        )
        sedes[siglas] = sede

    return {"instituciones": instituciones, "sedes": sedes}
