from apps.tramites.models import (
    CategoriaTramite,
    EstadoDocumento,
    EstadoSolicitud,
    Requisito,
    TipoRecaudo,
)


def seed_recaudos_y_estados(instituciones: dict) -> dict:
    # 1. Estados de Solicitud (v2 + compatibilidad flujo asistente ciudadano)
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

    return {"categorias": categorias, "requisitos": requisitos}
