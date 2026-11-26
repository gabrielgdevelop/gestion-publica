from .institucion import CategoriaTramite, Institucion
from .tramite import TipoTramite
from .regla import OpcionRegla, ReglaCondicional
from .requisito import Requisito, TramiteRequisito
from .comprobante import ComprobantePrevalidacion, DocumentoPrevalidado

__all__ = [
    "Institucion",
    "CategoriaTramite",
    "TipoTramite",
    "ReglaCondicional",
    "OpcionRegla",
    "Requisito",
    "TramiteRequisito",
    "ComprobantePrevalidacion",
    "DocumentoPrevalidado",
]