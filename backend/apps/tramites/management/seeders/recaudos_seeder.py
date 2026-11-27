from apps.tramites.models import (
    AlgoritmoHash,
    BloqueHorario,
    CanalAtencion,
    CategoriaTramite,
    ClasificacionTramite,
    EstadoCita,
    EstadoDocumento,
    EstadoSolicitud,
    PoliticaEdad,
    Requisito,
    ResultadoVerificacion,
    SeveridadAlerta,
    TiempoEstimado,
    TipoAlerta,
    TipoCertificado,
    TipoCobro,
    TipoDatoCampo,
    TipoDependencia,
    TipoRecaudo,
    TipoVerificacion,
    VigenciaTramite,
)


def seed_recaudos_y_estados(instituciones: dict) -> dict:
    # 0. Tablas fijas catálogo para trámites, citas, archivos, verificaciones y alertas
    tipos_cobro = {}
    for cod, nom in [
        ("GRATUITO", "Gratuito / Exonerado"),
        ("ARANCEL_FIJO_DIVISA", "Arancel Fijo en Divisa (USD / BCV)"),
        ("ARANCEL_POR_FOLIO", "Arancel por Folio (USD / BCV)"),
        ("EXONERADO_CONDICIONAL", "Exonerado Condicional"),
    ]:
        obj, _ = TipoCobro.objects.update_or_create(codigo=cod, defaults={"nombre": nom})
        tipos_cobro[cod] = obj

    canales = {}
    for cod, nom in [
        ("DIGITAL", "100% Digital"),
        ("MIXTO_TAQUILLA", "Pre-validación Digital + Taquilla Presencial"),
        ("MIXTO_ZONA_EDUCATIVA", "Digital + Zona Educativa (CDCE)"),
    ]:
        obj, _ = CanalAtencion.objects.update_or_create(codigo=cod, defaults={"nombre": nom})
        canales[cod] = obj

    vigencias = {}
    for cod, nom, dias in [
        ("PERMANENTE", "Permanente", None),
        ("1_ANIO", "1 año", 365),
        ("3_ANIOS", "3 años", 1095),
        ("5_ANIOS", "5 años", 1825),
        ("10_ANIOS", "10 años", 3650),
        ("15_ANIOS", "15 años", 5475),
    ]:
        obj, _ = VigenciaTramite.objects.update_or_create(
            codigo=cod, defaults={"nombre": nom, "dias_referencia": dias}
        )
        vigencias[cod] = obj

    tiempos = {}
    for cod, nom, dias in [
        ("INMEDIATO", "Inmediato (digital)", 0),
        ("1_DIA", "1 día hábil", 1),
        ("3_DIAS", "3 días hábiles", 3),
        ("4_DIAS", "4 días hábiles", 4),
        ("5_DIAS", "5 días hábiles", 5),
        ("7_DIAS", "7 días hábiles", 7),
        ("8_DIAS", "8 días hábiles (48h habilitado)", 8),
        ("15_DIAS", "15 días hábiles", 15),
    ]:
        obj, _ = TiempoEstimado.objects.update_or_create(
            codigo=cod, defaults={"nombre": nom, "dias_habiles": dias}
        )
        tiempos[cod] = obj

    politicas_edad = {}
    for cod, nom, emin, mayoria, notaria in [
        ("TODA_EDAD", "Apto para todas las edades", 0, False, False),
        ("CEDULA_9_MAS", "Desde 9 años cumplidos", 9, False, False),
        ("JUVENIL_16_NOTARIADA", "Desde 16 años (autorización notariada 16-17)", 16, False, True),
        ("ADULTO_18_FLEXIBLE", "Desde 18 años cumplidos", 18, False, False),
        ("MAYORIA_EDAD_18", "Requiere mayoría de edad estricta (18+)", 18, True, False),
    ]:
        obj, _ = PoliticaEdad.objects.update_or_create(
            codigo=cod,
            defaults={
                "nombre": nom,
                "edad_minima": emin,
                "requiere_mayoria_edad": mayoria,
                "permite_autorizacion_notariada": notaria,
            },
        )
        politicas_edad[cod] = obj

    clasificaciones = {}
    for cod, nom in [
        ("ORDINARIO", "Trámite Ordinario"),
        ("EVENTO_VIDA", "Evento de Vida Ciudadano"),
        ("RECUPERACION", "Recuperación Documental"),
        ("EVENTO_VIDA_RECUPERACION", "Evento de Vida y Recuperación"),
    ]:
        obj, _ = ClasificacionTramite.objects.update_or_create(codigo=cod, defaults={"nombre": nom})
        clasificaciones[cod] = obj

    for cod, nom in [
        ("TEXTO", "Texto"),
        ("CODIGO", "Código / Registro"),
        ("NUMERO", "Número"),
        ("FECHA", "Fecha"),
    ]:
        TipoDatoCampo.objects.update_or_create(codigo=cod, defaults={"nombre": nom})

    tipos_dependencia = {}
    for cod, nom in [
        ("OBLIGATORIO", "Prerrequisito Obligatorio"),
        ("CONDICIONAL", "Prerrequisito Condicional"),
    ]:
        obj, _ = TipoDependencia.objects.update_or_create(codigo=cod, defaults={"nombre": nom})
        tipos_dependencia[cod] = obj

    for cod, nom in [
        ("PROGRAMADA", "Programada"),
        ("ATENDIDA", "Atendida"),
        ("NO_ASISTIO", "No asistió"),
        ("REPROGRAMADA", "Reprogramada"),
    ]:
        EstadoCita.objects.update_or_create(codigo=cod, defaults={"nombre": nom})

    for idx, (cod, etq) in enumerate(
        [
            ("08_09", "08:00 - 09:00"),
            ("09_10", "09:00 - 10:00"),
            ("10_11", "10:00 - 11:00"),
            ("11_12", "11:00 - 12:00"),
            ("13_14", "13:00 - 14:00"),
            ("14_15", "14:00 - 15:00"),
            ("15_16", "15:00 - 16:00"),
        ],
        start=1,
    ):
        BloqueHorario.objects.update_or_create(codigo=cod, defaults={"etiqueta": etq, "orden": idx})

    for cod, nom in [
        ("SHA256_HMAC", "SHA-256+HMAC-SHA256"),
        ("BLAKE2B_HMAC_SHA3", "BLAKE2b-256+HMAC-SHA3"),
    ]:
        AlgoritmoHash.objects.update_or_create(codigo=cod, defaults={"nombre": nom})

    for cod, nom in [
        ("CRUCE_ENTE_EMISOR", "Validación con ente emisor"),
        ("AUDITORIA_DOCUMENTAL", "Auditoría documental por funcionario"),
        ("VERIFICACION_QR_TAQUILLA", "Verificación QR en taquilla"),
        ("INTEGRIDAD_CRIPTOGRAFICA", "Chequeo criptográfico SHA-256+HMAC"),
    ]:
        TipoVerificacion.objects.update_or_create(codigo=cod, defaults={"nombre": nom})

    for cod, nom in [
        ("VALIDA", "Válida"),
        ("OBSERVADA", "Observada"),
        ("RECHAZADA", "Rechazada"),
        ("EXPIRADA", "Expirada"),
    ]:
        ResultadoVerificacion.objects.update_or_create(codigo=cod, defaults={"nombre": nom})

    for cod, nom in [
        ("COMPROBANTE_PREVALIDACION", "Comprobante de Pre-validación"),
        ("RESOLUCION_FINAL", "Certificado / Resolución Final"),
    ]:
        TipoCertificado.objects.update_or_create(codigo=cod, defaults={"nombre": nom})

    for cod, nom in [
        ("REINTENTOS_PAGO", "Exceso de intentos de conciliación Pago Móvil"),
        ("AUTOGESTION_EJECUTIVA", "Autogestión ejecutiva presidencial auditada"),
        ("ACCESO_CROSS_ENTE", "Intento de acceso inter-institucional no autorizado"),
        ("DOCUMENTO_ALTERADO", "Discrepancia criptográfica SHA-256 en bóveda"),
    ]:
        TipoAlerta.objects.update_or_create(codigo=cod, defaults={"nombre": nom})

    for cod, nom, orden in [
        ("MEDIA", "Media", 1),
        ("ALTA", "Alta", 2),
        ("CRITICA", "Crítica", 3),
    ]:
        SeveridadAlerta.objects.update_or_create(codigo=cod, defaults={"nombre": nom, "orden": orden})

    # 1. Estados de Solicitud
    estados_sol = [
        ("BORRADOR", "Borrador", "slate", False, 1),
        ("PENDIENTE_PAGO", "Pendiente de Pago", "amber", False, 2),
        ("EN_REVISION", "En Revisión Documental", "blue", False, 3),
        ("EN_REVISION_DOCS", "En Revisión Documental", "blue", False, 3),
        ("SUBSANACION_REQUERIDA", "Subsanación Requerida", "rose", False, 4),
        ("OBSERVADA", "Observada / Subsanación", "rose", False, 4),
        ("PREVALIDADO_QR", "Pre-validado con QR", "emerald", False, 5),
        ("PREVALIDADA_QR", "Pre-validada con QR", "emerald", False, 5),
        ("CITA_AGENDADA", "Cita Agendada", "indigo", False, 6),
        ("EN_TAQUILLA", "En Taquilla Presencial", "sky", False, 7),
        ("APROBADO", "Aprobado y Emitido", "emerald", False, 8),
        ("APROBADA", "Aprobada y Emitida", "emerald", False, 8),
        ("RECHAZADO", "Rechazado", "red", True, 9),
        ("RECHAZADA", "Rechazada", "red", True, 9),
        ("FINALIZADO", "Finalizado", "emerald", True, 10),
        ("FINALIZADA", "Finalizada", "emerald", True, 10),
    ]
    for cod, nom, color, final, orden in estados_sol:
        EstadoSolicitud.objects.update_or_create(
            codigo=cod,
            defaults={"nombre": nom, "color_ui": color, "es_estado_final": final, "orden": orden},
        )

    # 2. Estados de Documento
    for cod, nom in [
        ("PENDIENTE", "Pendiente de carga"),
        ("CARGADO", "Cargado en bóveda"),
        ("VALIDADO_ENTE", "Validado automáticamente por el ente"),
        ("EXONERADO_INTEROPERABILIDAD", "Exonerado por interoperabilidad estatal"),
        ("APROBADO", "Aprobado por funcionario"),
        ("RECHAZADO", "Rechazado (requiere subsanación v2)"),
    ]:
        EstadoDocumento.objects.update_or_create(codigo=cod, defaults={"nombre": nom})

    # 3. Categorías de trámites
    categorias = {}
    for slug, nom, icono in [
        ("identidad-migracion", "Identidad y Migración", "id-card"),
        ("tributario-fiscal", "Tributario y Fiscal", "receipt-text"),
        ("registros-notarias", "Registros y Notarías", "file-check-2"),
        ("transporte-licencias", "Transporte y Licencias", "car"),
        ("vivienda-catastro", "Vivienda y Catastro", "home"),
        ("propiedad-empresas", "Propiedad Intelectual y Empresas", "briefcase"),
        ("educacion-titulos", "Educación y Títulos", "graduation-cap"),
    ]:
        cat, _ = CategoriaTramite.objects.update_or_create(
            slug=slug, defaults={"nombre": nom, "icono": icono}
        )
        categorias[slug] = cat

    # 4. Tipos de recaudo y requisitos
    recaudos_cfg = [
        ("CEDULA_IDENTIDAD", "Cédula de Identidad", 3650, False, "SAIME", "Verificación de Cédula de Identidad", "Validación directa de identidad civil ante SAIME."),
        ("PARTIDA_NACIMIENTO", "Partida de Nacimiento", None, False, "SAREN", "Partida de Nacimiento Certificada", "Acta de nacimiento emitida por el Registro Civil / SAREN."),
        ("RIF_VIGENTE", "Comprobante RIF", 1095, True, "SENIAT", "Comprobante de RIF Vigente", "Registro Único de Información Fiscal emitido por SENIAT."),
        ("CERTIFICADO_MEDICO", "Certificado Médico Vial", 365, True, "INTT", "Certificado Médico Vial Vigente", "Certificado médico avalado para conducción."),
        ("AUTORIZACION_NOTARIADA", "Autorización Notariada de Padres", 180, True, "SAREN", "Autorización Notariada de Representantes Legales", "Requerida para menores de 18 años en trámites habilitados."),
        ("TITULO_UNIVERSITARIO", "Título Universitario", None, False, "MPPE_CDCE", "Título Universitario Original Digitalizado", "Pergamino universitario para protocolización SAREN."),
        ("NOTAS_CERTIFICADAS", "Notas Certificadas", None, False, "MPPE_CDCE", "Notas Certificadas de Bachillerato / Universidad", "Respaldo académico emitido por plantel o CDCE."),
        ("DENUNCIA_CICPC", "Denuncia de Extravío", 90, True, "SAIME", "Constancia de Denuncia de Extravío", "Soporte de reporte por pérdida o hurto del documento."),
        ("DOCUMENTO_PROPIEDAD", "Documento de Propiedad Inmueble", None, False, "SAREN", "Documento de Propiedad Protocolizado", "Título de propiedad del inmueble registrado."),
        ("LOGO_MARCA", "Arte Gráfico de Marca", None, False, "SAPI", "Logotipo o Denominación de Marca", "Archivo gráfico de la marca comercial a registrar en SAPI."),
        ("ACTA_CONSTITUTIVA", "Acta Constitutiva Mercantil", None, False, "SAREN", "Acta Constitutiva y Estatutos Sociales", "Documento constitutivo registrado ante Registro Mercantil."),
    ]
    requisitos = {}
    for cod, tr_nom, vig, req_v, ente_siglas, req_nom, desc in recaudos_cfg:
        tr, _ = TipoRecaudo.objects.update_or_create(
            codigo=cod,
            defaults={"nombre": tr_nom, "vigencia_dias": vig, "requiere_vencimiento": req_v},
        )
        req, _ = Requisito.objects.update_or_create(
            nombre=req_nom,
            defaults={
                "tipo_recaudo": tr,
                "institucion_emisora": instituciones.get(ente_siglas),
                "descripcion": desc,
                "formatos_permitidos": "PDF,JPG,PNG",
                "tamano_max_mb": 5,
            },
        )
        requisitos[cod] = req

    return {
        "categorias": categorias,
        "requisitos": requisitos,
        "tipos_cobro": tipos_cobro,
        "canales": canales,
        "vigencias": vigencias,
        "tiempos": tiempos,
        "politicas_edad": politicas_edad,
        "clasificaciones": clasificaciones,
        "tipos_dependencia": tipos_dependencia,
    }
