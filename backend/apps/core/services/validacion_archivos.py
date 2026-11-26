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
MAX_TAMANO_BYTES = 5 * 1024 * 1024  # 5 MB


def validar_y_hashear_archivo(archivo: UploadedFile) -> str:
    if archivo.size > MAX_TAMANO_BYTES:
        raise ValidationError({"detail": "El archivo supera el límite máximo permitido de 5 MB."})

    ext = os.path.splitext(archivo.name)[1].lower()
    firma_esperada = FORMATOS_PERMITIDOS.get(ext)
    if not firma_esperada:
        raise ValidationError({"detail": "Formato inválido. Solo se permite PDF, JPG o PNG."})

    cabecera = archivo.read(16)
    archivo.seek(0)
    if not cabecera.startswith(firma_esperada):
        raise ValidationError({"detail": "La firma binaria del archivo no coincide con su extensión."})

    hasher = hashlib.sha256()
    for chunk in archivo.chunks():
        hasher.update(chunk)
    archivo.seek(0)
    return hasher.hexdigest()