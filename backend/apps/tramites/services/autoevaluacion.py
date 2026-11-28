"""Motor de Reglas Condicionales y Regulatorias de Venezuela 2026 (RF-BE-04 y RF-BE-05)."""

from decimal import Decimal, ROUND_HALF_UP
from django.utils import timezone
from apps.core.mensajes import obtener_mensaje
from apps.core.models import ConfiguracionTasaBCV
from apps.interoperabilidad.services.gov_client import InteropUnavailableError, consultar_ente
from apps.tramites.models import ActivoJuridicoBoveda, TipoTramite
from apps.tramites.services.dag_service import evaluar_prerrequisitos_dag
from apps.tramites.services.rif_validator import calcular_rif


def obtener_tasa_bcv_activa() -> Decimal:
    tasa = ConfiguracionTasaBCV.objects.filter(activa=True).order_by("-vigente_desde").first()
    return tasa.tasa_bs if tasa else Decimal("924.3500")


def _convertir_usd_a_bs(monto_usd: Decimal, tasa_bcv: Decimal) -> Decimal:
    return (monto_usd * tasa_bcv).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def autoevaluar_tramite(
    *,
    tramite: TipoTramite,
    respuestas: dict,
    perfil=None,
) -> tuple[int, dict]:
    """Evalúa capacidad legal por edad, prioridad adulto mayor, reglas SAIME/SENIAT/INTT, DAG y Bóveda.

    Retorna `(http_status, payload_dict)`.
    """
    tasa_bcv = obtener_tasa_bcv_activa()
    alertas: list[dict] = []
    bloqueado = False
    motivo_bloqueo: dict | None = None
    datos_federados: dict = {}
    doc_formateado = perfil.documento_formateado if perfil else ""

    # 1. Consulta federada SAIME / SENIAT (tolerante a caos)
    if doc_formateado:
        for ente in ("SAIME", "SENIAT"):
            try:
                res = consultar_ente(ente, documento=doc_formateado)
                if res.get("encontrado") and res.get("datos"):
                    datos_federados[ente] = res["datos"]
            except InteropUnavailableError:
                pass

    # 2. Capacidad legal por edad + Prioridad Adulto Mayor (F >= 55, M >= 60)
    edad = perfil.edad if perfil else None
    es_adulto_mayor = perfil.es_adulto_mayor if perfil else False
    requiere_autorizacion_notariada = False

    if es_adulto_mayor:
        alertas.append(obtener_mensaje("MSG_ADULTO_MAYOR_PRIORIDAD"))

    if edad is not None:
        if tramite.requiere_mayoria_edad and edad < 18:
            bloqueado = True
            motivo_bloqueo = obtener_mensaje(
                "MSG_MENOR_BLOQUEO",
                edad_actual=edad,
                edad_requerida=18,
            )
            return 403, {
                "elegible": False,
                "bloqueado": True,
                "motivo_bloqueo": motivo_bloqueo,
                "rango_edad_legal": perfil.rango_edad_legal,
                "prioridad_adulto_mayor": es_adulto_mayor,
            }

        if edad < tramite.edad_minima:
            bloqueado = True
            motivo_bloqueo = obtener_mensaje(
                "MSG_MENOR_BLOQUEO",
                edad_actual=edad,
                edad_requerida=tramite.edad_minima,
            )
            return 403, {
                "elegible": False,
                "bloqueado": True,
                "motivo_bloqueo": motivo_bloqueo,
                "rango_edad_legal": perfil.rango_edad_legal,
                "prioridad_adulto_mayor": es_adulto_mayor,
            }

        # Caso especial INTT Licencia Juvenil (16-17 años)
        if 16 <= edad <= 17 and tramite.permite_autorizacion_notariada:
            requiere_autorizacion_notariada = True
            alertas.append(
                {
                    "codigo": "INFO_LICENCIA_JUVENIL",
                    "titulo": "Licencia Juvenil 3er Grado habilitada (16–17 años)",
                    "mensaje": "Por ser adolescente entre 16 y 17 años debes adjuntar Autorización Notariada de tus padres o representantes legales.",
                }
            )

    # 3. Regla SENIAT: Inscripción RIF primera vez -> HTTP 409 si ya tiene RIF
    if tramite.slug == "inscripcion-rif-primera-vez" and perfil:
        seniat_data = datos_federados.get("SENIAT") or {}
        if seniat_data.get("rif") or perfil.rif:
            rif_existente = seniat_data.get("rif") or perfil.rif
            return 409, {
                "elegible": False,
                "bloqueado": True,
                "rif_existente": rif_existente,
                **obtener_mensaje("MSG_SENIAT_RIF_EXISTE", rif_existente=rif_existente),
            }
        # Elegible para gestión ante el SENIAT (el ente oficial asigna el RIF al aprobar)
        alertas.append(
            {
                "codigo": "INFO_RIF_MODULO_11",
                "titulo": "Elegible para inscripción de RIF ante el SENIAT",
                "mensaje": "No se detectó un RIF previo asociado a tu cédula. Al aprobarse tu solicitud, el SENIAT asignará y emitirá tu comprobante oficial.",
            }
        )

    # 4. Regla SAIME Pasaporte: si tiene pasaporte extraviado sin anular -> bloquear con redirección
    if tramite.slug == "emision-pasaporte-ordinario":
        saime_data = datos_federados.get("SAIME") or {}
        if saime_data.get("pasaporte_extraviado_sin_anular"):
            return 409, {
                "elegible": False,
                "bloqueado": True,
                "pasaporte_serial": saime_data.get("pasaporte_serial", ""),
                **obtener_mensaje("MSG_PASAPORTE_ANULACION_PREVIA"),
            }

    # 5. Cálculo dinámico de recaudos y aranceles BCV
    requisitos_eval = []
    activos_boveda = {}
    activos_vencidos_boveda = set()
    hoy_eval = timezone.localdate()
    if perfil:
        for act in ActivoJuridicoBoveda.objects.filter(perfil=perfil, vigente=True).select_related("tipo_recaudo"):
            if act.fecha_vencimiento and act.fecha_vencimiento < hoy_eval:
                activos_vencidos_boveda.add(act.tipo_recaudo_id)
            else:
                activos_boveda[act.tipo_recaudo_id] = act

    for tr_req in tramite.tramite_requisitos.select_related("requisito__tipo_recaudo", "opcion_activadora__regla").all():
        opt = tr_req.opcion_activadora
        if opt is None or respuestas.get(opt.regla.clave) == opt.valor:
            activo = activos_boveda.get(tr_req.requisito.tipo_recaudo_id)
            requisitos_eval.append(
                {
                    "requisito_id": tr_req.requisito_id,
                    "nombre": tr_req.requisito.nombre,
                    "tipo_recaudo": tr_req.requisito.tipo_recaudo.codigo,
                    "es_obligatorio": tr_req.es_obligatorio,
                    "formatos_permitidos": tr_req.requisito.formatos_permitidos,
                    "tamano_max_mb": tr_req.requisito.tamano_max_mb,
                    "disponible_en_boveda": activo is not None,
                    "boveda_vencido": tr_req.requisito.tipo_recaudo_id in activos_vencidos_boveda,
                    "boveda_documento_uuid": str(activo.documento_uuid) if activo else None,
                }
            )

    if requiere_autorizacion_notariada:
        requisitos_eval.append(
            {
                "requisito_id": None,
                "nombre": "Autorización Notariada de Representantes Legales",
                "tipo_recaudo": "AUTORIZACION_NOTARIADA",
                "es_obligatorio": True,
                "formatos_permitidos": "PDF,JPG,PNG",
                "tamano_max_mb": 5,
                "disponible_en_boveda": False,
                "boveda_documento_uuid": None,
            }
        )

    # Tarifas exactas SAIME Pasaporte 2026 (Ordinario: $108/$162/$216; Habilitado 48h: $290/$310/$350)
    aranceles = []
    total_usd = Decimal("0.00")
    vigencia_pasaporte_anios: int | None = None
    if tramite.slug == "emision-pasaporte-ordinario":
        rango = respuestas.get("rango_edad")
        if not rango and edad is not None:
            rango = "0_2" if edad <= 2 else ("3_17" if edad <= 17 else "18_mas")
        rango = rango or "18_mas"
        modalidad = respuestas.get("modalidad", "ordinaria")
        tarifas = {
            ("0_2", "ordinaria"): Decimal("108.00"),
            ("3_17", "ordinaria"): Decimal("162.00"),
            ("18_mas", "ordinaria"): Decimal("216.00"),
            ("0_2", "habilitada_48h"): Decimal("290.00"),
            ("3_17", "habilitada_48h"): Decimal("310.00"),
            ("18_mas", "habilitada_48h"): Decimal("350.00"),
        }
        monto = tarifas.get((rango, modalidad), Decimal("216.00"))
        total_usd = monto
        # Vigencia legal SAIME: 5 años para menores de 12 años; 10 años para 12+ años
        vigencia_pasaporte_anios = 5 if (rango == "0_2" or (edad is not None and edad < 12)) else 10
        if modalidad == "habilitada_48h":
            alertas.append(
                {
                    "codigo": "INFO_PASAPORTE_48H_CSB",
                    "titulo": "Retiro exclusivo en sede principal (Habilitado 48h)",
                    "mensaje": (
                        "La modalidad Pasaporte Habilitado 48h se emite y retira exclusivamente "
                        "en la Sede Principal del SAIME (Centro Simón Bolívar, Caracas)."
                    ),
                }
            )
        aranceles.append(
            {
                "codigo": f"PAS_{rango.upper()}_{modalidad.upper()}",
                "nombre": f"Arancel Pasaporte SAIME ({rango.replace('_', '-')} años · {modalidad.replace('_', ' ')})",
                "monto_usd": str(monto),
                "monto_bs": str(_convertir_usd_a_bs(monto, tasa_bcv)),
                "es_exoneracion": False,
            }
        )
    else:
        for cp in tramite.conceptos_pago.select_related("opcion_activadora__regla").all():
            opt = cp.opcion_activadora
            if opt is None or respuestas.get(opt.regla.clave) == opt.valor:
                monto_usd = Decimal("0.00") if cp.es_exoneracion else cp.monto
                total_usd += monto_usd
                aranceles.append(
                    {
                        "codigo": cp.codigo,
                        "nombre": cp.nombre,
                        "monto_usd": str(monto_usd),
                        "monto_bs": str(_convertir_usd_a_bs(monto_usd, tasa_bcv)),
                        "es_exoneracion": cp.es_exoneracion,
                    }
                )

    prerrequisitos_dag = evaluar_prerrequisitos_dag(perfil, tramite, datos_federados)

    if perfil is not None:
        faltantes = [
            p
            for p in prerrequisitos_dag
            if p["tipo_dependencia"] == "OBLIGATORIO" and not p["cumplido"]
        ]
        if faltantes:
            primero = faltantes[0]
            detalle = (
                f"No puedes continuar con «{tramite.titulo}» porque aún no cuentas con "
                f"«{primero['tramite_titulo']}» ({primero['institucion']}) aprobado o resguardado en tu Bóveda Digital."
            )
            if primero.get("descripcion"):
                detalle = f"{detalle} {primero['descripcion']}"
            return 409, {
                "elegible": False,
                "bloqueado": True,
                "codigo": "MSG_PRERREQUISITO_DAG_FALTANTE",
                "titulo": f"Requisito previo obligatorio: {primero['tramite_titulo']}",
                "mensaje": detalle,
                "accion_sugerida": primero["tramite_slug"],
                "prerrequisitos_dag": prerrequisitos_dag,
                "motivo_bloqueo": {
                    "codigo": "MSG_PRERREQUISITO_DAG_FALTANTE",
                    "titulo": f"Falta documento previo: {primero['tramite_titulo']}",
                    "mensaje": detalle,
                },
            }

    return 200, {
        "elegible": not bloqueado,
        "bloqueado": bloqueado,
        "motivo_bloqueo": motivo_bloqueo,
        "tramite_slug": tramite.slug,
        "institucion": tramite.institucion.siglas,
        "tipo_cobro": tramite.tipo_cobro.codigo,
        "prioridad_adulto_mayor": es_adulto_mayor,
        "rango_edad_legal": perfil.rango_edad_legal if perfil else "18+",
        "tasa_bcv_oficial": str(tasa_bcv),
        "total_usd": str(total_usd),
        "total_bs": str(_convertir_usd_a_bs(total_usd, tasa_bcv)),
        "requisitos": requisitos_eval,
        "aranceles": aranceles,
        "vigencia_pasaporte_anios": vigencia_pasaporte_anios,
        "prerrequisitos_dag": prerrequisitos_dag,
        "alertas": alertas,
    }


