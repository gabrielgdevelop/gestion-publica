from decimal import Decimal
from apps.tramites.models import (
    ConceptoPago,
    DependenciaTramiteDAG,
    OpcionRegla,
    ReglaCondicional,
    TipoTramite,
    TramiteRequisito,
)


def _add_regla(tramite, clave, pregunta, orden, opciones):
    regla, _ = ReglaCondicional.objects.update_or_create(
        tipo_tramite=tramite,
        clave=clave,
        defaults={"pregunta": pregunta, "orden": orden},
    )
    opts = {}
    for idx, (val, etq) in enumerate(opciones, start=1):
        opt, _ = OpcionRegla.objects.update_or_create(
            regla=regla,
            valor=val,
            defaults={"etiqueta": etq, "orden": idx},
        )
        opts[val] = opt
    return opts


def _link_req(tramite, requisito, opcion=None, obligatorio=True):
    TramiteRequisito.objects.update_or_create(
        tipo_tramite=tramite,
        requisito=requisito,
        opcion_activadora=opcion,
        defaults={"es_obligatorio": obligatorio},
    )


def _add_pago(tramite, codigo, nombre, monto, moneda_obj, opcion=None, exonerado=False):
    ConceptoPago.objects.update_or_create(
        tipo_tramite=tramite,
        codigo=codigo,
        defaults={
            "opcion_activadora": opcion,
            "nombre": nombre,
            "monto": Decimal(str(monto)),
            "moneda": moneda_obj,
            "es_exoneracion": exonerado,
        },
    )


