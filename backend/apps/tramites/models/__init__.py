from .categoria import CategoriaTramite
from .estado import EstadoDocumento, EstadoSolicitud
from .expediente import (
    CitaTaquilla,
    DocumentoSolicitud,
    HistorialEstadosSolicitud,
    SolicitudTramite,
    ValorCampoDocumento,
)
# from .inmueble import Inmueble  # [FASE 2] Comentado temporalmente en modelo base SAIME/SAREN/SENIAT
from .recaudo import CampoRecaudo, Requisito, TipoRecaudo
from .regla import ConceptoPago, OpcionRegla, ReglaCondicional, TramiteRequisito
from .tramite import TipoTramite
from .verificacion import VerificacionRegistro

__all__ = [
    "CategoriaTramite",
    "TipoRecaudo",
    "CampoRecaudo",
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
    "ValorCampoDocumento",
    "HistorialEstadosSolicitud",
    "CitaTaquilla",
    "VerificacionRegistro",
]
