import hashlib
from datetime import date, timedelta
from typing import Any

from apps.interoperabilidad.services.gov_client import InteropUnavailableError, consultar_ente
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
        extra: dict[str, Any] | None = None,
    ) -> ResultadoInteroperabilidad:
        hoy = date.today()
        if perfil.tipo_documento.codigo not in ("V", "E", "P"):
            return ResultadoInteroperabilidad(
                ente_siglas=self.siglas,
                verificado=False,
                vigente=False,
                codigo_verificacion=_codigo_traza("SAIME-NA", perfil.documento_formateado),
                mensaje="SAIME solo certifica documentos de identidad de personas naturales (V, E, P).",
            )

        try:
            res = consultar_ente("SAIME", documento=perfil.documento_formateado)
        except InteropUnavailableError:
            return ResultadoInteroperabilidad(
                ente_siglas=self.siglas,
                verificado=False,
                vigente=False,
                codigo_verificacion=_codigo_traza("SAIME-OFF", perfil.documento_formateado),
                mensaje="SAIME temporalmente fuera de línea; puedes adjuntar tu cédula manualmente.",
            )

        datos = res.get("datos")
        if not res.get("encontrado") or not datos or not datos.get("cedula_vigente"):
            return ResultadoInteroperabilidad(
                ente_siglas=self.siglas,
                verificado=False,
                vigente=False,
                codigo_verificacion=_codigo_traza("SAIME-NO", perfil.documento_formateado),
                mensaje=f"No existe registro civil vigente en SAIME para {perfil.documento_formateado}. Adjunta el recaudo manualmente.",
            )

        return ResultadoInteroperabilidad(
            ente_siglas=self.siglas,
            verificado=True,
            vigente=True,
            codigo_verificacion=_codigo_traza("SAIME", perfil.documento_formateado),
            mensaje="Identidad civil verificada directamente en base de datos federada SAIME.",
            fecha_emision=hoy - timedelta(days=180),
            fecha_vencimiento=hoy + timedelta(days=365 * 8),
            datos=datos,
        )


class SeniatAdapter(BaseAdapter):
    siglas = "SENIAT"

    def consultar(
        self,
        perfil: Perfil,
        *,
        extra: dict[str, Any] | None = None,
    ) -> ResultadoInteroperabilidad:
        hoy = date.today()
        try:
            res = consultar_ente("SENIAT", documento=perfil.documento_formateado)
        except InteropUnavailableError:
            return ResultadoInteroperabilidad(
                ente_siglas=self.siglas,
                verificado=False,
                vigente=False,
                codigo_verificacion=_codigo_traza("SENIAT-OFF", perfil.documento_formateado),
                mensaje="SENIAT temporalmente fuera de línea; adjunta tu comprobante RIF manualmente.",
            )

        datos = res.get("datos")
        if not res.get("encontrado") or not datos or not datos.get("activo"):
            return ResultadoInteroperabilidad(
                ente_siglas=self.siglas,
                verificado=False,
                vigente=False,
                codigo_verificacion=_codigo_traza("SENIAT-NO", perfil.documento_formateado),
                mensaje=f"No se encontró RIF activo en SENIAT para {perfil.documento_formateado}.",
            )

        return ResultadoInteroperabilidad(
            ente_siglas=self.siglas,
            verificado=True,
            vigente=bool(datos.get("solvente_islr", True)),
            codigo_verificacion=_codigo_traza("SENIAT", perfil.documento_formateado),
            mensaje=f"RIF {datos.get('rif')} y solvencia fiscal validados en base de datos federada SENIAT.",
            fecha_emision=hoy - timedelta(days=30),
            fecha_vencimiento=hoy + timedelta(days=335),
            datos=datos,
        )


class SarenAdapter(BaseAdapter):
    siglas = "SAREN"

    def consultar(
        self,
        perfil: Perfil,
        *,
        extra: dict[str, Any] | None = None,
    ) -> ResultadoInteroperabilidad:
        hoy = date.today()
        try:
            res = consultar_ente("SAREN", documento=perfil.documento_formateado)
        except InteropUnavailableError:
            return ResultadoInteroperabilidad(
                ente_siglas=self.siglas,
                verificado=False,
                vigente=False,
                codigo_verificacion=_codigo_traza("SAREN-OFF", perfil.documento_formateado),
                mensaje="SAREN temporalmente fuera de línea; adjunta tu documento registral manualmente.",
            )

        datos = res.get("datos")
        if not res.get("encontrado") or not datos:
            return ResultadoInteroperabilidad(
                ente_siglas=self.siglas,
                verificado=False,
                vigente=False,
                codigo_verificacion=_codigo_traza("SAREN-NO", perfil.documento_formateado),
                mensaje=f"No se encontraron antecedentes registrales en SAREN para {perfil.documento_formateado}.",
            )

        return ResultadoInteroperabilidad(
            ente_siglas=self.siglas,
            verificado=True,
            vigente=True,
            codigo_verificacion=_codigo_traza("SAREN", perfil.documento_formateado),
            mensaje="Antecedente registral confirmado en base de datos federada SAREN.",
            fecha_emision=hoy - timedelta(days=60),
            fecha_vencimiento=hoy + timedelta(days=120),
            datos=datos,
        )