def seed_tramites_y_dag(
    instituciones: dict,
    categorias: dict,
    requisitos: dict,
    *,
    tipos_cobro: dict,
    canales: dict,
    vigencias: dict,
    tiempos: dict,
    politicas_edad: dict,
    clasificaciones: dict,
    tipos_dependencia: dict,
    monedas: dict,
) -> dict:
    tramites = {}
    usd = monedas["USD"]

    # 1. SAIME · Renovación de Cédula (Gratuito, 10 años)
    t_ced, _ = TipoTramite.objects.update_or_create(
        slug="renovacion-cedula-identidad",
        defaults={
            "institucion": instituciones["SAIME"],
            "categoria": categorias["identidad-migracion"],
            "titulo": "Renovación de Cédula de Identidad",
            "descripcion_corta": "Renueva tu cédula venezolana por vencimiento, deterioro o extravío sin costo.",
            "tiempo_estimado": tiempos["1_DIA"],
            "tipo_cobro": tipos_cobro["GRATUITO"],
            "moneda_base": usd,
            "monto_base_usd": Decimal("0.00"),
            "vigencia": vigencias["10_ANIOS"],
            "canal": canales["MIXTO_TAQUILLA"],
            "politica_edad": politicas_edad["CEDULA_9_MAS"],
            "clasificacion": clasificaciones["EVENTO_VIDA_RECUPERACION"],
            "requiere_cita": True,
        },
    )
    opts_motivo = _add_regla(
        t_ced,
        "motivo",
        "¿Cuál es el motivo de tu solicitud?",
        1,
        [("vencimiento", "Vencimiento o deterioro"), ("extravio", "Extravío o robo")],
    )
    _link_req(t_ced, requisitos["CEDULA_IDENTIDAD"])
    _link_req(t_ced, requisitos["DENUNCIA_CICPC"], opcion=opts_motivo["extravio"])
    _add_pago(t_ced, "CEDULA_GRATUITA", "Trámite de Cédula de Identidad Venezolana", 0, usd, exonerado=True)
    tramites[t_ced.slug] = t_ced

    # 2. SAIME · Emisión de Pasaporte Ordinario / Habilitado 48h
    t_pas, _ = TipoTramite.objects.update_or_create(
        slug="emision-pasaporte-ordinario",
        defaults={
            "institucion": instituciones["SAIME"],
            "categoria": categorias["identidad-migracion"],
            "titulo": "Emisión de Pasaporte Electrónico",
            "descripcion_corta": "Solicita tu pasaporte ordinario o habilitado 48h con validación SAIME y arancel BCV.",
            "tiempo_estimado": tiempos["8_DIAS"],
            "tipo_cobro": tipos_cobro["ARANCEL_FIJO_DIVISA"],
            "moneda_base": usd,
            "monto_base_usd": Decimal("216.00"),
            "vigencia": vigencias["10_ANIOS"],
            "canal": canales["MIXTO_TAQUILLA"],
            "politica_edad": politicas_edad["TODA_EDAD"],
            "clasificacion": clasificaciones["EVENTO_VIDA"],
            "requiere_cita": True,
        },
    )
    opts_rango = _add_regla(
        t_pas,
        "rango_edad",
        "¿Cuál es el rango de edad del titular?",
        1,
        [("0_2", "0 a 2 años (3 años vigencia)"), ("3_17", "3 a 17 años (5 años vigencia)"), ("18_mas", "18 años o más (10 años vigencia)")],
    )
    opts_mod = _add_regla(
        t_pas,
        "modalidad",
        "¿Qué modalidad de emisión necesitas?",
        2,
        [("ordinaria", "Ordinaria (8 días hábiles)"), ("habilitada_48h", "Habilitada 48 horas (Caracas)")],
    )
    _link_req(t_pas, requisitos["CEDULA_IDENTIDAD"])
    _link_req(t_pas, requisitos["PARTIDA_NACIMIENTO"], opcion=opts_rango["0_2"])
    _link_req(t_pas, requisitos["AUTORIZACION_NOTARIADA"], opcion=opts_rango["3_17"])
    _add_pago(t_pas, "PAS_0_2", "Tasa Pasaporte Ordinario (0-2 años)", 108, usd, opcion=opts_rango["0_2"])
    _add_pago(t_pas, "PAS_3_17", "Tasa Pasaporte Ordinario (3-17 años)", 162, usd, opcion=opts_rango["3_17"])
    _add_pago(t_pas, "PAS_18_MAS", "Tasa Pasaporte Ordinario (18+ años)", 216, usd, opcion=opts_rango["18_mas"])
    _add_pago(t_pas, "PAS_HAB_48H", "Recargo Habilitación 48h Caracas", 134, usd, opcion=opts_mod["habilitada_48h"])
    tramites[t_pas.slug] = t_pas

    # 3. SAIME · Anulación de Pasaporte Extraviado
    t_anu, _ = TipoTramite.objects.update_or_create(
        slug="anulacion-pasaporte-saime",
        defaults={
            "institucion": instituciones["SAIME"],
            "categoria": categorias["identidad-migracion"],
            "titulo": "Anulación de Pasaporte por Extravío o Robo",
            "descripcion_corta": "Anula el serial de tu pasaporte extraviado como paso previo obligatorio a una nueva emisión.",
            "tiempo_estimado": tiempos["INMEDIATO"],
            "tipo_cobro": tipos_cobro["GRATUITO"],
            "moneda_base": usd,
            "monto_base_usd": Decimal("0.00"),
            "vigencia": vigencias["PERMANENTE"],
            "canal": canales["DIGITAL"],
            "politica_edad": politicas_edad["TODA_EDAD"],
            "clasificacion": clasificaciones["RECUPERACION"],
            "requiere_cita": False,
        },
    )
    _link_req(t_anu, requisitos["CEDULA_IDENTIDAD"])
    _link_req(t_anu, requisitos["DENUNCIA_CICPC"])
    tramites[t_anu.slug] = t_anu

    # 4. SENIAT · Inscripción de RIF por Primera Vez
    t_rif, _ = TipoTramite.objects.update_or_create(
        slug="inscripcion-rif-primera-vez",
        defaults={
            "institucion": instituciones["SENIAT"],
            "categoria": categorias["tributario-fiscal"],
            "titulo": "Inscripción de RIF por Primera Vez",
            "descripcion_corta": "Gestiona tu Registro Único de Información Fiscal (RIF) por primera vez ante el SENIAT.",
            "tiempo_estimado": tiempos["INMEDIATO"],
            "tipo_cobro": tipos_cobro["GRATUITO"],
            "moneda_base": usd,
            "monto_base_usd": Decimal("0.00"),
            "vigencia": vigencias["3_ANIOS"],
            "canal": canales["DIGITAL"],
            "politica_edad": politicas_edad["MAYORIA_EDAD_18"],
            "clasificacion": clasificaciones["EVENTO_VIDA"],
            "requiere_cita": False,
        },
    )
    _link_req(t_rif, requisitos["CEDULA_IDENTIDAD"])
    tramites[t_rif.slug] = t_rif

    # 5. SENIAT · Recuperación o Actualización de RIF
    t_rif_rec, _ = TipoTramite.objects.update_or_create(
        slug="recuperacion-actualizacion-rif",
        defaults={
            "institucion": instituciones["SENIAT"],
            "categoria": categorias["tributario-fiscal"],
            "titulo": "Recuperación y Actualización de RIF",
            "descripcion_corta": "Descarga tu comprobante de RIF vigente o actualiza domicilio fiscal y cargas familiares.",
            "tiempo_estimado": tiempos["INMEDIATO"],
            "tipo_cobro": tipos_cobro["GRATUITO"],
            "moneda_base": usd,
            "monto_base_usd": Decimal("0.00"),
            "vigencia": vigencias["3_ANIOS"],
            "canal": canales["DIGITAL"],
            "politica_edad": politicas_edad["TODA_EDAD"],
            "clasificacion": clasificaciones["RECUPERACION"],
            "requiere_cita": False,
        },
    )
    _link_req(t_rif_rec, requisitos["CEDULA_IDENTIDAD"])
    tramites[t_rif_rec.slug] = t_rif_rec

    # 6. SAREN · Protocolización de Título Universitario
    t_tit, _ = TipoTramite.objects.update_or_create(
        slug="protocolizacion-titulo-universitario",
        defaults={
            "institucion": instituciones["SAREN"],
            "categoria": categorias["registros-notarias"],
            "titulo": "Protocolización de Título Universitario",
            "descripcion_corta": "Registra tu título universitario ante el Registro Principal SAREN con validación académica.",
            "tiempo_estimado": tiempos["5_DIAS"],
            "tipo_cobro": tipos_cobro["ARANCEL_FIJO_DIVISA"],
            "moneda_base": usd,
            "monto_base_usd": Decimal("25.00"),
            "vigencia": vigencias["PERMANENTE"],
            "canal": canales["MIXTO_TAQUILLA"],
            "politica_edad": politicas_edad["ADULTO_18_FLEXIBLE"],
            "clasificacion": clasificaciones["EVENTO_VIDA"],
            "requiere_cita": True,
        },
    )
    _link_req(t_tit, requisitos["CEDULA_IDENTIDAD"])
    _link_req(t_tit, requisitos["TITULO_UNIVERSITARIO"])
    _link_req(t_tit, requisitos["NOTAS_CERTIFICADAS"])
    _add_pago(t_tit, "SAREN_TITULO", "Arancel de Protocolización de Título Universitario", 25, usd)
    tramites[t_tit.slug] = t_tit

    # 7. SAREN · Constitución de Empresa Mercantil
    t_emp, _ = TipoTramite.objects.update_or_create(
        slug="constitucion-empresa-mercantil",
        defaults={
            "institucion": instituciones["SAREN"],
            "categoria": categorias["propiedad-empresas"],
            "titulo": "Constitución de Empresa Mercantil (C.A. / PyME)",
            "descripcion_corta": "Reserva de denominación y registro de acta constitutiva ante el Registro Mercantil SAREN.",
            "tiempo_estimado": tiempos["7_DIAS"],
            "tipo_cobro": tipos_cobro["ARANCEL_FIJO_DIVISA"],
            "moneda_base": usd,
            "monto_base_usd": Decimal("120.00"),
            "vigencia": vigencias["PERMANENTE"],
            "canal": canales["MIXTO_TAQUILLA"],
            "politica_edad": politicas_edad["MAYORIA_EDAD_18"],
            "clasificacion": clasificaciones["EVENTO_VIDA"],
            "requiere_cita": True,
        },
    )
    _link_req(t_emp, requisitos["CEDULA_IDENTIDAD"])
    _link_req(t_emp, requisitos["RIF_VIGENTE"])
    _link_req(t_emp, requisitos["ACTA_CONSTITUTIVA"])
    opts_emp = _add_regla(
        t_emp,
        "tipo_empresa",
        "¿Qué tipo de sociedad mercantil vas a constituir?",
        1,
        [
            ("ca", "Compañía Anónima / Sociedad Mercantil ordinaria"),
            ("pyme", "Pequeña y Mediana Empresa (PyME · Exonerada por Providencia 002, Art. 6)"),
        ],
    )
    _add_pago(t_emp, "SAREN_EMPRESA", "Arancel de Constitución Mercantil (C.A.)", 120, usd, opcion=opts_emp["ca"])
    _add_pago(
        t_emp,
        "SAREN_PYME_EXONERADA",
        "Exoneración legal PyME (Providencia SAREN 002, Art. 6)",
        0,
        usd,
        opcion=opts_emp["pyme"],
        exonerado=True,
    )
    tramites[t_emp.slug] = t_emp

    # 8. INTT · Licencia de Conducir 3er Grado
    t_lic, _ = TipoTramite.objects.update_or_create(
        slug="licencia-conducir-3er-grado",
        defaults={
            "institucion": instituciones["INTT"],
            "categoria": categorias["transporte-licencias"],
            "titulo": "Licencia de Conducir 3er Grado (Particular / Juvenil)",
            "descripcion_corta": "Emisión o renovación de licencia de conducir particular. Jóvenes de 16-17 años con autorización notariada.",
            "tiempo_estimado": tiempos["3_DIAS"],
            "tipo_cobro": tipos_cobro["ARANCEL_FIJO_DIVISA"],
            "moneda_base": usd,
            "monto_base_usd": Decimal("35.00"),
            "vigencia": vigencias["10_ANIOS"],
            "canal": canales["MIXTO_TAQUILLA"],
            "politica_edad": politicas_edad["JUVENIL_16_NOTARIADA"],
            "clasificacion": clasificaciones["EVENTO_VIDA"],
            "requiere_cita": True,
        },
    )
    _add_regla(
        t_lic,
        "tipo_solicitud",
        "¿Es emisión por primera vez o renovación?",
        1,
        [("primera_vez", "Primera vez (requiere examen teórico-práctico)"), ("renovacion", "Renovación de licencia vencida")],
    )
    _link_req(t_lic, requisitos["CEDULA_IDENTIDAD"])
    _link_req(t_lic, requisitos["CERTIFICADO_MEDICO"])
    _add_pago(t_lic, "INTT_LIC_3", "Arancel Emisión/Renovación Licencia 3er Grado", 35, usd)
    tramites[t_lic.slug] = t_lic

    # 9. SUNAVI / Catastro · Solvencia y Ficha Catastral
    t_cat, _ = TipoTramite.objects.update_or_create(
        slug="solvencia-catastro-municipal",
        defaults={
            "institucion": instituciones["SUNAVI_CAT"],
            "categoria": categorias["vivienda-catastro"],
            "titulo": "Solvencia de Derecho de Frente y Ficha Catastral",
            "descripcion_corta": "Consulta y emisión de ficha catastral y solvencia inmobiliaria municipal.",
            "tiempo_estimado": tiempos["4_DIAS"],
            "tipo_cobro": tipos_cobro["ARANCEL_FIJO_DIVISA"],
            "moneda_base": usd,
            "monto_base_usd": Decimal("18.00"),
            "vigencia": vigencias["1_ANIO"],
            "canal": canales["DIGITAL"],
            "politica_edad": politicas_edad["MAYORIA_EDAD_18"],
            "clasificacion": clasificaciones["ORDINARIO"],
            "requiere_cita": False,
        },
    )
    _link_req(t_cat, requisitos["CEDULA_IDENTIDAD"])
    _link_req(t_cat, requisitos["DOCUMENTO_PROPIEDAD"])
    _add_pago(t_cat, "CAT_SOLVENCIA", "Tasa de Ficha y Solvencia Catastral", 18, usd)
    tramites[t_cat.slug] = t_cat

    # 10. SAPI · Registro de Marca Comercial
    t_mar, _ = TipoTramite.objects.update_or_create(
        slug="registro-marca-comercial",
        defaults={
            "institucion": instituciones["SAPI"],
            "categoria": categorias["propiedad-empresas"],
            "titulo": "Registro de Marca Comercial",
            "descripcion_corta": "Búsqueda fonética y registro oficial de marca comercial ante el SAPI.",
            "tiempo_estimado": tiempos["15_DIAS"],
            "tipo_cobro": tipos_cobro["ARANCEL_FIJO_DIVISA"],
            "moneda_base": usd,
            "monto_base_usd": Decimal("80.00"),
            "vigencia": vigencias["15_ANIOS"],
            "canal": canales["DIGITAL"],
            "politica_edad": politicas_edad["MAYORIA_EDAD_18"],
            "clasificacion": clasificaciones["ORDINARIO"],
            "requiere_cita": False,
        },
    )
    _link_req(t_mar, requisitos["CEDULA_IDENTIDAD"])
    _link_req(t_mar, requisitos["RIF_VIGENTE"])
    _link_req(t_mar, requisitos["LOGO_MARCA"])
    _add_pago(t_mar, "SAPI_MARCA", "Arancel de Solicitud de Marca Comercial", 80, usd)
    tramites[t_mar.slug] = t_mar

    # 11. RNC · Inscripción en Registro Nacional de Contratistas
    t_rnc, _ = TipoTramite.objects.update_or_create(
        slug="inscripcion-registro-contratistas",
        defaults={
            "institucion": instituciones["RNC_MUN"],
            "categoria": categorias["propiedad-empresas"],
            "titulo": "Inscripción en el Registro Nacional de Contratistas (RNC)",
            "descripcion_corta": "Habilita a tu empresa para contratar con entes del Estado venezolano.",
            "tiempo_estimado": tiempos["5_DIAS"],
            "tipo_cobro": tipos_cobro["ARANCEL_FIJO_DIVISA"],
            "moneda_base": usd,
            "monto_base_usd": Decimal("60.00"),
            "vigencia": vigencias["1_ANIO"],
            "canal": canales["DIGITAL"],
            "politica_edad": politicas_edad["MAYORIA_EDAD_18"],
            "clasificacion": clasificaciones["ORDINARIO"],
            "requiere_cita": False,
        },
    )
    _link_req(t_rnc, requisitos["RIF_VIGENTE"])
    _link_req(t_rnc, requisitos["ACTA_CONSTITUTIVA"])
    _add_pago(t_rnc, "RNC_INSCRIPCION", "Tasa de Inscripción y Calificación RNC", 60, usd)
    tramites[t_rnc.slug] = t_rnc

    # 12. MPPE / CDCE · Copia Certificada de Título de Bachiller / Notas
    t_mppe, _ = TipoTramite.objects.update_or_create(
        slug="copia-certificada-titulo-cdce",
        defaults={
            "institucion": instituciones["MPPE_CDCE"],
            "categoria": categorias["educacion-titulos"],
            "titulo": "Copia Certificada de Título de Bachiller y Notas (MPPE / CDCE)",
            "descripcion_corta": "Recupera tu título de bachiller o notas certificadas por Código DEA. Si el plantel cerró, se enruta gratis a la Zona Educativa.",
            "tiempo_estimado": tiempos["5_DIAS"],
            "tipo_cobro": tipos_cobro["GRATUITO"],
            "moneda_base": usd,
            "monto_base_usd": Decimal("0.00"),
            "vigencia": vigencias["PERMANENTE"],
            "canal": canales["MIXTO_ZONA_EDUCATIVA"],
            "politica_edad": politicas_edad["TODA_EDAD"],
            "clasificacion": clasificaciones["RECUPERACION"],
            "requiere_cita": False,
        },
    )
    _link_req(t_mppe, requisitos["CEDULA_IDENTIDAD"])
    _link_req(t_mppe, requisitos["PARTIDA_NACIMIENTO"])
    tramites[t_mppe.slug] = t_mppe

    # 13. SAREN · Copia Certificada / Registro de Partida de Nacimiento
    t_part, _ = TipoTramite.objects.update_or_create(
        slug="partida-nacimiento-certificada-saren",
        defaults={
            "institucion": instituciones["SAREN"],
            "categoria": categorias["registros-notarias"],
            "titulo": "Registro y Copia Certificada de Partida de Nacimiento (SAREN)",
            "descripcion_corta": "Registra o solicita la copia certificada de tu Partida de Nacimiento ante el Registro Civil / SAREN para resguardarla en tu Bóveda Digital.",
            "tiempo_estimado": tiempos["3_DIAS"],
            "tipo_cobro": tipos_cobro["GRATUITO"],
            "moneda_base": usd,
            "monto_base_usd": Decimal("0.00"),
            "vigencia": vigencias["PERMANENTE"],
            "canal": canales["MIXTO_TAQUILLA"],
            "politica_edad": politicas_edad["TODA_EDAD"],
            "clasificacion": clasificaciones["EVENTO_VIDA_RECUPERACION"],
            "requiere_cita": True,
        },
    )
    _link_req(t_part, requisitos["CEDULA_IDENTIDAD"])
    _link_req(t_part, requisitos["PARTIDA_NACIMIENTO"])
    tramites[t_part.slug] = t_part

    # Grafo DAG Inicial de Prerrequisitos Interinstitucionales (bloqueo lógico real)
    aristas_dag = [
        ("emision-pasaporte-ordinario", "renovacion-cedula-identidad", "Cédula vigente obligatoria para pasaporte SAIME."),
        ("inscripcion-rif-primera-vez", "renovacion-cedula-identidad", "Sin cédula vigente (SAIME) no es posible inscribir el RIF ante el SENIAT."),
        ("partida-nacimiento-certificada-saren", "renovacion-cedula-identidad", "Sin cédula vigente (SAIME) no se puede gestionar la copia certificada de partida de nacimiento."),
        ("copia-certificada-titulo-cdce", "partida-nacimiento-certificada-saren", "Sin partida de nacimiento certificada (SAREN) no se pueden tramitar notas certificadas ni título de bachiller."),
        ("constitucion-empresa-mercantil", "inscripcion-rif-primera-vez", "RIF personal obligatorio para socios de empresa mercantil."),
        ("registro-marca-comercial", "inscripcion-rif-primera-vez", "RIF vigente requerido para registrar marca en SAPI."),
        ("inscripcion-registro-contratistas", "constitucion-empresa-mercantil", "Acta constitutiva SAREN obligatoria para inscripción en RNC."),
    ]
    for orig_slug, pre_slug, desc in aristas_dag:
        DependenciaTramiteDAG.objects.update_or_create(
            tramite_origen=tramites[orig_slug],
            tramite_prerrequisito=tramites[pre_slug],
            defaults={
                "tipo_dependencia": tipos_dependencia["OBLIGATORIO"],
                "descripcion": desc,
                "activo": True,
            },
        )

    return tramites
