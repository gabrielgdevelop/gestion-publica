from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Any

from apps.tramites.models import Inmueble
from apps.users.models import Perfil


@dataclass
class ResultadoInteroperabilidad:
    ente_siglas: str
    verificado: bool
    vigente: bool
    codigo_verificacion: str
    mensaje: str
    fecha_emision: date | None = None
    fecha_vencimiento: date | None = None
    datos: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        if self.fecha_emision:
            payload["fecha_emision"] = self.fecha_emision.isoformat()
        if self.fecha_vencimiento:
            payload["fecha_vencimiento"] = self.fecha_vencimiento.isoformat()
        return payload


class BaseAdapter(ABC):
    siglas: str = ""

    @abstractmethod
    def consultar(
        self,
        perfil: Perfil,
        *,
        inmueble: Inmueble | None = None,
        extra: dict[str, Any] | None = None,
    ) -> ResultadoInteroperabilidad:
        raise NotImplementedError
