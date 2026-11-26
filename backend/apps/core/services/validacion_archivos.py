import hashlib
import os
import re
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


def sanitizar_nombre_archivo(nombre: str) -> str:
    base = os.path.basename(nombre or "documento")
    limpio = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    limpio = limpio.lstrip(".") or "documento"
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
) -> str:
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

    hasher = hashlib.sha256()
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

    return hasher.hexdigest()


def verificar_integridad_archivo_disco(file_field, sha256_esperado: str) -> bool:
    if not file_field or not sha256_esperado:
        return False
    hasher = hashlib.sha256()
    with file_field.open("rb") as fh:
        for chunk in iter(lambda: fh.read(8192), b""):
            hasher.update(chunk)
    return hasher.hexdigest() == sha256_esperado
