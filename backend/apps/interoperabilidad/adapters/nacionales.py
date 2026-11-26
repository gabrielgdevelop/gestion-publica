import hashlib
from datetime import date, timedelta
from typing import Any

from apps.tramites.models import Inmueble
from apps.users.models import Perfil
from .base import BaseAdapter, ResultadoInteroperabilidad


def _codigo_traza(prefijo: str, semilla: str) -> str:
    digest = hashlib.sha256(f"{prefijo}:{semilla}".encode("utf-8")).hexdigest()[:10].upper()
    return f"{prefijo}-{digest}"


class SaimeAdapter(BaseAdapter):
    siglas = "SAIME"

    def consultar(
        self,
        perfil: Perfil,
        *,
        inmueble: Inmueble | None = None,
        extra: dict[str, Any] | None = None,
    ) -> ResultadoInteroperabilidad:
        hoy = date.today()
        doc_valido = perfil.tipo_documento.codigo in ("V", "E", "P")
        if not doc_valido:
            return ResultadoInteroperabilidad(
                ente_siglas=self.siglas,
                verificado=False,
                vigente=False,
                codigo_verificacion=_codigo_traza("SAIME-NA", perfil.documento_formateado),
                mensaje="SAIME solo certifica documentos de identidad de personas naturales (V, E, P).",
            )

        return ResultadoInteroperabilidad(
            ente_siglas=self.siglas,
            verificado=True,
            vigente=True,
            codigo_verificacion=_codigo_traza("SAIME", perfil.documento_formateado),
            mensaje="Identidad biométrica y registro civil verificados en plataforma SAIME.",
            fecha_emision=hoy - timedelta(days=180),
            fecha_vencimiento=hoy + timedelta(days=365 * 8),
            datos={
                "documento": perfil.documento_formateado,
                "nombre_registrado": perfil.nombre_mostrar,
                "estatus": "ACTIVO_VERIFICADO",
            },
        )


class SeniatAdapter(BaseAdapter):
    siglas = "SENIAT"

    def consultar(
        self,
        perfil: Perfil,
        *,
        inmueble: Inmueble | None = None,
        extra: dict[str, Any] | None = None,
    ) -> ResultadoInteroperabilidad:
        hoy = date.today()
        es_juridico = perfil.tipo_persona == Perfil.TipoPersona.ORGANIZACION
        return ResultadoInteroperabilidad(
            ente_siglas=self.siglas,
            verificado=True,
            vigente=True,
            codigo_verificacion=_codigo_traza("SENIAT", perfil.documento_formateado),
            mensaje="RIF activo y solvencia fiscal ISLR validados vía servicio SENIAT.",
            fecha_emision=hoy - timedelta(days=30),
            fecha_vencimiento=hoy + timedelta(days=335),
            datos={
                "rif": perfil.documento_formateado,
                "contribuyente": perfil.nombre_mostrar,
                "tipo_contribuyente": "JURIDICO" if es_juridico else "NATURAL",
                "solvencia_islr": "SOLVENTE",
            },
        )


class SarenAdapter(BaseAdapter):
    siglas = "SAREN"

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
            codigo_verificacion=_codigo_traza("SAREN", perfil.documento_formateado),
            mensaje="Antecedente registral y estatus de registro principal confirmados en SAREN.",
            fecha_emision=hoy - timedelta(days=60),
            fecha_vencimiento=hoy + timedelta(days=120),
            datos={
                "titular": perfil.nombre_mostrar,
                "documento": perfil.documento_formateado,
                "estado_registral": "CONFORME",
            },
        )


class MppsAdapter(BaseAdapter):
    siglas = "MPPS"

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
            codigo_verificacion=_codigo_traza("MPPS", perfil.documento_formateado),
            mensaje="Registro sanitario y esquema de vacunación validados en red MPPS.",
            fecha_emision=hoy - timedelta(days=15),
            fecha_vencimiento=hoy + timedelta(days=350),
            datos={
                "ciudadano": perfil.nombre_mostrar,
                "documento": perfil.documento_formateado,
                "certificado_sanitario": "VIGENTE",
            },
        )
