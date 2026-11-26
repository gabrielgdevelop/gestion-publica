from .base import BaseAdapter
from .inmobiliarios import (
    BanavihAdapter,
    CatastroMunicipalAdapter,
    IntuAdapter,
    RegistroInmobiliarioAdapter,
)
from .nacionales import MppsAdapter, SaimeAdapter, SarenAdapter, SeniatAdapter

_ADAPTADORES: dict[str, BaseAdapter] = {
    "SAIME": SaimeAdapter(),
    "SENIAT": SeniatAdapter(),
    "SAREN": SarenAdapter(),
    "MPPS": MppsAdapter(),
    "REG_INMOB": RegistroInmobiliarioAdapter(),
    "CATASTRO_CARONI": CatastroMunicipalAdapter(),
    "CATASTRO_MUNICIPAL": CatastroMunicipalAdapter(),
    "BANAVIH": BanavihAdapter(),
    "INTU": IntuAdapter(),
}


def obtener_adaptador(siglas: str) -> BaseAdapter | None:
    return _ADAPTADORES.get(siglas.strip().upper())


def listar_entes_soportados() -> list[str]:
    return sorted(_ADAPTADORES.keys())
