from .base import BaseAdapter
from .nacionales import SaimeAdapter, SarenAdapter, SeniatAdapter

# Modelo Base: SAIME, SAREN y SENIAT activos.
# [FASE 2] Adaptadores inmobiliarios comentados temporalmente hasta definir nomenclatura oficial.
_ADAPTADORES: dict[str, BaseAdapter] = {
    "SAIME": SaimeAdapter(),
    "SENIAT": SeniatAdapter(),
    "SAREN": SarenAdapter(),
}


def obtener_adaptador(siglas: str) -> BaseAdapter | None:
    return _ADAPTADORES.get(siglas.strip().upper())


def listar_entes_soportados() -> list[str]:
    return sorted(_ADAPTADORES.keys())
