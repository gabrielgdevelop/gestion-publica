import secrets
from datetime import date
from typing import Any

from apps.core.services.validacion_archivos import calcular_sello_hmac_sha3
from apps.instituciones.models import Institucion
from apps.tramites.models import (
    DocumentoSolicitud,
    ResultadoVerificacion,
    SolicitudTramite,
    TipoVerificacion,
    VerificacionRegistro,
)
from apps.users.models import Perfil


def registrar_verificacion(
    *,
    solicitud: SolicitudTramite,
    tipo_verificacion: str,
    resultado: str,
    documento: DocumentoSolicitud | None = None,
    institucion_verificadora: Institucion | None = None,
    verificado_por_perfil: Perfil | None = None,
    codigo_verificacion: str | None = None,
    observacion: str = "",
    evidencia: dict[str, Any] | None = None,
    vigente_hasta: date | None = None,
) -> VerificacionRegistro:
    codigo = codigo_verificacion or f"VER-{secrets.token_hex(5).upper()}"
    contexto = f"verif:{solicitud.id}:{tipo_verificacion}:{resultado}"
    sello = calcular_sello_hmac_sha3(contexto, codigo)

    tipo_obj, _ = TipoVerificacion.objects.get_or_create(
        codigo=tipo_verificacion, defaults={"nombre": tipo_verificacion}
    )
    res_obj, _ = ResultadoVerificacion.objects.get_or_create(
        codigo=resultado, defaults={"nombre": resultado}
    )

    return VerificacionRegistro.objects.create(
        solicitud=solicitud,
        documento=documento,
        tipo_verificacion=tipo_obj,
        resultado=res_obj,
        institucion_verificadora=institucion_verificadora,
        verificado_por_perfil=verificado_por_perfil,
        codigo_verificacion=codigo,
        sello_hmac=sello,
        observacion=observacion,
        evidencia=evidencia or {},
        vigente_hasta=vigente_hasta,
    )
