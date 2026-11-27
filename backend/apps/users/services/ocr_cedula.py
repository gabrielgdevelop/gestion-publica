"""Pipeline local multipase de verificación OCR de Cédula Venezolana (Pillow EXIF + OpenCV + Tesseract).

100% hermetic & local: cero llamadas a APIs externas o servicios en la nube.
Soporta corrección automática de orientación EXIF, respaldo por rotaciones (90°/270°/180°),
normalización de resolución (1200-1600px), CLAHE, umbral adaptativo, extracción de canal rojo
(para limpiar la trama tricolor SAIME) y recorte ROI superior derecho.
"""

import io
import re
import cv2
import numpy as np
import pytesseract
from PIL import Image, ImageOps

CEDULA_REGEX = re.compile(
    r"(?:[VE]\s*[-.:]?\s*)?(\d{1,2}[\s.,-]?\d{3}[\s.,-]?\d{3})"
)
DIGIT_TOKEN_REGEX = re.compile(r"[0-9OoDdQqIil|!ZzSsBbGg]{6,12}")

_OCR_DIGIT_TRANS = str.maketrans({
    "O": "0",
    "o": "0",
    "D": "0",
    "Q": "0",
    "I": "1",
    "l": "1",
    "|": "1",
    "!": "1",
    "Z": "2",
    "z": "2",
    "S": "5",
    "s": "5",
    "B": "8",
    "G": "6",
    "g": "9",
    "q": "9",
})


def _decodificar_con_exif(imagen_bytes: bytes) -> np.ndarray | None:
    """Decodifica respetando la orientación EXIF del teléfono (Pillow -> BGR OpenCV)."""
    try:
        with Image.open(io.BytesIO(imagen_bytes)) as pil_img:
            pil_fixed = ImageOps.exif_transpose(pil_img)
            rgb = np.array(pil_fixed.convert("RGB"))
            return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    except Exception:
        arr = np.frombuffer(imagen_bytes, dtype=np.uint8)
        return cv2.imdecode(arr, cv2.IMREAD_COLOR)


def _normalizar_resolucion(img: np.ndarray, min_lado: int = 1100, max_lado: int = 1600) -> np.ndarray:
    """Escala la imagen al rango óptimo para Tesseract (ni muy pequeña ni 12MP crudos)."""
    h, w = img.shape[:2]
    lado_mayor = max(h, w)
    if lado_mayor == 0:
        return img
    if lado_mayor > max_lado:
        escala = max_lado / float(lado_mayor)
        return cv2.resize(img, None, fx=escala, fy=escala, interpolation=cv2.INTER_AREA)
    if lado_mayor < min_lado:
        escala = min_lado / float(lado_mayor)
        return cv2.resize(img, None, fx=escala, fy=escala, interpolation=cv2.INTER_CUBIC)
    return img


def _aplicar_clahe_y_nitidez(canal_gris: np.ndarray) -> np.ndarray:
    clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
    mejorado = clahe.apply(canal_gris)
    suavizado = cv2.GaussianBlur(mejorado, (0, 0), sigmaX=1.2)
    return cv2.addWeighted(mejorado, 1.5, suavizado, -0.5, 0)


def _ejecutar_tesseract(img_bin: np.ndarray, config: str, usar_spa: bool = True) -> str:
    if usar_spa:
        try:
            return pytesseract.image_to_string(img_bin, lang="spa", config=config) or ""
        except Exception:
            pass
    try:
        return pytesseract.image_to_string(img_bin, config=config) or ""
    except Exception:
        return ""


def _evaluar_texto(texto: str, esperado_digits: str) -> tuple[bool, float, str, list[str]]:
    """Evalúa si el texto OCR contiene la cédula esperada (exacto, dígitos continuos o normalizado)."""
    coincidencias: list[str] = []
    for match in CEDULA_REGEX.finditer(texto):
        digits = re.sub(r"\D", "", match.group(1))
        if 6 <= len(digits) <= 9:
            coincidencias.append(digits)

    if esperado_digits and esperado_digits in coincidencias:
        return True, 0.96, esperado_digits, coincidencias

    all_digits = re.sub(r"\D", "", texto)
    if esperado_digits and esperado_digits in all_digits:
        return True, 0.92, esperado_digits, coincidencias

    # Normalización tolerante de confusiones OCR frecuentes (O->0, I/l->1, S->5, B->8)
    if esperado_digits:
        texto_norm = texto.translate(_OCR_DIGIT_TRANS)
        for match in CEDULA_REGEX.finditer(texto_norm):
            digits = re.sub(r"\D", "", match.group(1))
            if digits == esperado_digits:
                return True, 0.89, esperado_digits, coincidencias or [digits]

        for token in DIGIT_TOKEN_REGEX.findall(texto):
            digits = re.sub(r"\D", "", token.translate(_OCR_DIGIT_TRANS))
            if esperado_digits in digits and len(digits) <= len(esperado_digits) + 2:
                return True, 0.87, esperado_digits, coincidencias or [esperado_digits]

        norm_digits = re.sub(r"\D", "", texto_norm)
        if esperado_digits in norm_digits:
            return True, 0.85, esperado_digits, coincidencias

    return False, 0.0, (coincidencias[0] if coincidencias else ""), coincidencias


