from apps.instituciones.models import Institucion
from apps.tramites.models import (
    CampoRecaudo,
    CategoriaTramite,
    EstadoDocumento,
    EstadoSolicitud,
    Requisito,
    TipoRecaudo,
)


def seed_estados() -> None:
    estados_sol = [
        (1, "BORRADOR", "Borrador", "slate", False),
        (2, "EN_REVISION_DOCS", "En revisión documental", "amber", False),
        (3, "OBSERVADA", "Observada (requiere corrección)", "rose", False),
        (4, "PREVALIDADA_QR", "Pre-validada con QR", "emerald", False),
        (5, "CITA_AGENDADA", "Cita agendada en sede", "blue", False),
        (6, "EN_TAQUILLA", "En atención de taquilla", "indigo", False),
        (7, "APROBADA", "Aprobada", "teal", False),
        (8, "RECHAZADA", "Rechazada", "red", True),
        (9, "FINALIZADA", "Finalizada / Entregada", "green", True),
    ]
    for orden, codigo, nombre, color, es_final in estados_sol:
        EstadoSolicitud.objects.update_or_create(
            codigo=codigo,
            defaults={
                "nombre": nombre,
                "color_ui": color,
                "es_estado_final": es_final,
                "orden": orden,
            },
        )

    estados_doc = [
        ("PENDIENTE", "Pendiente por consignar"),
        ("CARGADO", "Cargado por solicitante"),
        ("EXONERADO_INTEROPERABILIDAD", "Validado automáticamente por el ente"),
        ("EN_REVISION", "En revisión técnica"),
        ("APROBADO", "Aprobado por funcionario"),
        ("RECHAZADO", "Rechazado (requiere reemplazo)"),
        ("VENCIDO", "Documento vencido"),
    ]
    for codigo, nombre in estados_doc:
        EstadoDocumento.objects.update_or_create(codigo=codigo, defaults={"nombre": nombre})


def seed_categorias() -> dict[str, CategoriaTramite]:
    cats = [
        ("Identidad", "identidad", "id-card"),
        ("Tributario", "tributario", "receipt"),
        ("Registros", "registros", "file-signature"),
    ]
    resultado: dict[str, CategoriaTramite] = {}
    for nombre, slug, icono in cats:
        obj, _ = CategoriaTramite.objects.update_or_create(
            slug=slug,
            defaults={"nombre": nombre, "icono": icono},
        )
        resultado[slug] = obj
    return resultado


