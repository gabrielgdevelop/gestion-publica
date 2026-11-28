"""Vistas unificadas de Motor de Reglas 2026, Recuperación, QR Redis, Backoffice RBAC, Inspectoría y Ministro Master."""

from decimal import Decimal
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.core.mensajes import obtener_mensaje
from apps.core.models import AuditLog, EventoOutbox
from apps.core.services.outbox_service import reintentar_evento_outbox
from apps.instituciones.models import Institucion, TipoEntidad
from apps.tramites.models import (
    ActivoJuridicoBoveda,
    AlertaAnticorrupcion,
    CanalAtencion,
    CategoriaTramite,
    DependenciaTramiteDAG,
    DocumentoSolicitud,
    EstadoDocumento,
    EstadoSolicitud,
    HistorialEstadosSolicitud,
    MensajeExpediente,
    Requisito,
    SolicitudTramite,
    TipoCobro,
    TipoTramite,
)
from apps.tramites.services.autoevaluacion import autoevaluar_tramite, diagnosticar_recuperacion
from apps.tramites.services.dag_service import crear_arista_dag_segura
from apps.tramites.services.gobernanza_service import (
    aprobar_expediente_y_despachar_outbox,
    asignar_funcionario_least_busy,
    ejecutar_autogestion_presidencial,
    generar_codigo_expediente_tve,
    revisar_documento_atomico,
    solicitar_otp_autogestion_presidencial,
    subir_documento_versionado,
    verificar_jurisdiccion_institucional,
)
from apps.tramites.services.pdf_service import (
    generar_comprobante_pdf_bytes,
    generar_qr_png_bytes,
    resolver_base_url_frontend,
)
from apps.tramites.services.qr_service import (
    cachear_qr_en_redis,
    consultar_qr_polimorfico,
    firmar_qr_hmac,
    resolver_solicitud_por_identificador,
)
from apps.users.models import AsignacionFuncionario
from apps.users.selectors.usuario_selectors import obtener_perfil_por_user


# ---------------------------------------------------------------------------
# 1. MOTOR DE REGLAS 2026, RECUPERACIÓN MPPE DEA Y VERIFICACIÓN QR (<50ms)
# ---------------------------------------------------------------------------

@api_view(["POST"])
@permission_classes([AllowAny])
def post_autoevaluar_tramite(request: Request, slug: str) -> Response:
    tramite = TipoTramite.objects.select_related("institucion", "categoria").filter(slug=slug, activo=True).first()
    if not tramite:
        return Response({"detail": "Trámite no encontrado."}, status=status.HTTP_404_NOT_FOUND)
    perfil = obtener_perfil_por_user(request.user) if getattr(request.user, "is_authenticated", False) else None
    respuestas = request.data.get("respuestas") or {}
    http_code, payload = autoevaluar_tramite(tramite=tramite, respuestas=respuestas, perfil=perfil)
    return Response(payload, status=http_code)


@api_view(["POST"])
@permission_classes([AllowAny])
def post_diagnosticar_recuperacion(request: Request) -> Response:
    tipo = request.data.get("tipo_documento") or request.data.get("tipo") or ""
    codigo_dea = request.data.get("codigo_dea") or ""
    documento = request.data.get("documento") or ""
    resultado = diagnosticar_recuperacion(
        tipo_documento_perdido=tipo,
        codigo_dea=codigo_dea,
        documento=documento,
    )
    return Response(resultado)


@api_view(["GET"])
@permission_classes([AllowAny])
def get_verificar_qr_polimorfico(request: Request, token: str) -> Response:
    es_func = False
    perfil_id = None
    if getattr(request.user, "is_authenticated", False):
        perfil = obtener_perfil_por_user(request.user)
        if perfil:
            perfil_id = perfil.id
            if AsignacionFuncionario.objects.filter(perfil=perfil, activo=True).exists():
                es_func = True
    data = consultar_qr_polimorfico(
        token,
        es_funcionario_del_ente=es_func,
        perfil_solicitante_id=perfil_id,
    )
    if not data:
        return Response({"valido": False, "detail": "Código QR no encontrado o inválido."}, status=status.HTTP_404_NOT_FOUND)
    return Response(data)


