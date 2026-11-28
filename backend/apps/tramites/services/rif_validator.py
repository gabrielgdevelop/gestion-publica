"""Validador y calculador oficial de RIF venezolano (SENIAT · Algoritmo Módulo 11)."""

import re

VALORES_LETRA = {
    "V": 4,
    "E": 8,
    "J": 12,
    "C": 12,
    "P": 16,
    "G": 20,
}

PESOS_MODULO_11 = [3, 2, 7, 6, 5, 4, 3, 2]
RIF_REGEX = re.compile(r"^([VEJCPG])-?(\d{8})-?(\d)$")


def calcular_digito_verificador(letra: str, numero_8_digitos: str) -> int:
    letra_up = letra.strip().upper()
    if letra_up not in VALORES_LETRA:
        raise ValueError(f"Letra de RIF inválida: {letra}")
    digitos = re.sub(r"\D", "", str(numero_8_digitos)).zfill(8)
    if len(digitos) != 8:
        raise ValueError("El cuerpo del RIF debe contener como máximo 8 dígitos.")
    suma = VALORES_LETRA[letra_up] + sum(int(d) * p for d, p in zip(digitos, PESOS_MODULO_11))
    residuo = suma % 11
    digito = 11 - residuo
    return 0 if digito >= 10 else digito


def calcular_rif(letra: str, numero_documento: str) -> str:
    letra_up = letra.strip().upper()
    cuerpo = re.sub(r"\D", "", str(numero_documento)).zfill(8)
    dv = calcular_digito_verificador(letra_up, cuerpo)
    return f"{letra_up}-{cuerpo}-{dv}"


def validar_rif(rif: str) -> bool:
    if not rif:
        return False
    m = RIF_REGEX.match(rif.strip().upper())
    if not m:
        return False
    letra, cuerpo, dv = m.groups()
    try:
        esperado = calcular_digito_verificador(letra, cuerpo)
    except ValueError:
        return False
    return int(dv) == esperado
