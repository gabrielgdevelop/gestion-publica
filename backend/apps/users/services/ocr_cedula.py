"""Pipeline local de verificación OCR de Cédula Venezolana (OpenCV + Tesseract SPA).

100% hermetic & local: cero llamadas a APIs externas o servicios en la nube.
"""

import re
import cv2
import numpy as np
import pytesseract

CEDULA_REGEX = re.compile(r"(?:[VE]\s*[-.:]?\s*)?(\d{1,2}[.,]?\d{3}[.,]?\d{3})")


def analizar_imagen_cedula(imagen_bytes: bytes, documento_esperado: str) -> dict:
    """Extrae el número de cédula con OpenCV + Tesseract y lo compara con el documento declarado."""
    esperado_digits = re.sub(r"\D", "", str(documento_esperado or ""))
    if not imagen_bytes or len(imagen_bytes) < 100:
        return {
            "verificado": False,
            "confianza": 0.0,
            "documento_detectado": "",
            "texto_extraido": "",
            "motivo": "Archivo de imagen vacío o corrupto.",
        }

    arr = np.frombuffer(imagen_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return {
            "verificado": False,
            "confianza": 0.0,
            "documento_detectado": "",
            "texto_extraido": "",
            "motivo": "No se pudo decodificar la imagen suministrada.",
        }

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    # Escalado suave si la imagen es pequeña para mejorar lectura de Tesseract
    h, w = gray.shape
    if w < 600:
        scale = 600.0 / max(w, 1)
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    try:
        texto = pytesseract.image_to_string(thresh, lang="spa", config="--psm 6")
    except Exception:
        texto = pytesseract.image_to_string(thresh, config="--psm 6")

    coincidencias = []
    for match in CEDULA_REGEX.finditer(texto):
        digits = re.sub(r"\D", "", match.group(1))
        if 6 <= len(digits) <= 9:
            coincidencias.append(digits)

    if esperado_digits and esperado_digits in coincidencias:
        return {
            "verificado": True,
            "confianza": 0.96,
            "documento_detectado": esperado_digits,
            "texto_extraido": texto.strip()[:300],
            "motivo": "Coincidencia exacta de número de cédula verificada localmente.",
        }

    # Búsqueda tolerante sobre dígitos limpios del texto completo
    all_digits = re.sub(r"\D", "", texto)
    if esperado_digits and esperado_digits in all_digits:
        return {
            "verificado": True,
            "confianza": 0.90,
            "documento_detectado": esperado_digits,
            "texto_extraido": texto.strip()[:300],
            "motivo": "Número de cédula detectado en imagen.",
        }

    return {
        "verificado": False,
        "confianza": 0.25 if coincidencias else 0.0,
        "documento_detectado": coincidencias[0] if coincidencias else "",
        "texto_extraido": texto.strip()[:300],
        "motivo": "El número extraído no coincide con el documento declarado.",
    }