@api_view(["GET"])
@permission_classes([AllowAny])
def get_verificar_qr_imagen(request: Request, token: str):
    """Genera imagen PNG del código QR real (ISO/IEC 18004) listo para escaneo móvil inmediato."""
    sol = resolver_solicitud_por_identificador(token)
    if not sol:
        return Response({"detail": "Expediente no encontrado."}, status=status.HTTP_404_NOT_FOUND)

    base_url = resolver_base_url_frontend(
        origin_param=request.query_params.get("origin"),
        referer=request.META.get("HTTP_REFERER") or request.META.get("HTTP_ORIGIN"),
    )
    identificador_qr = sol.qr_token_hash or sol.codigo_expediente
    url_verificacion = f"{base_url}/verificar/{identificador_qr}"
    png_bytes = generar_qr_png_bytes(url_verificacion)
    resp = HttpResponse(png_bytes, content_type="image/png")
    resp["Cache-Control"] = "public, max-age=300"
    return resp


@api_view(["GET"])
@permission_classes([AllowAny])
def get_verificar_qr_pdf(request: Request, token: str):
    sol = resolver_solicitud_por_identificador(token)
    if not sol:
        return Response({"detail": "Expediente no encontrado."}, status=status.HTTP_404_NOT_FOUND)

    mostrar_completo = False
    if getattr(request.user, "is_authenticated", False):
        perfil = obtener_perfil_por_user(request.user)
        if perfil and (
            sol.solicitante_perfil_id == perfil.id
            or AsignacionFuncionario.objects.filter(perfil=perfil, activo=True).exists()
        ):
            mostrar_completo = True

    base_url = resolver_base_url_frontend(
        origin_param=request.query_params.get("origin"),
        referer=request.META.get("HTTP_REFERER") or request.META.get("HTTP_ORIGIN"),
    )
    pdf_bytes = generar_comprobante_pdf_bytes(
        sol, mostrar_datos_completos=mostrar_completo, base_url=base_url
    )
    resp = HttpResponse(pdf_bytes, content_type="application/pdf")
    resp["Content-Disposition"] = f'inline; filename="comprobante-{sol.codigo_expediente}.pdf"'
    return resp


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_comprobante_pdf_solicitud(request: Request, solicitud_id: int):
    perfil = obtener_perfil_por_user(request.user)
    sol = (
        SolicitudTramite.objects.select_related(
            "tipo_tramite__institucion",
            "estado_actual",
            "solicitante_perfil__tipo_documento",
        )
        .filter(id=solicitud_id)
        .first()
    )
    if not sol:
        return Response({"detail": "Expediente no encontrado."}, status=status.HTTP_404_NOT_FOUND)

    es_dueno = sol.solicitante_perfil_id == perfil.id
    es_func = AsignacionFuncionario.objects.filter(perfil=perfil, activo=True).exists()
    if not (es_dueno or es_func):
        return Response(obtener_mensaje("MSG_SIN_PERMISO_ENTE"), status=status.HTTP_403_FORBIDDEN)

    base_url = resolver_base_url_frontend(
        origin_param=request.query_params.get("origin"),
        referer=request.META.get("HTTP_REFERER") or request.META.get("HTTP_ORIGIN"),
    )
    pdf_bytes = generar_comprobante_pdf_bytes(
        sol, mostrar_datos_completos=True, base_url=base_url
    )
    resp = HttpResponse(pdf_bytes, content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="comprobante-{sol.codigo_expediente}.pdf"'
    return resp


# ---------------------------------------------------------------------------
# 2. EXPEDIENTE TVE-..., BÓVEDA AUTO-ATTACH, SUBSANACIÓN v2 Y CHAT
# ---------------------------------------------------------------------------

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def post_iniciar_expediente_v2(request: Request) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    slug = request.data.get("tramite_slug") or ""
    respuestas = request.data.get("respuestas") or {}
    tramite = TipoTramite.objects.select_related("institucion").filter(slug=slug, activo=True).first()
    if not tramite:
        return Response({"detail": "Trámite no encontrado."}, status=status.HTTP_404_NOT_FOUND)

    http_code, eval_data = autoevaluar_tramite(tramite=tramite, respuestas=respuestas, perfil=perfil)
    if http_code != 200 or eval_data.get("bloqueado"):
        return Response(eval_data, status=http_code)

    cod_estado = "DC"
    if perfil.direccion:
        cod_estado = perfil.direccion.parroquia.municipio.estado.codigo_estado or "DC"

    requiere_pago = Decimal(eval_data.get("total_usd", "0")) > Decimal("0")
    estado_ini = EstadoSolicitud.objects.get(codigo="PENDIENTE_PAGO" if requiere_pago else "EN_REVISION")

    with transaction.atomic():
        codigo_exp = generar_codigo_expediente_tve(tramite.institucion.siglas, cod_estado)
        sol = SolicitudTramite.objects.create(
            codigo_expediente=codigo_exp,
            solicitante_perfil=perfil,
            tipo_tramite=tramite,
            version_tramite=tramite.version,
            estado_actual=estado_ini,
            prioridad_adulto_mayor=perfil.es_adulto_mayor,
            respuestas_reglas=respuestas,
            version_catalogo_snapshot={
                "version": tramite.version,
                "total_usd": eval_data["total_usd"],
                "tasa_bcv": eval_data["tasa_bcv_oficial"],
            },
        )
        sol.qr_sello_hmac = firmar_qr_hmac(sol.codigo_expediente, sol.qr_token_hash, estado_ini.codigo)
        sol.save(update_fields=["qr_sello_hmac"])

        HistorialEstadosSolicitud.objects.create(
            solicitud=sol,
            estado_anterior=None,
            estado_nuevo=estado_ini,
            actor_perfil=perfil,
            institucion=tramite.institucion,
            observacion="Expediente iniciado en TrámitesVE.",
        )

        # Auto-adjuntar recaudos ya validados en la Bóveda Ciudadana (Cero Duplicidad)
        from apps.tramites.models import AlgoritmoHash, VersionDocumento

        est_pend = EstadoDocumento.objects.get(codigo="PENDIENTE")
        est_val = EstadoDocumento.objects.get(codigo="VALIDADO_ENTE")
        alg_default, _ = AlgoritmoHash.objects.get_or_create(
            codigo="SHA256_HMAC", defaults={"nombre": "SHA-256+HMAC-SHA256"}
        )
        hoy_boveda = timezone.localdate()
        activos_map = {
            a.tipo_recaudo_id: a
            for a in ActivoJuridicoBoveda.objects.select_related("algoritmo_hash").filter(
                Q(fecha_vencimiento__isnull=True) | Q(fecha_vencimiento__gte=hoy_boveda),
                perfil=perfil,
                vigente=True,
            )
        }
        auto_adjuntados = 0
        for req_info in eval_data.get("requisitos", []):
            req_id = req_info.get("requisito_id")
            if not req_id:
                continue
            req = Requisito.objects.select_related("tipo_recaudo").get(pk=req_id)
            activo = activos_map.get(req.tipo_recaudo_id)
            if activo:
                auto_adjuntados += 1
                doc_bov = DocumentoSolicitud.objects.create(
                    solicitud=sol,
                    requisito=req,
                    estado=est_val,
                    inmutable=True,
                    proviene_de_boveda=True,
                )
                ver_bov = VersionDocumento.objects.create(
                    documento=doc_bov,
                    numero_version=1,
                    archivo=activo.archivo,
                    nombre_original=activo.nombre_original,
                    tamano_bytes=activo.tamano_bytes,
                    sha256_hash=activo.sha256_hash,
                    sello_hmac=activo.sello_hmac,
                    algoritmo_hash=activo.algoritmo_hash or alg_default,
                    subido_por_perfil=perfil,
                    observacion="Auto-adjuntado desde Bóveda Ciudadana (Once-Only).",
                )
                doc_bov.version_vigente = ver_bov
                doc_bov.save(update_fields=["version_vigente", "actualizado_en"])
            else:
                DocumentoSolicitud.objects.create(
                    solicitud=sol,
                    requisito=req,
                    estado=est_pend,
                )

        asignar_funcionario_least_busy(sol)

    cachear_qr_en_redis(sol)
    return Response(
        {
            "id": sol.id,
            "codigo_expediente": sol.codigo_expediente,
            "verification_token": sol.qr_token_hash,
            "estado": sol.estado_actual.codigo,
            "prioridad_adulto_mayor": sol.prioridad_adulto_mayor,
            "auto_adjuntados_boveda": auto_adjuntados,
            "funcionario_asignado": sol.funcionario_asignado.nombre_mostrar if sol.funcionario_asignado else None,
            "evaluacion": eval_data,
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def post_subir_o_subsanar_documento(request: Request, solicitud_id: int) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    sol = SolicitudTramite.objects.select_related("tipo_tramite__institucion", "estado_actual").filter(
        id=solicitud_id, solicitante_perfil=perfil
    ).first()
    if not sol:
        return Response({"detail": "Expediente no encontrado."}, status=status.HTTP_404_NOT_FOUND)

    requisito_id = request.data.get("requisito_id")
    archivo = request.FILES.get("archivo")
    if not requisito_id or not archivo:
        return Response({"detail": "requisito_id y archivo son obligatorios."}, status=status.HTTP_400_BAD_REQUEST)

    req = Requisito.objects.filter(id=requisito_id).first()
    if not req:
        return Response({"detail": "Requisito no encontrado."}, status=status.HTTP_404_NOT_FOUND)

    http_code, payload = subir_documento_versionado(
        solicitud=sol, requisito=req, archivo=archivo, actor_perfil=perfil
    )
    return Response(payload, status=http_code)


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def mensajes_expediente(request: Request, solicitud_id: int) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    sol = SolicitudTramite.objects.select_related("tipo_tramite__institucion").filter(id=solicitud_id).first()
    if not sol:
        return Response({"detail": "Expediente no encontrado."}, status=status.HTTP_404_NOT_FOUND)

    es_dueno = sol.solicitante_perfil_id == perfil.id
    es_func_ente = AsignacionFuncionario.objects.filter(
        perfil=perfil, institucion_id=sol.tipo_tramite.institucion_id, activo=True
    ).exists()
    if not (es_dueno or es_func_ente):
        return Response(obtener_mensaje("MSG_SIN_PERMISO_ENTE"), status=status.HTTP_403_FORBIDDEN)

    if request.method == "GET":
        msgs = list(
            MensajeExpediente.objects.filter(solicitud=sol)
            .select_related("autor_perfil")
            .values(
                "id",
                "contenido",
                "es_funcionario",
                "leido",
                "creado_en",
                "autor_perfil__denominacion_principal",
                "autor_perfil__denominacion_secundaria",
            )
        )
        return Response({"mensajes": msgs})

    contenido = (request.data.get("contenido") or "").strip()
    if not contenido:
        return Response({"detail": "El mensaje no puede estar vacío."}, status=status.HTTP_400_BAD_REQUEST)
    msg = MensajeExpediente.objects.create(
        solicitud=sol,
        autor_perfil=perfil,
        es_funcionario=es_func_ente and not es_dueno,
        contenido=contenido,
    )
    return Response({"id": msg.id, "contenido": msg.contenido, "es_funcionario": msg.es_funcionario}, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_mi_boveda(request: Request) -> Response:
    from apps.tramites.services.historial_juridico import construir_historial_juridico
    from apps.tramites.services.vencimientos_service import (
        obtener_alertas_vencimiento_perfil,
        serializar_activo_boveda,
    )

    perfil = obtener_perfil_por_user(request.user)
    alertas_vencimiento = obtener_alertas_vencimiento_perfil(perfil, despachar_correos=True)
    hoy = timezone.localdate()
    activos = [
        serializar_activo_boveda(a, hoy=hoy)
        for a in ActivoJuridicoBoveda.objects.filter(perfil=perfil, vigente=True)
        .select_related("tipo_recaudo", "institucion_emisora")
        .order_by("fecha_vencimiento", "-creado_en")
    ]
    return Response(
        {
            "activos": activos,
            "alertas_vencimiento": alertas_vencimiento,
            "historial_juridico": construir_historial_juridico(perfil) if perfil else None,
        }
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_mis_alertas_vencimiento(request: Request) -> Response:
    """Devuelve alertas de documentos en Bóveda vencidos o por vencer en <= 30 días y dispara el correo si aplica."""
    from apps.tramites.services.vencimientos_service import obtener_alertas_vencimiento_perfil

    perfil = obtener_perfil_por_user(request.user)
    return Response(obtener_alertas_vencimiento_perfil(perfil, despachar_correos=True))


# ---------------------------------------------------------------------------
# 3. BACKOFFICE MULTI-TENANT, AUTOGESTIÓN PRESIDENCIAL OTP Y OUTBOX
# ---------------------------------------------------------------------------

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_backoffice_bandeja_v2(request: Request) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    asigs = list(AsignacionFuncionario.objects.select_related("institucion", "rol").filter(perfil=perfil, activo=True))
    if not asigs:
        return Response(obtener_mensaje("MSG_SIN_PERMISO_ENTE"), status=status.HTTP_403_FORBIDDEN)

    inst_ids = [a.institucion_id for a in asigs]
    qs = (
        SolicitudTramite.objects.select_related(
            "tipo_tramite__institucion",
            "estado_actual",
            "solicitante_perfil__tipo_documento",
            "funcionario_asignado",
        )
        .filter(tipo_tramite__institucion_id__in=inst_ids)
        .order_by("-prioridad_adulto_mayor", "-creado_en")[:100]
    )
    items = [
        {
            "id": s.id,
            "codigo_expediente": s.codigo_expediente,
            "tramite": s.tipo_tramite.titulo,
            "institucion": s.tipo_tramite.institucion.siglas,
            "estado": s.estado_actual.codigo,
            "estado_nombre": s.estado_actual.nombre,
            "prioridad_adulto_mayor": s.prioridad_adulto_mayor,
            "ciudadano": s.solicitante_perfil.nombre_mostrar,
            "documento_ciudadano": s.solicitante_perfil.documento_formateado,
            "es_propio": s.solicitante_perfil_id == perfil.id,
            "creado_en": s.creado_en.isoformat(),
        }
        for s in qs
    ]
    return Response({"expedientes": items})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def post_backoffice_aprobar_expediente(request: Request, solicitud_id: int) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    sol = SolicitudTramite.objects.select_related("tipo_tramite__institucion", "estado_actual").filter(id=solicitud_id).first()
    if not sol:
        return Response({"detail": "Expediente no encontrado."}, status=status.HTTP_404_NOT_FOUND)

    ok, code, err, asig = verificar_jurisdiccion_institucional(perfil=perfil, solicitud=sol, requiere_escritura=True)
    if not ok:
        return Response(err, status=code)

    # Regla anticorrupción: prohibido auto-aprobarse por vía ordinaria
    if sol.solicitante_perfil_id == perfil.id:
        return Response(
            {
                "codigo": "ERR_AUTOAPROBACION_PROHIBIDA",
                "detail": (
                    "No puedes aprobar tu propio expediente por vía ordinaria. "
                    "Solo el Presidente de la Institución puede usar Autogestión Ejecutiva Auditada con OTP."
                ),
            },
            status=status.HTTP_403_FORBIDDEN,
        )

    obs = (request.data.get("observacion") or "Aprobado por funcionario institucional.").strip()
    sol_upd, ev = aprobar_expediente_y_despachar_outbox(solicitud=sol, actor_perfil=perfil, observacion=obs)
    return Response(
        {
            "ok": True,
            "codigo_expediente": sol_upd.codigo_expediente,
            "estado": sol_upd.estado_actual.codigo,
            "verification_token": sol_upd.qr_token_hash,
            "outbox_id": ev.id,
            "outbox_estado": ev.estado.codigo,
            "numero_registro_ente": sol_upd.numero_registro_ente,
        }
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def post_backoffice_revisar_doc_v2(request: Request, documento_id: int) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    doc = DocumentoSolicitud.objects.select_related("solicitud__tipo_tramite__institucion").filter(id=documento_id).first()
    if not doc:
        return Response({"detail": "Documento no encontrado."}, status=status.HTTP_404_NOT_FOUND)

    ok, code, err, _ = verificar_jurisdiccion_institucional(perfil=perfil, solicitud=doc.solicitud, requiere_escritura=True)
    if not ok:
        return Response(err, status=code)

    aprobar = bool(request.data.get("aprobar", True))
    obs = (request.data.get("observacion") or "").strip()
    doc_upd = revisar_documento_atomico(documento=doc, actor_perfil=perfil, aprobar=aprobar, observacion=obs)
    return Response(
        {
            "id": doc_upd.id,
            "documento_uuid": str(doc_upd.documento_uuid) if doc_upd.documento_uuid else None,
            "estado": doc_upd.estado.codigo,
            "inmutable": doc_upd.inmutable,
            "observacion_revision": doc_upd.observacion_revision,
        }
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def post_solicitar_otp_ejecutivo(request: Request, solicitud_id: int) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    sol = SolicitudTramite.objects.select_related("tipo_tramite__institucion").filter(id=solicitud_id).first()
    if not sol:
        return Response({"detail": "Expediente no encontrado."}, status=status.HTTP_404_NOT_FOUND)

    ok, code, err, asig = verificar_jurisdiccion_institucional(perfil=perfil, solicitud=sol, requiere_escritura=True)
    if not ok:
        return Response(err, status=code)
    if not asig.rol.puede_autogestion_ejecutiva:
        return Response(
            {"detail": "Permiso exclusivo del rol PRESIDENTE_INSTITUCION."},
            status=status.HTTP_403_FORBIDDEN,
        )

    solicitar_otp_autogestion_presidencial(sol, perfil)
    return Response({"ok": True, "detail": "Código OTP de 6 dígitos enviado a tu correo institucional."})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def post_autogestion_ejecutiva(request: Request, solicitud_id: int) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    sol = SolicitudTramite.objects.select_related("tipo_tramite__institucion").filter(id=solicitud_id).first()
    if not sol:
        return Response({"detail": "Expediente no encontrado."}, status=status.HTTP_404_NOT_FOUND)

    ok, code, err, asig = verificar_jurisdiccion_institucional(perfil=perfil, solicitud=sol, requiere_escritura=True)
    if not ok:
        return Response(err, status=code)
    if not asig.rol.puede_autogestion_ejecutiva:
        return Response(
            {"detail": "Permiso exclusivo del rol PRESIDENTE_INSTITUCION."},
            status=status.HTTP_403_FORBIDDEN,
        )

    http_code, payload = ejecutar_autogestion_presidencial(
        solicitud=sol,
        presidente_perfil=perfil,
        otp_codigo=str(request.data.get("otp_codigo") or ""),
        justificacion=str(request.data.get("justificacion") or ""),
    )
    return Response(payload, status=http_code)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_backoffice_outbox(request: Request) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    asigs = list(
        AsignacionFuncionario.objects.select_related("rol")
        .prefetch_related("rol__permisos")
        .filter(perfil=perfil, activo=True)
    )
    if not asigs:
        return Response(obtener_mensaje("MSG_SIN_PERMISO_ENTE"), status=status.HTTP_403_FORBIDDEN)

    es_master = any(a.rol.es_ministro_master for a in asigs)
    qs = EventoOutbox.objects.select_related("estado").all()
    if not es_master:
        qs = qs.filter(institucion_id_ref__in=[a.institucion_id for a in asigs])

    eventos = [
        {
            "id": ev.id,
            "idempotency_key": ev.idempotency_key,
            "ente_destino": ev.ente_destino,
            "tipo_evento": ev.tipo_evento,
            "estado": ev.estado.codigo,
            "intentos": ev.intentos,
            "ultimo_error": ev.ultimo_error,
            "respuesta_ente": ev.respuesta_ente,
            "enviado_en": ev.enviado_en.isoformat() if ev.enviado_en else None,
            "creado_en": ev.creado_en.isoformat(),
        }
        for ev in qs[:50]
    ]
    return Response({"eventos": eventos})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def post_reintentar_outbox(request: Request, evento_id: int) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    if not AsignacionFuncionario.objects.filter(perfil=perfil, activo=True).exists():
        return Response(obtener_mensaje("MSG_SIN_PERMISO_ENTE"), status=status.HTTP_403_FORBIDDEN)
    try:
        ev = reintentar_evento_outbox(evento_id)
    except EventoOutbox.DoesNotExist:
        return Response({"detail": "Evento Outbox no encontrado."}, status=status.HTTP_404_NOT_FOUND)
    return Response(
        {
            "id": ev.id,
            "estado": ev.estado.codigo,
            "intentos": ev.intentos,
            "respuesta_ente": ev.respuesta_ente,
            "ultimo_error": ev.ultimo_error,
        }
    )


# ---------------------------------------------------------------------------
# 4. INSPECTORÍA ANTICORRUPCIÓN (SOLO LECTURA)
# ---------------------------------------------------------------------------

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_investigaciones_alertas(request: Request) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    asigs = list(
        AsignacionFuncionario.objects.select_related("rol")
        .prefetch_related("rol__permisos")
        .filter(perfil=perfil, activo=True)
    )
    permitido = [a for a in asigs if a.rol.solo_lectura_auditoria or a.rol.es_ministro_master]
    if not permitido:
        return Response(obtener_mensaje("MSG_SIN_PERMISO_ENTE"), status=status.HTTP_403_FORBIDDEN)

    qs = AlertaAnticorrupcion.objects.select_related("institucion", "solicitud", "tipo", "severidad").all()
    if not any(a.rol.es_ministro_master for a in permitido):
        qs = qs.filter(institucion_id__in=[a.institucion_id for a in permitido])

    alertas = [
        {
            "id": al.id,
            "tipo": al.tipo.codigo,
            "severidad": al.severidad.codigo,
            "institucion": al.institucion.siglas if al.institucion else None,
            "expediente_codigo": al.solicitud.codigo_expediente if al.solicitud else None,
            "resumen": al.resumen,
            "detalle": al.detalle,
            "creado_en": al.creado_en.isoformat(),
        }
        for al in qs[:100]
    ]
    return Response({"alertas": alertas})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_investigaciones_auditoria(request: Request) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    asigs = list(
        AsignacionFuncionario.objects.select_related("rol")
        .prefetch_related("rol__permisos")
        .filter(perfil=perfil, activo=True)
    )
    permitido = [a for a in asigs if a.rol.solo_lectura_auditoria or a.rol.es_ministro_master]
    if not permitido:
        return Response(obtener_mensaje("MSG_SIN_PERMISO_ENTE"), status=status.HTTP_403_FORBIDDEN)

    qs = AuditLog.objects.all()
    if not any(a.rol.es_ministro_master for a in permitido):
        qs = qs.filter(institucion_id_ref__in=[a.institucion_id for a in permitido])

    logs = list(
        qs.values("id", "accion", "entidad", "entidad_id", "institucion_id_ref", "detalle", "creado_en")[:100]
    )
    for l in logs:
        l["id"] = str(l["id"])
    return Response({"auditoria": logs})


# ---------------------------------------------------------------------------
# 5. PANEL MINISTRO MASTER (CREACIÓN EN VIVO DE ENTES COMO MINIA, DAG Y VERSIONES)
# ---------------------------------------------------------------------------

def _es_ministro_master(perfil) -> bool:
    return AsignacionFuncionario.objects.filter(
        perfil=perfil, activo=True, rol__permisos__codigo="MINISTRO_MASTER"
    ).exists()


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def master_instituciones(request: Request) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    if not _es_ministro_master(perfil):
        return Response({"detail": "Acceso exclusivo para MINISTRO_MASTER."}, status=status.HTTP_403_FORBIDDEN)

    if request.method == "GET":
        data = list(
            Institucion.objects.values(
                "id", "siglas", "nombre", "descripcion", "icono_lucide", "soporta_interoperabilidad", "creado_por_master"
            )
        )
        return Response({"instituciones": data})

    siglas = (request.data.get("siglas") or "").strip().upper()
    nombre = (request.data.get("nombre") or "").strip()
    if not siglas or not nombre:
        return Response({"detail": "siglas y nombre son obligatorios."}, status=status.HTTP_400_BAD_REQUEST)

    tipo = TipoEntidad.objects.first()
    inst, created = Institucion.objects.update_or_create(
        siglas=siglas,
        defaults={
            "tipo_entidad": tipo,
            "nombre": nombre,
            "descripcion": (request.data.get("descripcion") or "").strip(),
            "icono_lucide": (request.data.get("icono_lucide") or "cpu").strip(),
            "soporta_interoperabilidad": bool(request.data.get("soporta_interoperabilidad", True)),
            "creado_por_master": True,
            "activo": True,
        },
    )
    AuditLog.objects.create(
        usuario=request.user,
        institucion_id_ref=inst.id,
        accion="MASTER_INSTITUCION_CREADA",
        entidad="Institucion",
        entidad_id=str(inst.id),
        detalle={"siglas": inst.siglas, "nombre": inst.nombre},
    )
    return Response(
        {"id": inst.id, "siglas": inst.siglas, "nombre": inst.nombre, "creado": created},
        status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def master_crear_tramite(request: Request) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    if not _es_ministro_master(perfil):
        return Response({"detail": "Acceso exclusivo para MINISTRO_MASTER."}, status=status.HTTP_403_FORBIDDEN)

    siglas = (request.data.get("institucion_siglas") or "").strip().upper()
    slug = (request.data.get("slug") or "").strip().lower()
    titulo = (request.data.get("titulo") or "").strip()
    if not siglas or not slug or not titulo:
        return Response({"detail": "institucion_siglas, slug y titulo son obligatorios."}, status=status.HTTP_400_BAD_REQUEST)

    inst = Institucion.objects.filter(siglas=siglas).first()
    if not inst:
        return Response({"detail": f"Institución {siglas} no encontrada."}, status=status.HTTP_404_NOT_FOUND)
    cat = CategoriaTramite.objects.first()
    from apps.core.models import Moneda
    from apps.tramites.models import ClasificacionTramite, PoliticaEdad, TiempoEstimado, VigenciaTramite

    monto = Decimal(str(request.data.get("monto_base_usd", "0")))
    tc_cod = request.data.get("tipo_cobro") or (
        TipoTramite.TipoCobro.ARANCEL_FIJO_DIVISA if monto > 0 else TipoTramite.TipoCobro.GRATUITO
    )
    tipo_cobro_obj, _ = TipoCobro.objects.get_or_create(codigo=tc_cod, defaults={"nombre": tc_cod})
    moneda_usd, _ = Moneda.objects.get_or_create(
        codigo="USD", defaults={"nombre": "Dólar Estadounidense", "simbolo": "$"}
    )
    canal_raw = (request.data.get("canal") or "DIGITAL").strip()
    canal_obj = (
        CanalAtencion.objects.filter(codigo__iexact=canal_raw).first()
        or CanalAtencion.objects.filter(nombre__iexact=canal_raw).first()
        or CanalAtencion.objects.get_or_create(codigo="DIGITAL", defaults={"nombre": "100% Digital"})[0]
    )
    vig_raw = (request.data.get("vigencia") or "5_ANIOS").strip()
    vig_obj = (
        VigenciaTramite.objects.filter(codigo__iexact=vig_raw).first()
        or VigenciaTramite.objects.filter(nombre__iexact=vig_raw).first()
        or VigenciaTramite.objects.get_or_create(codigo="5_ANIOS", defaults={"nombre": "5 años"})[0]
    )
    tiempo_raw = (request.data.get("tiempo_estimado") or "3_DIAS").strip()
    tiempo_obj = (
        TiempoEstimado.objects.filter(codigo__iexact=tiempo_raw).first()
        or TiempoEstimado.objects.filter(nombre__iexact=tiempo_raw).first()
        or TiempoEstimado.objects.get_or_create(codigo="3_DIAS", defaults={"nombre": "3 días hábiles", "dias_habiles": 3})[0]
    )
    pol_edad, _ = PoliticaEdad.objects.get_or_create(
        codigo="TODA_EDAD", defaults={"nombre": "Apto para todas las edades"}
    )
    clasif, _ = ClasificacionTramite.objects.get_or_create(
        codigo="ORDINARIO", defaults={"nombre": "Trámite Ordinario"}
    )
    tramite, created = TipoTramite.objects.update_or_create(
        slug=slug,
        defaults={
            "institucion": inst,
            "categoria": cat,
            "titulo": titulo,
            "descripcion_corta": request.data.get("descripcion_corta") or titulo,
            "tiempo_estimado": tiempo_obj,
            "tipo_cobro": tipo_cobro_obj,
            "moneda_base": moneda_usd,
            "monto_base_usd": monto,
            "vigencia": vig_obj,
            "canal": canal_obj,
            "politica_edad": pol_edad,
            "clasificacion": clasif,
            "version": request.data.get("version") or "v1.0",
            "activo": True,
        },
    )
    from apps.tramites.views.catalogo_views import invalidar_cache_catalogo

    invalidar_cache_catalogo()
    return Response(
        {"id": tramite.id, "slug": tramite.slug, "titulo": tramite.titulo, "version": tramite.version},
        status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def master_versionar_tramite(request: Request, slug: str) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    if not _es_ministro_master(perfil):
        return Response({"detail": "Acceso exclusivo para MINISTRO_MASTER."}, status=status.HTTP_403_FORBIDDEN)

    tramite = TipoTramite.objects.filter(slug=slug).first()
    if not tramite:
        return Response({"detail": "Trámite no encontrado."}, status=status.HTTP_404_NOT_FOUND)

    nueva_version = (request.data.get("version") or "v2.0").strip()
    tramite.version = nueva_version
    if "monto_base_usd" in request.data:
        tramite.monto_base_usd = Decimal(str(request.data["monto_base_usd"]))
    tramite.save()
    return Response({"slug": tramite.slug, "version": tramite.version, "monto_base_usd": str(tramite.monto_base_usd)})


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def master_dag(request: Request) -> Response:
    perfil = obtener_perfil_por_user(request.user)
    if not _es_ministro_master(perfil):
        return Response({"detail": "Acceso exclusivo para MINISTRO_MASTER."}, status=status.HTTP_403_FORBIDDEN)

    if request.method == "GET":
        aristas = [
            {
                "id": a.id,
                "tramite_origen__slug": a.tramite_origen.slug,
                "tramite_origen__titulo": a.tramite_origen.titulo,
                "tramite_prerrequisito__slug": a.tramite_prerrequisito.slug,
                "tramite_prerrequisito__titulo": a.tramite_prerrequisito.titulo,
                "tipo_dependencia": a.tipo_dependencia.codigo,
                "descripcion": a.descripcion,
            }
            for a in DependenciaTramiteDAG.objects.filter(activo=True).select_related(
                "tramite_origen", "tramite_prerrequisito", "tipo_dependencia"
            )
        ]
        return Response({"aristas": aristas})

    orig_slug = (request.data.get("tramite_origen_slug") or "").strip()
    pre_slug = (request.data.get("tramite_prerrequisito_slug") or "").strip()
    orig = TipoTramite.objects.filter(slug=orig_slug).first()
    pre = TipoTramite.objects.filter(slug=pre_slug).first()
    if not orig or not pre:
        return Response({"detail": "Trámites origen/prerrequisito no encontrados."}, status=status.HTTP_404_NOT_FOUND)

    try:
        arista = crear_arista_dag_segura(
            tramite_origen=orig,
            tramite_prerrequisito=pre,
            descripcion=request.data.get("descripcion") or "",
        )
    except DjangoValidationError:
        return Response(obtener_mensaje("ERR_CICLO_DAG_DETECTADO"), status=status.HTTP_400_BAD_REQUEST)

    return Response(
        {
            "id": arista.id,
            "tramite_origen": orig.slug,
            "tramite_prerrequisito": pre.slug,
        },
        status=status.HTTP_201_CREATED,
    )
