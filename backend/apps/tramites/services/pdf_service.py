"""Generación de comprobante PDF oficial con código QR escaneable y sello HMAC-SHA256."""

from io import BytesIO
from urllib.parse import urlparse
from django.conf import settings
from django.utils import timezone
import qrcode
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from apps.tramites.models import SolicitudTramite
from apps.tramites.services.qr_service import firmar_qr_hmac


def resolver_base_url_frontend(origin_param: str | None = None, referer: str | None = None) -> str:
    """Resuelve de forma segura el origen público (http/https) para enlazar el QR escaneable."""
    for candidato in (origin_param, referer):
        raw = (candidato or "").strip()
        if not raw:
            continue
        parsed = urlparse(raw)
        if parsed.scheme in ("http", "https") and parsed.netloc:
            return f"{parsed.scheme}://{parsed.netloc}".rstrip("/")
    return getattr(settings, "FRONTEND_BASE_URL", "http://localhost:3000").rstrip("/")


def generar_qr_png_bytes(url_verificacion: str) -> bytes:
    """Genera un código QR real ISO/IEC 18004 (ECC-M, zona muda 4 módulos, negro puro sobre blanco)."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(url_verificacion)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    buf = BytesIO()
    qr_img.save(buf, format="PNG")
    return buf.getvalue()


def _truncar(texto: str, max_len: int) -> str:
    texto = (texto or "").strip()
    if len(texto) <= max_len:
        return texto
    return texto[: max_len - 1] + "…"


def generar_comprobante_pdf_bytes(
    solicitud: SolicitudTramite,
    mostrar_datos_completos: bool = False,
    base_url: str | None = None,
) -> bytes:
    """Construye un comprobante institucional oficial en PDF (carta) con QR real y sello HMAC."""
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    sello = solicitud.qr_sello_hmac or firmar_qr_hmac(
        solicitud.codigo_expediente,
        solicitud.qr_token_hash,
        solicitud.estado_actual.codigo,
    )
    frontend_url = resolver_base_url_frontend(base_url)
    identificador_qr = solicitud.qr_token_hash or solicitud.codigo_expediente
    url_verificacion = f"{frontend_url}/verificar/{identificador_qr}"

    # 1. Banda tricolor institucional superior (3px)
    c.setFillColor(colors.HexColor("#FACC15"))
    c.rect(0, height - 6, width / 3, 6, stroke=0, fill=1)
    c.setFillColor(colors.HexColor("#1D4ED8"))
    c.rect(width / 3, height - 6, width / 3, 6, stroke=0, fill=1)
    c.setFillColor(colors.HexColor("#DC2626"))
    c.rect((2 * width) / 3, height - 6, width / 3, 6, stroke=0, fill=1)

    # 2. Encabezado institucional
    c.setFillColor(colors.HexColor("#0F294A"))
    c.rect(0, height - 92, width, 86, stroke=0, fill=1)

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(0.65 * inch, height - 34, "REPÚBLICA BOLIVARIANA DE VENEZUELA · TRÁMITESVE")
    c.setFont("Helvetica", 8.5)
    c.setFillColor(colors.HexColor("#CBD5E1"))
    c.drawString(
        0.65 * inch,
        height - 50,
        "Ventanilla Única Digital de Interoperabilidad Estatal",
    )
    c.setFont("Helvetica-Bold", 12)
    c.setFillColor(colors.white)
    c.drawString(0.65 * inch, height - 72, "COMPROBANTE OFICIAL DE EXPEDIENTE DIGITAL")

    # Badge de expediente en esquina derecha del header (ancho suficiente para códigos TVE largos)
    c.setFillColor(colors.HexColor("#1E3A5F"))
    c.roundRect(width - 3.05 * inch, height - 76, 2.45 * inch, 44, 6, stroke=0, fill=1)
    c.setFillColor(colors.HexColor("#93C5FD"))
    c.setFont("Helvetica-Bold", 7)
    c.drawString(width - 2.93 * inch, height - 46, "CÓDIGO DE EXPEDIENTE")
    c.setFillColor(colors.white)
    c.setFont("Courier-Bold", 8.2)
    c.drawString(width - 2.93 * inch, height - 62, _truncar(solicitud.codigo_expediente, 34))

    # 3. Bloque principal de datos + QR real a la derecha
    y = height - 122
    c.setFillColor(colors.HexColor("#0F294A"))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(0.65 * inch, y, "1. Datos del Expediente y Titular")

    y -= 10
    c.setStrokeColor(colors.HexColor("#E2E8F0"))
    c.setLineWidth(0.8)
    c.line(0.65 * inch, y, width - 0.65 * inch, y)

    perfil = solicitud.solicitante_perfil
    if mostrar_datos_completos:
        titular_str = perfil.nombre_mostrar
        doc_str = perfil.documento_formateado
    else:
        n = (perfil.nombres or "C")[:1]
        a = (perfil.apellidos or "V")[:1]
        titular_str = f"{n}*** {a}***"
        doc_str = f"{perfil.tipo_documento.codigo}-****{str(perfil.numero_documento)[-3:]}"

    campos = [
        ("Institución emisora:", solicitud.tipo_tramite.institucion.nombre),
        ("Trámite:", solicitud.tipo_tramite.titulo),
        ("Versión del trámite:", solicitud.version_tramite),
        ("Estado actual:", solicitud.estado_actual.nombre),
        ("Titular:", titular_str),
        ("Documento de identidad:", doc_str),
        ("Fecha de inicio:", solicitud.creado_en.strftime("%d/%m/%Y %H:%M")),
    ]
    if solicitud.numero_registro_ente:
        campos.append(("Registro ente federado:", solicitud.numero_registro_ente))
    if solicitud.prioridad_adulto_mayor:
        campos.append(("Atención prioritaria:", "Adulto Mayor (Ley de Protección Activa)"))

    # Generar QR escaneable ISO/IEC 18004 (negro puro sobre blanco, zona muda 4 módulos)
    qr_buf = BytesIO(generar_qr_png_bytes(url_verificacion))
    qr_buf.seek(0)

    qr_size = 1.65 * inch
    qr_x = width - 0.65 * inch - qr_size
    qr_y = y - qr_size - 12

    # Marco del QR
    c.setFillColor(colors.HexColor("#F8FAFC"))
    c.setStrokeColor(colors.HexColor("#CBD5E1"))
    c.roundRect(qr_x - 8, qr_y - 24, qr_size + 16, qr_size + 32, 8, stroke=1, fill=1)
    c.drawImage(ImageReader(qr_buf), qr_x, qr_y, width=qr_size, height=qr_size)
    c.setFillColor(colors.HexColor("#334155"))
    c.setFont("Helvetica-Bold", 7)
    c.drawCentredString(qr_x + qr_size / 2, qr_y - 12, "Escanea para verificar en línea")

    # Imprimir campos a la izquierda del QR
    y_field = y - 20
    for etiqueta, valor in campos:
        c.setFillColor(colors.HexColor("#64748B"))
        c.setFont("Helvetica-Bold", 8.5)
        c.drawString(0.65 * inch, y_field, etiqueta)
        c.setFillColor(colors.HexColor("#0F294A"))
        c.setFont("Helvetica", 9)
        c.drawString(2.15 * inch, y_field, _truncar(str(valor), 48))
        y_field -= 18

    # 4. Cita presencial (si existe)
    y = min(y_field, qr_y - 38) - 10
    cita = getattr(solicitud, "cita_taquilla", None)
    if cita:
        c.setFillColor(colors.HexColor("#EFF6FF"))
        c.setStrokeColor(colors.HexColor("#BFDBFE"))
        c.roundRect(0.65 * inch, y - 48, width - 1.3 * inch, 52, 6, stroke=1, fill=1)
        c.setFillColor(colors.HexColor("#1D4ED8"))
        c.setFont("Helvetica-Bold", 9.5)
        c.drawString(0.82 * inch, y - 14, "Cita Presencial en Taquilla Agendada")
        c.setFillColor(colors.HexColor("#0F294A"))
        c.setFont("Helvetica", 8.5)
        sede_nombre = cita.sede.nombre if cita.sede else "Sede institucional"
        horario_txt = cita.bloque_horario.etiqueta if cita.bloque_horario_id else ""
        c.drawString(
            0.82 * inch,
            y - 30,
            f"Sede: {_truncar(sede_nombre, 58)}   |   Fecha: {cita.fecha}   |   Horario: {horario_txt}",
        )
        y -= 68

    # 5. Carpeta digital de recaudos y hashes SHA-256
    c.setFillColor(colors.HexColor("#0F294A"))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(0.65 * inch, y, "2. Recaudos Consignados y Verificación Criptográfica (SHA-256)")
    y -= 10
    c.setStrokeColor(colors.HexColor("#E2E8F0"))
    c.line(0.65 * inch, y, width - 0.65 * inch, y)
    y -= 16

    # Encabezado de tabla
    c.setFillColor(colors.HexColor("#F1F5F9"))
    c.rect(0.65 * inch, y - 4, width - 1.3 * inch, 18, stroke=0, fill=1)
    c.setFillColor(colors.HexColor("#334155"))
    c.setFont("Helvetica-Bold", 8)
    c.drawString(0.75 * inch, y + 1, "RECAUDO")
    c.drawString(3.85 * inch, y + 1, "ESTADO")
    c.drawString(5.45 * inch, y + 1, "HUELLA SHA-256")
    y -= 18

    documentos = list(
        solicitud.documentos.select_related("requisito", "estado", "version_vigente").order_by("id")[:12]
    )
    if not documentos:
        c.setFillColor(colors.HexColor("#64748B"))
        c.setFont("Helvetica-Oblique", 8.5)
        c.drawString(0.75 * inch, y, "Sin recaudos físicos pendientes — trámite validado por interoperabilidad.")
        y -= 18
    else:
        for doc in documentos:
            if y < 1.75 * inch:
                break
            c.setFillColor(colors.HexColor("#0F294A"))
            c.setFont("Helvetica", 8.2)
            c.drawString(0.75 * inch, y, _truncar(doc.requisito.nombre, 48))
            c.setFillColor(colors.HexColor("#1D4ED8"))
            c.setFont("Helvetica-Bold", 7.8)
            c.drawString(3.85 * inch, y, _truncar(doc.estado.nombre, 24))
            c.setFillColor(colors.HexColor("#475569"))
            c.setFont("Courier", 7.5)
            huella = (doc.sha256_hash[:22] + "…") if doc.sha256_hash else "Validado con ente emisor"
            c.drawString(5.45 * inch, y, huella)
            c.setStrokeColor(colors.HexColor("#F1F5F9"))
            c.line(0.65 * inch, y - 5, width - 0.65 * inch, y - 5)
            y -= 18

    # 6. Sello criptográfico HMAC-SHA256 y pie de página
    footer_y = 1.25 * inch
    c.setFillColor(colors.HexColor("#F8FAFC"))
    c.setStrokeColor(colors.HexColor("#CBD5E1"))
    c.roundRect(0.65 * inch, footer_y - 36, width - 1.3 * inch, 56, 6, stroke=1, fill=1)

    c.setFillColor(colors.HexColor("#0F294A"))
    c.setFont("Helvetica-Bold", 8)
    c.drawString(0.8 * inch, footer_y + 6, "SELLO CRIPTOGRÁFICO DE INTEGRIDAD (HMAC-SHA256)")
    c.setFillColor(colors.HexColor("#334155"))
    c.setFont("Courier", 7.5)
    c.drawString(0.8 * inch, footer_y - 8, sello)
    c.setFillColor(colors.HexColor("#64748B"))
    c.setFont("Helvetica", 7.2)
    c.drawString(
        0.8 * inch,
        footer_y - 24,
        f"Verificación pública: {url_verificacion}   |   Generado: {timezone.now().strftime('%d/%m/%Y %H:%M UTC')}",
    )

    c.setFillColor(colors.HexColor("#94A3B8"))
    c.setFont("Helvetica", 7)
    c.drawCentredString(
        width / 2,
        0.48 * inch,
        "Documento electrónico emitido por TrámitesVE (Plataforma Unificada de Interoperabilidad Estatal). Válido previa verificación QR.",
    )

    c.showPage()
    c.save()
    return buffer.getvalue()