def seed_recaudos_y_requisitos(instituciones: dict[str, Institucion]) -> dict[str, Requisito]:
    tipos_rec_def = [
        ("IDENTIDAD", "Documento de Identidad", 3650, False),
        ("SOLVENCIA_FISCAL", "Solvencia o Registro Fiscal", 365, True),
        ("DOCUMENTO_LEGAL", "Documento Legal / Académico", 180, False),
        ("REGISTRO_MERCANTIL", "Documento Registral / Mercantil", None, False),
        ("PAGO_ARANCEL", "Comprobante de Pago de Arancel", 60, True),
    ]
    tipos_rec: dict[str, TipoRecaudo] = {}
    for cod, nom, vig, req_v in tipos_rec_def:
        obj, _ = TipoRecaudo.objects.update_or_create(
            codigo=cod,
            defaults={"nombre": nom, "vigencia_dias": vig, "requiere_vencimiento": req_v},
        )
        tipos_rec[cod] = obj

    campos_def = [
        ("DOCUMENTO_LEGAL", "institucion_emisora_doc", "Universidad / Ente Emisor", CampoRecaudo.TipoDato.TEXTO, False, 1),
        ("DOCUMENTO_LEGAL", "tomo", "Número de Tomo", CampoRecaudo.TipoDato.CODIGO, False, 2),
        ("DOCUMENTO_LEGAL", "folio", "Número de Folio", CampoRecaudo.TipoDato.CODIGO, False, 3),
        ("REGISTRO_MERCANTIL", "registro_mercantil", "Registro Mercantil", CampoRecaudo.TipoDato.TEXTO, False, 1),
        ("REGISTRO_MERCANTIL", "numero_expediente_mercantil", "Número de Expediente Mercantil", CampoRecaudo.TipoDato.CODIGO, False, 2),
        ("SOLVENCIA_FISCAL", "ejercicio_fiscal", "Ejercicio Fiscal (Año)", CampoRecaudo.TipoDato.NUMERO, False, 1),
        ("SOLVENCIA_FISCAL", "numero_planilla", "Número de Planilla SENIAT", CampoRecaudo.TipoDato.CODIGO, False, 2),
    ]
    for tipo_cod, clave, etiq, tdato, req_campo, orden in campos_def:
        CampoRecaudo.objects.update_or_create(
            tipo_recaudo=tipos_rec[tipo_cod],
            clave=clave,
            defaults={"etiqueta": etiq, "tipo_dato": tdato, "requerido": req_campo, "orden": orden},
        )

    reqs_def = [
        ("CEDULA_SAIME", "Verificación de Cédula de Identidad", "Validación directa de identidad y biometría ante SAIME.", "IDENTIDAD", "SAIME", "PDF,JPG,PNG", 5),
        ("PARTIDA_NACIMIENTO", "Partida de Nacimiento Certificada", "Requerida en casos de menor de edad o corrección de filiación.", "DOCUMENTO_LEGAL", None, "PDF,JPG,PNG", 5),
        ("DENUNCIA_EXTRAVIO", "Constancia de Denuncia por Extravío o Robo", "Emitida por órgano receptor de denuncias.", "DOCUMENTO_LEGAL", None, "PDF,JPG,PNG", 5),
        ("COMPROBANTE_ARANCEL", "Comprobante de Pago de Arancel / Tasa", "Recibo bancario o planilla electrónica cancelada.", "PAGO_ARANCEL", None, "PDF,JPG,PNG", 5),
        ("RIF_SENIAT", "Registro de Información Fiscal (RIF) y Estatus ISLR", "Validación automática de RIF activo ante SENIAT.", "SOLVENCIA_FISCAL", "SENIAT", "PDF", 5),
        ("DECLARACION_ISLR", "Última Declaración Definitiva de ISLR", "Planilla de declaración y certificado electrónico.", "SOLVENCIA_FISCAL", None, "PDF", 5),
        ("ACTA_CONSTITUTIVA", "Acta Constitutiva y Estatutos Sociales", "Documento mercantil visado por abogado o registrado.", "REGISTRO_MERCANTIL", None, "PDF", 5),
        ("RESERVA_NOMBRE", "Planilla de Reserva de Denominación Mercantil", "Aprobada previamente ante el Registro Mercantil.", "REGISTRO_MERCANTIL", None, "PDF", 5),
        ("BALANCE_APERTURA", "Balance de Apertura Visado por Contador Público", "Inventario de aportes de capital social.", "DOCUMENTO_LEGAL", None, "PDF", 5),
        ("VERIFICACION_SAREN", "Antecedente Registral SAREN", "Consulta automática de estatus registral ante SAREN.", "REGISTRO_MERCANTIL", "SAREN", "PDF", 5),
        ("TITULO_UNIVERSITARIO", "Título Universitario Original Digitalizado", "Pergamino escaneado por ambas caras en alta resolución.", "DOCUMENTO_LEGAL", None, "PDF,JPG,PNG", 5),
        ("NOTAS_CERTIFICADAS", "Fondo Negro y Notas Certificadas", "Avaladas por la secretaría universitaria.", "DOCUMENTO_LEGAL", None, "PDF", 5),
    ]
    requisitos: dict[str, Requisito] = {}
    for clave, nombre, desc, tipo_cod, emisora_siglas, formatos, max_mb in reqs_def:
        obj, _ = Requisito.objects.update_or_create(
            nombre=nombre,
            defaults={
                "tipo_recaudo": tipos_rec[tipo_cod],
                "institucion_emisora": instituciones[emisora_siglas] if emisora_siglas else None,
                "descripcion": desc,
                "formatos_permitidos": formatos,
                "tamano_max_mb": max_mb,
            },
        )
        requisitos[clave] = obj
    return requisitos