def _generar_pases_orientacion(img_bgr: np.ndarray, completo: bool) -> list[tuple[str, np.ndarray, str, bool]]:
    """Genera las variantes de preprocesamiento en orden rápido -> profundo (early-exit)."""
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    clahe_sharp = _aplicar_clahe_y_nitidez(gray)
    _, otsu_gray = cv2.threshold(clahe_sharp, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # Canal rojo (BGR índice 2): atenúa la trama tricolor y tonos cálidos del fondo SAIME
    red_channel = img_bgr[:, :, 2]
    red_clahe = _aplicar_clahe_y_nitidez(red_channel)
    _, otsu_red = cv2.threshold(red_clahe, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    pases: list[tuple[str, np.ndarray, str, bool]] = [
        ("clahe_otsu_psm6", otsu_gray, "--oem 3 --psm 6", True),
        ("clahe_psm11", clahe_sharp, "--oem 3 --psm 11", True),
        (
            "canal_rojo_otsu_whitelist",
            otsu_red,
            "--oem 3 --psm 11 -c tessedit_char_whitelist=0123456789VE.-",
            False,
        ),
    ]

    if not completo:
        pases.append(
            (
                "canal_rojo_psm6_whitelist",
                otsu_red,
                "--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789VE.-",
                False,
            )
        )
        return pases

    # Umbral adaptativo gaussiano para fotos con sombras o reflejos de plastificado
    denoised = cv2.fastNlMeansDenoising(gray, None, h=7, templateWindowSize=7, searchWindowSize=21)
    adapt = cv2.adaptiveThreshold(
        denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 11
    )
    pases.extend([
        ("adaptativo_psm11", adapt, "--oem 3 --psm 11", True),
        (
            "adaptativo_psm6_whitelist",
            adapt,
            "--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789VE.-",
            False,
        ),
    ])

    # Recorte ROI zona superior y superior derecha (ubicación estándar del número en cédula SAIME)
    h, w = img_bgr.shape[:2]
    if h >= 200 and w >= 200:
        roi_sup_der = red_clahe[0 : int(h * 0.55), int(w * 0.30) : w]
        roi_sup_der_2x = cv2.resize(roi_sup_der, None, fx=1.6, fy=1.6, interpolation=cv2.INTER_CUBIC)
        _, roi_otsu = cv2.threshold(roi_sup_der_2x, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        pases.append(
            (
                "roi_superior_der",
                roi_otsu,
                "--oem 3 --psm 11 -c tessedit_char_whitelist=0123456789VE.-",
                False,
            )
        )

        roi_sup = red_clahe[0 : int(h * 0.52), 0:w]
        roi_sup_2x = cv2.resize(roi_sup, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC)
        pases.append(
            (
                "roi_superior_completo",
                roi_sup_2x,
                "--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789VE.-",
                False,
            )
        )

    return pases


def analizar_imagen_cedula(imagen_bytes: bytes, documento_esperado: str) -> dict:
    """Extrae el número de cédula con pipeline multipase local y lo compara con el documento declarado."""
    esperado_digits = re.sub(r"\D", "", str(documento_esperado or ""))
    if not imagen_bytes or len(imagen_bytes) < 100:
        return {
            "verificado": False,
            "confianza": 0.0,
            "documento_detectado": "",
            "texto_extraido": "",
            "motivo": "La foto seleccionada está vacía o dañada. Toma otra fotografía de tu cédula e intenta de nuevo.",
        }

    img_raw = _decodificar_con_exif(imagen_bytes)
    if img_raw is None:
        return {
            "verificado": False,
            "confianza": 0.0,
            "documento_detectado": "",
            "texto_extraido": "",
            "motivo": "No pudimos abrir la imagen seleccionada. Sube una foto en formato JPG, PNG o WebP.",
        }

    img_norm = _normalizar_resolucion(img_raw)
    rotaciones: list[tuple[int, np.ndarray, bool]] = [
        (0, img_norm, True),
        (90, cv2.rotate(img_norm, cv2.ROTATE_90_CLOCKWISE), False),
        (270, cv2.rotate(img_norm, cv2.ROTATE_90_COUNTERCLOCKWISE), False),
        (180, cv2.rotate(img_norm, cv2.ROTATE_180), False),
    ]

    mejor_texto = ""
    mejor_detectado = ""

    for angulo, img_rot, completo in rotaciones:
        for estrategia, imagen_proc, config, usar_spa in _generar_pases_orientacion(
            img_rot, completo=completo
        ):
            texto = _ejecutar_tesseract(imagen_proc, config=config, usar_spa=usar_spa)
            if texto.strip() and len(texto.strip()) > len(mejor_texto):
                mejor_texto = texto.strip()

            ok, confianza, detectado, coincidencias = _evaluar_texto(texto, esperado_digits)
            if detectado and not mejor_detectado:
                mejor_detectado = detectado
            elif coincidencias and not mejor_detectado:
                mejor_detectado = coincidencias[0]

            if ok:
                return {
                    "verificado": True,
                    "confianza": confianza,
                    "documento_detectado": esperado_digits,
                    "texto_extraido": texto.strip()[:300],
                    "rotacion_aplicada": angulo,
                    "estrategia": estrategia,
                    "motivo": "Tu número de cédula fue confirmado correctamente.",
                }

    return {
        "verificado": False,
        "confianza": 0.25 if mejor_detectado else 0.0,
        "documento_detectado": mejor_detectado,
        "texto_extraido": mejor_texto[:300],
        "motivo": "El número extraído no coincide con el documento declarado.",
    }
