from .categoria import CategoriaTramite
from .estado import EstadoDocumento, EstadoSolicitud
from .expediente import (
    CitaTaquilla,
    DocumentoSolicitud,
    HistorialEstadosSolicitud,
    SolicitudTramite,
)
# from .inmueble import Inmueble  # [FASE 2] Comentado temporalmente en modelo base SAIME/SAREN/SENIAT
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
    "SolicitudTramite",
    "DocumentoSolicitud",
    "HistorialEstadosSolicitud",
    "CitaTaquilla",
]
