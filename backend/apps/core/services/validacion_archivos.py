import hashlib
import hmac
import os
import re
from django.conf import settings
from django.core.files.uploadedfile import UploadedFile
from rest_framework.exceptions import ValidationError

FORMATOS_PERMITIDOS: dict[str, bytes] = {
    ".pdf": b"%PDF",
    ".jpg": b"\xff\xd8\xff",
    ".jpeg": b"\xff\xd8\xff",
    ".png": b"\x89PNG\r\n\x1a\n",
}
PATRONES_PDF_PELIGROSOS: tuple[bytes, ...] = (
    b"/JavaScript",
    b"/JS ",
    b"/Launch",
    b"/EmbeddedFile",
)
MAX_TAMANO_MB_DEFAULT = 5


def _clave_firma_documental() -> bytes:
    clave = os.getenv("DOCUMENT_HMAC_KEY") or f"tramitesve-doc-hmac::{settings.SECRET_KEY}"
    return clave.encode("utf-8")


def calcular_sello_hmac_sha3(contexto: str, digest_hex: str) -> str:
    """Genera un sello autenticado HMAC-SHA3-256 (64 chars hex) no falsificable sin la clave del servidor."""
    mensaje = f"{contexto}:{digest_hex}".encode("utf-8")
    return hmac.new(_clave_firma_documental(), mensaje, hashlib.sha3_256).hexdigest()


def verificar_sello_hmac_sha3(contexto: str, digest_hex: str, sello_esperado: str) -> bool:
    if not sello_esperado:
        return False
    calculado = calcular_sello_hmac_sha3(contexto, digest_hex)
    return hmac.compare_digest(calculado, sello_esperado)


def sanitizar_nombre_archivo(nombre: str) -> str:
    normalizado = (nombre or "documento").replace("\\", "/")
    base = os.path.basename(normalizado)
    limpio = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    limpio = re.sub(r"\.{2,}", ".", limpio).lstrip(".") or "documento"
    return limpio[:180]


def _normalizar_extensiones(formatos_permitidos: str | None) -> dict[str, bytes]:
    if not formatos_permitidos:
        return FORMATOS_PERMITIDOS

    permitidas: dict[str, bytes] = {}
    for token in formatos_permitidos.split(","):
        ext = token.strip().lower()
        if not ext:
            continue
        if not ext.startswith("."):
            ext = f".{ext}"
        if ext in FORMATOS_PERMITIDOS:
            permitidas[ext] = FORMATOS_PERMITIDOS[ext]
        if ext == ".jpg":
            permitidas[".jpeg"] = FORMATOS_PERMITIDOS[".jpeg"]
    return permitidas or FORMATOS_PERMITIDOS


def validar_y_hashear_archivo(
    archivo: UploadedFile,
    *,
    formatos_permitidos: str | None = None,
    tamano_max_mb: int = MAX_TAMANO_MB_DEFAULT,
    contexto_firma: str | None = None,
) -> tuple[str, str]:
    """Valida firma binaria, bloquea payloads activos en PDF y devuelve (blake2b_256_hex, sello_hmac_sha3)."""
    if archivo.size <= 0:
        raise ValidationError({"detail": "El archivo está vacío."})

    max_bytes = tamano_max_mb * 1024 * 1024
    if archivo.size > max_bytes:
        raise ValidationError(
            {"detail": f"El archivo supera el límite máximo permitido de {tamano_max_mb} MB."}
        )

    mapa_formatos = _normalizar_extensiones(formatos_permitidos)
    ext = os.path.splitext(archivo.name)[1].lower()
    firma_esperada = mapa_formatos.get(ext)
    if not firma_esperada:
        etiquetas = ", ".join(sorted({k.lstrip(".").upper() for k in mapa_formatos}))
        raise ValidationError({"detail": f"Formato inválido. Solo se permite: {etiquetas}."})

    cabecera = archivo.read(16)
    archivo.seek(0)
    if not cabecera.startswith(firma_esperada):
        raise ValidationError({"detail": "La firma binaria del archivo no coincide con su extensión."})

    # BLAKE2b-256 (32 bytes = 64 hex): más rápido que SHA-256, inmune a length-extension y ultra compacto.
    hasher = hashlib.blake2b(digest_size=32, person=b"TramitesVE-Doc")
    contenido_muestra = bytearray()
    for chunk in archivo.chunks():
        hasher.update(chunk)
        if ext == ".pdf" and len(contenido_muestra) < 1024 * 1024:
            contenido_muestra.extend(chunk)
    archivo.seek(0)

    if ext == ".pdf":
        for patron in PATRONES_PDF_PELIGROSOS:
            if patron in contenido_muestra:
                raise ValidationError(
                    {
                        "detail": (
                            "El PDF contiene scripts o acciones activas no permitidas por política de seguridad."
                        )
                    }
                )

    digest_hex = hasher.hexdigest()
    sello_hmac = calcular_sello_hmac_sha3(contexto_firma or "doc", digest_hex)
    return digest_hex, sello_hmac


def verificar_integridad_archivo_disco(
    file_field,
    digest_esperado: str,
    *,
    contexto_firma: str | None = None,
    sello_hmac_esperado: str | None = None,
) -> bool:
    if not file_field or not digest_esperado:
        return False

    hasher = hashlib.blake2b(digest_size=32, person=b"TramitesVE-Doc")
    with file_field.open("rb") as fh:
        for chunk in iter(lambda: fh.read(8192), b""):
            hasher.update(chunk)

    digest_real = hasher.hexdigest()
    if not hmac.compare_digest(digest_real, digest_esperado):
        return False

    if sello_hmac_esperado and contexto_firma:
        return verificar_sello_hmac_sha3(contexto_firma, digest_real, sello_hmac_esperado)

    return True
