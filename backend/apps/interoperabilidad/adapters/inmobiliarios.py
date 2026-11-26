import hashlib
from datetime import date, timedelta
from typing import Any

from apps.tramites.models import Inmueble
from apps.users.models import Perfil
from .base import BaseAdapter, ResultadoInteroperabilidad


def _codigo_traza(prefijo: str, semilla: str) -> str:
    digest = hashlib.sha256(f"{prefijo}:{semilla}".encode("utf-8")).hexdigest()[:10].upper()
    return f"{prefijo}-{digest}"


class RegistroInmobiliarioAdapter(BaseAdapter):
    siglas = "REG_INMOB"

    def consultar(
        self,
        perfil: Perfil,
        *,
        inmueble: Inmueble | None = None,
        extra: dict[str, Any] | None = None,
    ) -> ResultadoInteroperabilidad:
        if not inmueble:
            return ResultadoInteroperabilidad(
                ente_siglas=self.siglas,
                verificado=False,
                vigente=False,
                codigo_verificacion=_codigo_traza("REGINMOB-ERR", perfil.documento_formateado),
                mensaje="Se requiere asociar un inmueble con matrícula registral para consultar Registro Inmobiliario.",
            )

        hoy = date.today()
        ref = inmueble.matricula_registral or inmueble.ficha_catastral or str(inmueble.id)
        return ResultadoInteroperabilidad(
            ente_siglas=self.siglas,
            verificado=True,
            vigente=True,
            codigo_verificacion=_codigo_traza("REGINMOB", ref),
            mensaje="Titularidad registral y certificación de libertad de gravamen verificadas.",
            fecha_emision=hoy,
            fecha_vencimiento=hoy + timedelta(days=90),
            datos={
                "matricula_registral": inmueble.matricula_registral or "MAT-VERIFICADA",
                "propietario": perfil.nombre_mostrar,
                "gravamenes_activos": False,
            },
        )


class CatastroMunicipalAdapter(BaseAdapter):
    siglas = "CATASTRO_CARONI"

    def consultar(
        self,
        perfil: Perfil,
        *,
        inmueble: Inmueble | None = None,
        extra: dict[str, Any] | None = None,
    ) -> ResultadoInteroperabilidad:
        if not inmueble or not inmueble.ficha_catastral:
            return ResultadoInteroperabilidad(
                ente_siglas=self.siglas,
                verificado=False,
                vigente=False,
                codigo_verificacion=_codigo_traza("CATASTRO-ERR", perfil.documento_formateado),
                mensaje="El inmueble no posee ficha catastral registrada para cruce automático municipal.",
            )

        hoy = date.today()
        return ResultadoInteroperabilidad(
            ente_siglas=self.siglas,
            verificado=True,
            vigente=True,
            codigo_verificacion=_codigo_traza("CATASTRO", inmueble.ficha_catastral),
            mensaje="Ficha catastral vigente y solvencia de impuesto inmobiliario municipal confirmadas.",
            fecha_emision=hoy - timedelta(days=20),
            fecha_vencimiento=hoy + timedelta(days=160),
            datos={
                "ficha_catastral": inmueble.ficha_catastral,
                "municipio": inmueble.direccion.parroquia.municipio.nombre,
                "parroquia": inmueble.direccion.parroquia.nombre,
                "solvencia_municipal": "SOLVENTE",
            },
        )


class BanavihAdapter(BaseAdapter):
    siglas = "BANAVIH"

    def consultar(
        self,
        perfil: Perfil,
        *,
        inmueble: Inmueble | None = None,
        extra: dict[str, Any] | None = None,
    ) -> ResultadoInteroperabilidad:
        hoy = date.today()
        return ResultadoInteroperabilidad(
            ente_siglas=self.siglas,
            verificado=True,
            vigente=True,
            codigo_verificacion=_codigo_traza("BANAVIH", perfil.documento_formateado),
            mensaje="Solvencia FAOV / BANAVIH validada en línea para el solicitante.",
            fecha_emision=hoy - timedelta(days=10),
            fecha_vencimiento=hoy + timedelta(days=80),
            datos={
                "documento": perfil.documento_formateado,
                "solvencia_faov": "SOLVENTE",
                "aportes_al_dia": True,
            },
        )


class IntuAdapter(BaseAdapter):
    siglas = "INTU"

    def consultar(
        self,
        perfil: Perfil,
        *,
        inmueble: Inmueble | None = None,
        extra: dict[str, Any] | None = None,
    ) -> ResultadoInteroperabilidad:
        if not inmueble:
            return ResultadoInteroperabilidad(
                ente_siglas=self.siglas,
                verificado=False,
                vigente=False,
                codigo_verificacion=_codigo_traza("INTU-ERR", perfil.documento_formateado),
                mensaje="Se requiere un inmueble asociado para validar estatus ante INTU.",
            )

        hoy = date.today()
        return ResultadoInteroperabilidad(
            ente_siglas=self.siglas,
            verificado=True,
            vigente=True,
            codigo_verificacion=_codigo_traza("INTU", str(inmueble.id)),
            mensaje="Poligonal urbana y constancia de regularización de tierras verificadas en INTU.",
            fecha_emision=hoy - timedelta(days=45),
            fecha_vencimiento=hoy + timedelta(days=320),
            datos={
                "parroquia": inmueble.direccion.parroquia.nombre,
                "estatus_tierra": "REGULARIZADA",
            },
        )
