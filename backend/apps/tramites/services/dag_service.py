"""Motor de Grafo Acíclico Dirigido (DAG) con detección de ciclos DFS 3-colores."""

from collections import defaultdict
from django.core.exceptions import ValidationError
from apps.core.mensajes import obtener_mensaje
from apps.tramites.models import (
    ActivoJuridicoBoveda,
    DependenciaTramiteDAG,
    SolicitudTramite,
    TipoDependencia,
    TipoTramite,
)

WHITE, GRAY, BLACK = 0, 1, 2


def detectar_ciclo_dag(aristas: list[tuple[int, int]]) -> bool:
    """DFS 3-colores (WHITE=0, GRAY=1, BLACK=2). Retorna True si existe al menos un ciclo."""
    grafo: dict[int, list[int]] = defaultdict(list)
    nodos: set[int] = set()
    for u, v in aristas:
        grafo[u].append(v)
        nodos.add(u)
        nodos.add(v)

    color: dict[int, int] = {n: WHITE for n in nodos}

    def dfs(u: int) -> bool:
        color[u] = GRAY
        for v in grafo[u]:
            if color[v] == GRAY:
                return True
            if color[v] == WHITE and dfs(v):
                return True
        color[u] = BLACK
        return False

    for nodo in list(nodos):
        if color[nodo] == WHITE:
            if dfs(nodo):
                return True
    return False


def crear_arista_dag_segura(
    *,
    tramite_origen: TipoTramite,
    tramite_prerrequisito: TipoTramite,
    tipo_dependencia: str = DependenciaTramiteDAG.TipoDependencia.OBLIGATORIO,
    descripcion: str = "",
) -> DependenciaTramiteDAG:
    """Valida que la nueva arista no introduzca ciclos (incluyendo autociclos) antes de persistir."""
    if tramite_origen.id == tramite_prerrequisito.id:
        raise ValidationError(obtener_mensaje("ERR_CICLO_DAG_DETECTADO"))

    aristas_actuales = list(
        DependenciaTramiteDAG.objects.filter(activo=True).values_list(
            "tramite_origen_id", "tramite_prerrequisito_id"
        )
    )
    aristas_propuestas = aristas_actuales + [(tramite_origen.id, tramite_prerrequisito.id)]
    if detectar_ciclo_dag(aristas_propuestas):
        raise ValidationError(obtener_mensaje("ERR_CICLO_DAG_DETECTADO"))

    tipo_dep_obj, _ = TipoDependencia.objects.get_or_create(
        codigo=tipo_dependencia, defaults={"nombre": tipo_dependencia}
    )

    arista, _ = DependenciaTramiteDAG.objects.update_or_create(
        tramite_origen=tramite_origen,
        tramite_prerrequisito=tramite_prerrequisito,
        defaults={
            "tipo_dependencia": tipo_dep_obj,
            "descripcion": descripcion,
            "activo": True,
        },
    )
    return arista


def evaluar_prerrequisitos_dag(perfil, tramite: TipoTramite, datos_federados: dict | None = None) -> list[dict]:
    """Evalúa los prerrequisitos DAG directos del trámite para el perfil ciudadano."""
    datos_federados = datos_federados or {}
    aristas = DependenciaTramiteDAG.objects.select_related(
        "tramite_prerrequisito__institucion",
        "tipo_dependencia",
    ).filter(tramite_origen=tramite, activo=True)

    aprobados_slugs: set[str] = set()
    boveda_codigos: set[str] = set()
    if perfil:
        aprobados_slugs = set(
            SolicitudTramite.objects.filter(
                solicitante_perfil=perfil,
                estado_actual__codigo__in=[
                    "APROBADO",
                    "APROBADA",
                    "FINALIZADO",
                    "FINALIZADA",
                    "PREVALIDADO_QR",
                    "PREVALIDADA_QR",
                ],
            ).values_list("tipo_tramite__slug", flat=True)
        )
        boveda_codigos = set(
            ActivoJuridicoBoveda.objects.filter(
                perfil=perfil,
                vigente=True,
            ).values_list("tipo_recaudo__codigo", flat=True)
        )

    resultado = []
    for arista in aristas:
        pre = arista.tramite_prerrequisito
        cumplido = pre.slug in aprobados_slugs

        if not cumplido and pre.slug == "renovacion-cedula-identidad":
            saime_data = datos_federados.get("SAIME") or {}
            if (
                saime_data.get("cedula_vigente")
                or "CEDULA_IDENTIDAD" in boveda_codigos
                or (perfil and getattr(perfil, "identidad_verificada_ocr", False))
            ):
                cumplido = True
        elif not cumplido and pre.slug == "partida-nacimiento-certificada-saren":
            if "PARTIDA_NACIMIENTO" in boveda_codigos:
                cumplido = True
        elif not cumplido and pre.slug == "inscripcion-rif-primera-vez":
            seniat_data = datos_federados.get("SENIAT") or {}
            if (
                seniat_data.get("rif")
                or "RIF_VIGENTE" in boveda_codigos
                or (perfil and perfil.rif)
            ):
                cumplido = True

        resultado.append(
            {
                "tramite_slug": pre.slug,
                "tramite_titulo": pre.titulo,
                "institucion": pre.institucion.siglas,
                "tipo_dependencia": arista.tipo_dependencia.codigo,
                "descripcion": arista.descripcion,
                "cumplido": cumplido,
            }
        )
    return resultado
