import hashlib
import os
from django.core.files.uploadedfile import UploadedFile
from rest_framework.exceptions import ValidationError

FORMATOS_PERMITIDOS: dict[str, bytes] = {
    ".pdf": b"%PDF",
    ".jpg": b"\xff\xd8\xff",
    ".jpeg": b"\xff\xd8\xff",
    ".png": b"\x89PNG\r\n\x1a\n",
}
MAX_TAMANO_MB_DEFAULT = 5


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
    for chunk in archivo.chunks():
        hasher.update(chunk)
    archivo.seek(0)
    return hasher.hexdigest()
