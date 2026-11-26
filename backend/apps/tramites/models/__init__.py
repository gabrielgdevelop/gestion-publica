from .categoria import CategoriaTramite
from .estado import EstadoDocumento, EstadoSolicitud
from .expediente import (
    CitaTaquilla,
    DocumentoSolicitud,
    HistorialEstadosSolicitud,
    SolicitudTramite,
)
from .inmueble import Inmueble
from .recaudo import Requisito, TipoRecaudo
from .regla import ConceptoPago, OpcionRegla, ReglaCondicional, TramiteRequisito
from .tramite import TipoTramite

__all__ = [
    "CategoriaTramite",
    "TipoRecaudo",
    "Requisito",
    "TipoTramite",
    "ReglaCondicional",
    "OpcionRegla",
    "TramiteRequisito",
    "ConceptoPago",
    "EstadoSolicitud",
    "EstadoDocumento",
    "Inmueble",
    "SolicitudTramite",
    "DocumentoSolicitud",
    "HistorialEstadosSolicitud",
    "CitaTaquilla",
]
