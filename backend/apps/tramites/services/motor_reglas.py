from typing import Any
from apps.tramites.models import TipoTramite


def evaluar_requisitos_aplicables(tramite: TipoTramite, respuestas: dict[str, str]) -> list[dict[str, Any]]:
    requisitos_filtrados: list[dict[str, Any]] = []

    for tr in tramite.tramite_requisitos.all():
        aplica = True
        if tr.opcion_activadora_id:
            clave_regla = tr.opcion_activadora.regla.clave
            valor_esperado = tr.opcion_activadora.valor
            aplica = respuestas.get(clave_regla) == valor_esperado

        if aplica:
            req = tr.requisito
            requisitos_filtrados.append({
                "id": str(req.id),
                "nombre": req.nombre,
                "descripcion": req.descripcion,
                "institucion_emisora": req.institucion_emisora.siglas if req.institucion_emisora else None,
            })

    return requisitos_filtrados