def diagnosticar_recuperacion(*, tipo_documento_perdido: str, codigo_dea: str = "", documento: str = "") -> dict:
    """Flujo de Recuperación de Documentos Perdidos + Consulta MPPE por Código DEA."""
    tipo = (tipo_documento_perdido or "").strip().lower()

    if tipo in ("titulo_bachiller", "notas", "titulo_educacion", "mppe"):
        dea = codigo_dea.strip().upper()
        if not dea:
            return {
                "tipo": "mppe_cdce",
                "encontrado": False,
                "mensaje": "Indica el Código DEA del plantel educativo para consultar su custodia.",
            }
        try:
            res = consultar_ente("MPPE_CDCE", codigo_dea=dea)
        except InteropUnavailableError:
            return obtener_mensaje("MSG_INTEROP_TIMEOUT")

        plantel = res.get("datos")
        if not plantel:
            return {
                "tipo": "mppe_cdce",
                "encontrado": False,
                "codigo_dea": dea,
                "mensaje": "No se encontró el Código DEA indicado en el registro nacional MPPE.",
            }

        if plantel.get("estatus") == "CERRADO":
            return {
                "tipo": "mppe_cdce",
                "encontrado": True,
                "estatus_plantel": "CERRADO",
                "plantel": plantel,
                "costo_usd": "0.00",
                "tipo_cobro": "GRATUITO",
                "enrutamiento": plantel.get("zona_educativa_custodia"),
                **obtener_mensaje("MSG_MPPE_PLANTEL_CERRADO"),
            }

        return {
            "tipo": "mppe_cdce",
            "encontrado": True,
            "estatus_plantel": "ACTIVO",
            "plantel": plantel,
            "costo_usd": "0.00",
            "tipo_cobro": "GRATUITO",
            "enrutamiento": plantel.get("nombre_plantel"),
            "accion_sugerida": "copia-certificada-titulo-cdce",
            "mensaje": f"El plantel {plantel.get('nombre_plantel')} está ACTIVO. Puedes solicitar tu copia certificada directamente.",
        }

    rutas = {
        "cedula": {
            "accion_sugerida": "renovacion-cedula-identidad",
            "costo_usd": "0.00",
            "pasos": [
                "Reportar extravío en el módulo de Renovación de Cédula SAIME.",
                "Adjuntar constancia de denuncia de extravío.",
                "Agendar captación biométrica gratuita en sede SAIME.",
            ],
        },
        "pasaporte": {
            "accion_sugerida": "anulacion-pasaporte-saime",
            "costo_usd": "0.00",
            "pasos": [
                "Ejecutar primero la Anulación de Serial de Pasaporte Extraviado (gratuito).",
                "Una vez anulado el serial, iniciar Emisión de Pasaporte Electrónico.",
            ],
        },
        "rif": {
            "accion_sugerida": "recuperacion-actualizacion-rif",
            "costo_usd": "0.00",
            "pasos": [
                "Ingresar a Recuperación y Actualización de RIF SENIAT.",
                "Descargar comprobante digital vigente con código QR.",
            ],
        },
    }
    info = rutas.get(tipo, rutas["cedula"])
    return {"tipo": tipo, "encontrado": True, **info}
