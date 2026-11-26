from typing import Any
from apps.tramites.models import TipoTramite


def _opcion_aplica(opcion_activadora, respuestas: dict[str, str]) -> bool:
    if not opcion_activadora:
        return True
    clave_regla = opcion_activadora.regla.clave
    valor_esperado = opcion_activadora.valor
    return str(respuestas.get(clave_regla, "")).strip() == valor_esperado


def obtener_requisitos_modelo_aplicables(
    tramite: TipoTramite,
    respuestas: dict[str, str],
) -> list[tuple[Any, bool]]:
    """Devuelve lista única de (Requisito, es_obligatorio) aplicables según respuestas."""
    vistos: dict[str, tuple[Any, bool]] = {}
    for tr in tramite.tramite_requisitos.select_related(
        "requisito__tipo_recaudo",
        "requisito__institucion_emisora",
        "opcion_activadora__regla",
    ).all():
        if _opcion_aplica(tr.opcion_activadora, respuestas):
            req_id = str(tr.requisito_id)
            if req_id not in vistos:
                vistos[req_id] = (tr.requisito, tr.es_obligatorio)
            else:
                req_existente, oblig_existente = vistos[req_id]
                vistos[req_id] = (req_existente, oblig_existente or tr.es_obligatorio)
    return list(vistos.values())


def evaluar_aranceles_aplicables(
    tramite: TipoTramite,
    respuestas: dict[str, str],
) -> list[dict[str, Any]]:
    aranceles: list[dict[str, Any]] = []
    for concepto in tramite.conceptos_pago.select_related("opcion_activadora__regla").all():
        if _opcion_aplica(concepto.opcion_activadora, respuestas):
            aranceles.append(
                {
                    "id": str(concepto.id),
                    "codigo": concepto.codigo,
                    "nombre": concepto.nombre,
                    "monto": str(concepto.monto),
                    "moneda": concepto.moneda,
                    "es_exoneracion": concepto.es_exoneracion,
                }
            )
    return aranceles


def evaluar_caso_tramite(
    tramite: TipoTramite,
    respuestas: dict[str, str],
) -> dict[str, Any]:
    requisitos_filtrados: list[dict[str, Any]] = []
    for req, es_obligatorio in obtener_requisitos_modelo_aplicables(tramite, respuestas):
        emisora = req.institucion_emisora
        requisitos_filtrados.append(
            {
                "id": str(req.id),
                "nombre": req.nombre,
                "descripcion": req.descripcion,
                "tipo_recaudo": req.tipo_recaudo.nombre,
                "vigencia_dias": req.tipo_recaudo.vigencia_dias,
                "formatos_permitidos": req.formatos_permitidos,
                "tamano_max_mb": req.tamano_max_mb,
                "es_obligatorio": es_obligatorio,
                "institucion_emisora": emisora.siglas if emisora else None,
                "interoperable": bool(emisora and emisora.soporta_interoperabilidad),
            }
        )

    aranceles = evaluar_aranceles_aplicables(tramite, respuestas)
    return {
        "tramite_slug": tramite.slug,
        "version": tramite.version,
        "requiere_inmueble": tramite.requiere_inmueble,
        "requiere_cita": tramite.requiere_cita,
        "requisitos": requisitos_filtrados,
        "conceptos_pago": aranceles,
    }
