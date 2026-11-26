from decimal import Decimal
from apps.instituciones.models import Institucion
from apps.tramites.models import (
    CategoriaTramite,
    ConceptoPago,
    OpcionRegla,
    ReglaCondicional,
    Requisito,
    TipoTramite,
    TramiteRequisito,
)


def _vincular(
    tramite: TipoTramite,
    requisito: Requisito,
    opcion: OpcionRegla | None = None,
    obligatorio: bool = True,
) -> None:
    TramiteRequisito.objects.update_or_create(
        tipo_tramite=tramite,
        requisito=requisito,
        opcion_activadora=opcion,
        defaults={"es_obligatorio": obligatorio},
    )


def seed_tramites_base(
    instituciones: dict[str, Institucion],
    categorias: dict[str, CategoriaTramite],
    req: dict[str, Requisito],
) -> None:
    # 1. SAIME - Renovación de Cédula
    t1, _ = TipoTramite.objects.update_or_create(
        slug="renovacion-cedula",
        defaults={
            "institucion": instituciones["SAIME"],
            "categoria": categorias["identidad"],
            "titulo": "Renovación de Cédula de Identidad",
            "descripcion_corta": "Actualiza tu documento de identidad con validación directa de identidad y cita en sede SAIME.",
            "tiempo_estimado": "1 día hábil",
            "costo_base": "Exonerado",
            "vigencia": "10 años",
            "canal": "Pre-validación Digital + Taquilla SAIME",
            "requiere_cita": True,
            "version": "v2.1",
            "activo": True,
        },
    )
    r1, _ = ReglaCondicional.objects.update_or_create(
        tipo_tramite=t1, clave="motivo",
        defaults={"pregunta": "¿Cuál es el motivo de la renovación?", "orden": 1},
    )
    OpcionRegla.objects.update_or_create(regla=r1, valor="vencimiento", defaults={"etiqueta": "Vencimiento o deterioro", "orden": 1})
    op_ext, _ = OpcionRegla.objects.update_or_create(regla=r1, valor="extravio", defaults={"etiqueta": "Extravío o robo", "orden": 2})
    _vincular(t1, req["CEDULA_SAIME"])
    _vincular(t1, req["DENUNCIA_EXTRAVIO"], op_ext)
    ConceptoPago.objects.update_or_create(
        tipo_tramite=t1, codigo="EXONERACION_CEDULA",
        defaults={"nombre": "Trámite gratuito por Ley de Identificación", "monto": Decimal("0.00"), "moneda": "VES", "es_exoneracion": True},
    )

    # 2. SAIME - Pasaporte Ordinario
    t2, _ = TipoTramite.objects.update_or_create(
        slug="pasaporte-ordinario-saime",
        defaults={
            "institucion": instituciones["SAIME"],
            "categoria": categorias["identidad"],
            "titulo": "Emisión de Pasaporte Ordinario",
            "descripcion_corta": "Solicita tu pasaporte electrónico con validación biométrica SAIME, pago de arancel y cita presencial.",
            "tiempo_estimado": "8 días hábiles",
            "costo_base": "Según modalidad (Ordinaria / Expresa)",
            "vigencia": "10 años",
            "canal": "Pre-validación Digital + Captación SAIME",
            "requiere_cita": True,
            "version": "v1.3",
            "activo": True,
        },
    )
    r2_edad, _ = ReglaCondicional.objects.update_or_create(
        tipo_tramite=t2, clave="titular",
        defaults={"pregunta": "¿Para quién es el pasaporte?", "orden": 1},
    )
    OpcionRegla.objects.update_or_create(regla=r2_edad, valor="adulto", defaults={"etiqueta": "Mayor de edad", "orden": 1})
    op_menor, _ = OpcionRegla.objects.update_or_create(regla=r2_edad, valor="menor", defaults={"etiqueta": "Niño, niña o adolescente", "orden": 2})

    r2_mod, _ = ReglaCondicional.objects.update_or_create(
        tipo_tramite=t2, clave="modalidad",
        defaults={"pregunta": "¿Qué modalidad de emisión necesitas?", "orden": 2},
    )
    OpcionRegla.objects.update_or_create(regla=r2_mod, valor="ordinaria", defaults={"etiqueta": "Ordinaria (8 días hábiles)", "orden": 1})
    op_exp, _ = OpcionRegla.objects.update_or_create(regla=r2_mod, valor="expresa", defaults={"etiqueta": "Habilitación Expresa (48h)", "orden": 2})

    _vincular(t2, req["CEDULA_SAIME"])
    _vincular(t2, req["COMPROBANTE_ARANCEL"])
    _vincular(t2, req["PARTIDA_NACIMIENTO"], op_menor)
    ConceptoPago.objects.update_or_create(
        tipo_tramite=t2, codigo="ARANCEL_PASAPORTE_BASE",
        defaults={"nombre": "Tasa de Emisión de Pasaporte Ordinario", "monto": Decimal("7200.00"), "moneda": "VES", "es_exoneracion": False},
    )
    ConceptoPago.objects.update_or_create(
        tipo_tramite=t2, codigo="HABILITACION_EXPRESA",
        defaults={"opcion_activadora": op_exp, "nombre": "Recargo por Habilitación Expresa (48h)", "monto": Decimal("3500.00"), "moneda": "VES", "es_exoneracion": False},
    )

    # 3. SENIAT - RIF
    t3, _ = TipoTramite.objects.update_or_create(
        slug="actualizacion-rif",
        defaults={
            "institucion": instituciones["SENIAT"],
            "categoria": categorias["tributario"],
            "titulo": "Inscripción o Actualización de RIF",
            "descripcion_corta": "Actualiza tu Registro de Información Fiscal natural o jurídico con verificación directa ante SAIME y SENIAT.",
            "tiempo_estimado": "24 horas",
            "costo_base": "Exonerado",
            "vigencia": "3 años",
            "canal": "Digital + Validación SENIAT",
            "requiere_cita": False,
            "version": "v1.4",
            "activo": True,
        },
    )
    r3, _ = ReglaCondicional.objects.update_or_create(
        tipo_tramite=t3, clave="tipo_contribuyente",
        defaults={"pregunta": "¿Qué tipo de contribuyente eres?", "orden": 1},
    )
    OpcionRegla.objects.update_or_create(regla=r3, valor="natural", defaults={"etiqueta": "Persona Natural", "orden": 1})
    op_jur, _ = OpcionRegla.objects.update_or_create(regla=r3, valor="juridico", defaults={"etiqueta": "Persona Jurídica / Empresa", "orden": 2})
    _vincular(t3, req["RIF_SENIAT"])
    _vincular(t3, req["ACTA_CONSTITUTIVA"], op_jur)

    # 4. SENIAT - Solvencia Fiscal
    t4, _ = TipoTramite.objects.update_or_create(
        slug="solvencia-fiscal-seniat",
        defaults={
            "institucion": instituciones["SENIAT"],
            "categoria": categorias["tributario"],
            "titulo": "Certificado de Solvencia Fiscal Electrónica",
            "descripcion_corta": "Emite tu constancia de solvencia tributaria verificando RIF y última declaración ISLR ante SENIAT.",
            "tiempo_estimado": "2 días hábiles",
            "costo_base": "Exonerado",
            "vigencia": "90 días",
            "canal": "Pre-validación Digital + Gerencia SENIAT",
            "requiere_cita": True,
            "version": "v1.0",
            "activo": True,
        },
    )
    _vincular(t4, req["RIF_SENIAT"])
    _vincular(t4, req["DECLARACION_ISLR"])

    # 5. SAREN - Título Universitario
    t5, _ = TipoTramite.objects.update_or_create(
        slug="registro-titulo-universitario",
        defaults={
            "institucion": instituciones["SAREN"],
            "categoria": categorias["registros"],
            "titulo": "Protocolización de Título Universitario",
            "descripcion_corta": "Registra tu título profesional ante el Registro Principal SAREN validando identidad y consignando recaudos en digital.",
            "tiempo_estimado": "3 días hábiles",
            "costo_base": "650 VES",
            "vigencia": "Permanente",
            "canal": "Pre-validación Digital + Registro Principal SAREN",
            "requiere_cita": True,
            "version": "v3.0",
            "activo": True,
        },
    )
    r5, _ = ReglaCondicional.objects.update_or_create(
        tipo_tramite=t5, clave="modalidad_saren",
        defaults={"pregunta": "¿Qué modalidad de protocolización prefieres?", "orden": 1},
    )
    OpcionRegla.objects.update_or_create(regla=r5, valor="ordinaria", defaults={"etiqueta": "Tramitación Ordinaria (3 días)", "orden": 1})
    op_saren_urg, _ = OpcionRegla.objects.update_or_create(regla=r5, valor="habilitada", defaults={"etiqueta": "Habilitación Urgente (24 horas)", "orden": 2})
    _vincular(t5, req["CEDULA_SAIME"])
    _vincular(t5, req["VERIFICACION_SAREN"])
    _vincular(t5, req["TITULO_UNIVERSITARIO"])
    _vincular(t5, req["NOTAS_CERTIFICADAS"])
    ConceptoPago.objects.update_or_create(
        tipo_tramite=t5, codigo="TASA_REGISTRO_TITULO",
        defaults={"nombre": "Tasa Base de Protocolización de Título", "monto": Decimal("650.00"), "moneda": "VES", "es_exoneracion": False},
    )
    ConceptoPago.objects.update_or_create(
        tipo_tramite=t5, codigo="HABILITACION_SAREN_24H",
        defaults={"opcion_activadora": op_saren_urg, "nombre": "Tasa de Habilitación Urgente SAREN", "monto": Decimal("450.00"), "moneda": "VES", "es_exoneracion": False},
    )

    # 6. SAREN - Acta Constitutiva
    t6, _ = TipoTramite.objects.update_or_create(
        slug="registro-acta-constitutiva-saren",
        defaults={
            "institucion": instituciones["SAREN"],
            "categoria": categorias["registros"],
            "titulo": "Registro de Acta Constitutiva Mercantil",
            "descripcion_corta": "Constituye tu empresa o firma personal ante el Registro Mercantil SAREN con revisión previa documental.",
            "tiempo_estimado": "5 días hábiles",
            "costo_base": "1.800 VES",
            "vigencia": "Permanente",
            "canal": "Pre-validación Digital + Registro Mercantil SAREN",
            "requiere_cita": True,
            "version": "v1.2",
            "activo": True,
        },
    )
    _vincular(t6, req["RIF_SENIAT"])
    _vincular(t6, req["VERIFICACION_SAREN"])
    _vincular(t6, req["RESERVA_NOMBRE"])
    _vincular(t6, req["ACTA_CONSTITUTIVA"])
    _vincular(t6, req["BALANCE_APERTURA"])
    _vincular(t6, req["COMPROBANTE_ARANCEL"])
