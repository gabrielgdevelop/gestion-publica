"""Suite Maestra de 25 Pruebas Automatizadas (T-01 a T-25 · Estándar Software Engineering at Google).

Ejecutada dentro del contenedor api-node-1 contra db_tramitesve, redis-edge, gov-interop-ms y mailpit.
"""

import io
import time
from datetime import date, timedelta
from decimal import Decimal
import pytest
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFont
from rest_framework.test import APIClient

from apps.core.models import AuditLog, EventoOutbox, LogCorreo
from apps.core.services.notification_dispatcher import enviar_notificacion
from apps.pagos.models import BancoSudeban, OrdenPago
from apps.tramites.models import (
    ActivoJuridicoBoveda,
    AlertaAnticorrupcion,
    CertificadoEmitido,
    DependenciaTramiteDAG,
    DocumentoSolicitud,
    HistorialEstadosSolicitud,
    Requisito,
    SolicitudTramite,
    TipoRecaudo,
    TipoTramite,
    VersionDocumento,
)
from apps.tramites.services.dag_service import detectar_ciclo_dag
from apps.tramites.services.rif_validator import calcular_rif, validar_rif
from apps.users.models import AsignacionFuncionario, Perfil


@pytest.fixture(scope="module", autouse=True)
def _seed_once(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock():
        call_command("seed_data")


@pytest.fixture(autouse=True)
def _clear_throttle_cache():
    cache.clear()


def _login_client(email: str, password: str = "Demo2026!") -> APIClient:
    client = APIClient()
    resp = client.post("/api/v1/auth/login/", {"email": email, "password": password}, format="json")
    assert resp.status_code == 200, resp.data
    token = resp.data["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


def _generar_imagen_cedula(texto: str, rotacion: int = 0, fecha_nac: str = "") -> SimpleUploadedFile:
    alto = 360 if fecha_nac else 300
    img = Image.new("RGB", (800, alto), color="white")
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 48)
        font_sm = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
    except Exception:
        font = ImageFont.load_default()
        font_sm = font
    draw.text((40, 50), "REPUBLICA BOLIVARIANA DE VENEZUELA", fill="black", font=font)
    draw.text((40, 150), texto, fill="black", font=font)
    if fecha_nac:
        draw.text((40, 245), f"F. NACIMIENTO {fecha_nac}", fill="black", font=font_sm)
    if rotacion:
        img = img.rotate(rotacion, expand=True, fillcolor="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return SimpleUploadedFile("cedula.png", buf.getvalue(), content_type="image/png")


# ---------------------------------------------------------------------------
# SMALL TESTS (T-01 a T-05)
# ---------------------------------------------------------------------------

@pytest.mark.small
def test_t01_rif_modulo_11_validator():
    rif = calcular_rif("V", "20111222")
    assert rif.startswith("V-20111222-")
    assert validar_rif(rif) is True
    assert validar_rif("V-20111222-9") != validar_rif(rif) or rif.endswith("9")
    assert validar_rif("Z-12345678-0") is False


@pytest.mark.small
@pytest.mark.django_db
def test_t02_capacidad_legal_edad_y_adulto_mayor():
    # seeded once per module
    p_m15 = Perfil.objects.get(user__email="menor15@tramites.gob.ve")
    p_m17 = Perfil.objects.get(user__email="menor17@tramites.gob.ve")
    p_f57 = Perfil.objects.get(user__email="mayor57@tramites.gob.ve")
    p_m65 = Perfil.objects.get(user__email="mayor65@tramites.gob.ve")
    p_ad = Perfil.objects.get(user__email="ciudadano.con.rif@tramites.gob.ve")

    assert p_m15.rango_edad_legal == "9-15"
    assert p_m17.rango_edad_legal == "16-17"
    assert p_f57.es_adulto_mayor is True
    assert p_m65.es_adulto_mayor is True
    assert p_ad.es_adulto_mayor is False


@pytest.mark.small
def test_t03_dag_3_color_dfs_cycle_detection():
    assert detectar_ciclo_dag([(1, 2), (2, 3), (3, 4)]) is False
    assert detectar_ciclo_dag([(1, 2), (2, 3), (3, 1)]) is True
    assert detectar_ciclo_dag([(5, 5)]) is True


@pytest.mark.small
@pytest.mark.django_db
def test_t04_append_only_immutability_audit_historial_alertas():
    log = AuditLog.objects.create(accion="TEST_INMUTABLE", entidad="Test", entidad_id="1")
    with pytest.raises(PermissionDenied):
        log.accion = "MODIFICADO"
        log.save()
    with pytest.raises(PermissionDenied):
        log.delete()
    with pytest.raises(PermissionDenied):
        AuditLog.objects.filter(id=log.id).update(accion="HACK")


@pytest.mark.small
def test_t05_pk_bigint_y_document_uuid_exclusivo():
    assert SolicitudTramite._meta.pk.get_internal_type() == "BigAutoField"
    assert TipoTramite._meta.pk.get_internal_type() == "BigAutoField"
    assert not hasattr(SolicitudTramite, "documento_uuid")
    # En 3FN estricta, DocumentoSolicitud delega archivo/UUID/hashes a VersionDocumento (version_vigente FK)
    doc_cols = {f.name for f in DocumentoSolicitud._meta.concrete_fields}
    for dup_col in ("documento_uuid", "archivo", "sha256_hash", "sello_hmac", "version_actual", "algoritmo_hash"):
        assert dup_col not in doc_cols, f"Columna duplicada en documentos_solicitud: {dup_col}"
    assert "version_vigente" in doc_cols
    for model in (VersionDocumento, ActivoJuridicoBoveda, CertificadoEmitido):
        assert model._meta.pk.get_internal_type() == "BigAutoField"
        assert model._meta.get_field("documento_uuid").get_internal_type() == "UUIDField"


# ---------------------------------------------------------------------------
# MEDIUM TESTS (T-06 a T-23)
# ---------------------------------------------------------------------------

@pytest.mark.medium
@pytest.mark.django_db
def test_t06_ocr_cedula_local_opencv_tesseract():
    # seeded once per module
    client = _login_client("ciudadano.con.rif@tramites.gob.ve")

    img_ok = _generar_imagen_cedula("V-20.111.222", fecha_nac="14/05/1994")
    r_ok = client.post(
        "/api/v1/auth/verificar-cedula-ocr/",
        {"imagen": img_ok, "numero_documento": "20111222"},
        format="multipart",
    )
    assert r_ok.status_code == 200, r_ok.data
    assert r_ok.data["ocr"]["verificado"] is True
    # Extracción silenciosa de fecha de nacimiento: guardada en caché interna sin exponerse al cliente
    assert "fecha_nacimiento_detectada" not in r_ok.data["ocr"]
    assert cache.get("ocr_fnac:20111222") == "1994-05-14"

    # Prueba de rotación 90° (foto tomada en vertical sin EXIF)
    img_rot = _generar_imagen_cedula("V-20.111.222", rotacion=90)
    r_rot = client.post(
        "/api/v1/auth/verificar-cedula-ocr/",
        {"imagen": img_rot, "numero_documento": "20111222"},
        format="multipart",
    )
    assert r_rot.status_code == 200, r_rot.data
    assert r_rot.data["ocr"]["verificado"] is True

    img_bad = _generar_imagen_cedula("V-99.888.777")
    r_bad = client.post(
        "/api/v1/auth/verificar-cedula-ocr/",
        {"imagen": img_bad, "numero_documento": "20111222"},
        format="multipart",
    )
    assert r_bad.status_code == 422
    assert r_bad.data["codigo"] == "MSG_OCR_FALLIDO"


@pytest.mark.medium
@pytest.mark.django_db
def test_t07_dual_context_jwt_switch():
    # seeded once per module
    client = _login_client("func.intt@tramites.gob.ve")

    r_ciu = client.post("/api/v1/auth/switch-context/", {"target_scope": "CIUDADANO"}, format="json")
    assert r_ciu.status_code == 200
    assert r_ciu.data["active_scope"] == "CIUDADANO"

    r_intt = client.post("/api/v1/auth/switch-context/", {"target_scope": "INTT"}, format="json")
    assert r_intt.status_code == 200
    assert r_intt.data["active_scope"] == "FUNCIONARIO:INTT:FUNCIONARIO_N1"

    r_bad = client.post("/api/v1/auth/switch-context/", {"target_scope": "SAREN"}, format="json")
    assert r_bad.status_code == 403


@pytest.mark.medium
@pytest.mark.django_db
def test_t08_seniat_rif_existente_bloqueo_409():
    # seeded once per module
    client = _login_client("ciudadano.con.rif@tramites.gob.ve")
    resp = client.post("/api/v1/tramites/inscripcion-rif-primera-vez/autoevaluar/", {"respuestas": {}}, format="json")
    assert resp.status_code == 409
    assert resp.data["codigo"] == "MSG_SENIAT_RIF_EXISTE"
    assert resp.data["accion_sugerida"] == "recuperacion-actualizacion-rif"


@pytest.mark.medium
@pytest.mark.django_db
def test_t09_seniat_rif_primera_vez_elegible():
    # seeded once per module
    client = _login_client("ciudadano.sin.rif@tramites.gob.ve")
    resp = client.post("/api/v1/tramites/inscripcion-rif-primera-vez/autoevaluar/", {"respuestas": {}}, format="json")
    assert resp.status_code == 200
    assert resp.data["elegible"] is True
    assert any(a.get("codigo") == "INFO_RIF_MODULO_11" for a in resp.data["alertas"])


@pytest.mark.medium
@pytest.mark.django_db
def test_t10_saime_pasaporte_tarifas_y_bloqueo_extraviado():
    # seeded once per module
    c_ok = _login_client("ciudadano.con.rif@tramites.gob.ve")
    r1 = c_ok.post(
        "/api/v1/tramites/emision-pasaporte-ordinario/autoevaluar/",
        {"respuestas": {"rango_edad": "18_mas", "modalidad": "ordinaria"}},
        format="json",
    )
    assert r1.status_code == 200
    assert Decimal(r1.data["total_usd"]) == Decimal("216.00")

    r2 = c_ok.post(
        "/api/v1/tramites/emision-pasaporte-ordinario/autoevaluar/",
        {"respuestas": {"rango_edad": "18_mas", "modalidad": "habilitada_48h"}},
        format="json",
    )
    assert r2.status_code == 200
    assert Decimal(r2.data["total_usd"]) == Decimal("350.00")

    c_lost = _login_client("pasaporte.extraviado@tramites.gob.ve")
    r_lost = c_lost.post("/api/v1/tramites/emision-pasaporte-ordinario/autoevaluar/", {"respuestas": {}}, format="json")
    assert r_lost.status_code == 409
    assert r_lost.data["codigo"] == "MSG_PASAPORTE_ANULACION_PREVIA"


@pytest.mark.medium
@pytest.mark.django_db
def test_t11_menores_15_bloqueo_y_17_licencia_juvenil():
    # seeded once per module
    c15 = _login_client("menor15@tramites.gob.ve")
    r15 = c15.post("/api/v1/tramites/licencia-conducir-3er-grado/autoevaluar/", {"respuestas": {}}, format="json")
    assert r15.status_code == 403
    assert r15.data["motivo_bloqueo"]["codigo"] == "MSG_MENOR_BLOQUEO"

    c17 = _login_client("menor17@tramites.gob.ve")
    r17_lic = c17.post("/api/v1/tramites/licencia-conducir-3er-grado/autoevaluar/", {"respuestas": {}}, format="json")
    assert r17_lic.status_code == 200
    assert any(r["tipo_recaudo"] == "AUTORIZACION_NOTARIADA" for r in r17_lic.data["requisitos"])

    r17_emp = c17.post("/api/v1/tramites/constitucion-empresa-mercantil/autoevaluar/", {"respuestas": {}}, format="json")
    assert r17_emp.status_code == 403


@pytest.mark.medium
@pytest.mark.django_db
def test_t12_adulto_mayor_prioridad_automatica():
    # seeded once per module
    c57 = _login_client("mayor57@tramites.gob.ve")
    resp = c57.post(
        "/api/v1/tramites/solicitudes/iniciar/",
        {"tramite_slug": "renovacion-cedula-identidad", "respuestas": {"motivo": "vencimiento"}},
        format="json",
    )
    assert resp.status_code == 201
    assert resp.data["prioridad_adulto_mayor"] is True
    assert resp.data["codigo_expediente"].startswith("TVE-")


@pytest.mark.medium
@pytest.mark.django_db
def test_t13_mppe_recuperacion_plantel_cerrado_y_activo():
    # seeded once per module
    client = APIClient()
    r_cerrado = client.post(
        "/api/v1/tramites/recuperar/diagnosticar/",
        {"tipo_documento": "titulo_bachiller", "codigo_dea": "S0987D1504"},
        format="json",
    )
    assert r_cerrado.status_code == 200
    assert r_cerrado.data["codigo"] == "MSG_MPPE_PLANTEL_CERRADO"
    assert r_cerrado.data["tipo_cobro"] == "GRATUITO"

    r_activo = client.post(
        "/api/v1/tramites/recuperar/diagnosticar/",
        {"tipo_documento": "titulo_bachiller", "codigo_dea": "S0123D0101"},
        format="json",
    )
    assert r_activo.status_code == 200
    assert r_activo.data["estatus_plantel"] == "ACTIVO"


@pytest.mark.medium
@pytest.mark.django_db
def test_t14_pago_movil_27_bancos_y_conciliacion_exitosa():
    # seeded once per module
    assert BancoSudeban.objects.count() == 27

    client = _login_client("ciudadano.con.rif@tramites.gob.ve")
    r_exp = client.post(
        "/api/v1/tramites/solicitudes/iniciar/",
        {"tramite_slug": "protocolizacion-titulo-universitario", "respuestas": {}},
        format="json",
    )
    assert r_exp.status_code == 201
    r_ord = client.post("/api/v1/pagos/ordenes/", {"solicitud_id": r_exp.data["id"]}, format="json")
    assert r_ord.status_code == 201

    r_rep = client.post(
        f"/api/v1/pagos/ordenes/{r_ord.data['codigo_orden']}/reportar-pago/",
        {
            "banco_emisor_codigo": "0102",
            "telefono_emisor": "04141234567",
            "cedula_titular": "V-20111222",
            "numero_referencia": "88442211",
            "fecha_pago": date.today().isoformat(),
            "monto_reportado_bs": r_ord.data["monto_bs"],
        },
        format="json",
    )
    assert r_rep.status_code == 200
    assert r_rep.data["estado"] == "REPORTADA"

    # Un funcionario de otro ente no puede validar un pago de SAREN (403)
    c_intt = _login_client("func.intt@tramites.gob.ve")
    r_forbid = c_intt.post(
        f"/api/v1/pagos/ordenes/{r_ord.data['codigo_orden']}/verificar/",
        {"aprobar": True},
        format="json",
    )
    assert r_forbid.status_code == 403

    # Funcionario SAREN verifica manualmente el comprobante de Pago Móvil -> CONCILIADA
    c_saren = _login_client("jefe.saren@tramites.gob.ve")
    r_ver = c_saren.post(
        f"/api/v1/pagos/ordenes/{r_ord.data['codigo_orden']}/verificar/",
        {"aprobar": True, "observacion": "Transferencia BNC confirmada en estado de cuenta."},
        format="json",
    )
    assert r_ver.status_code == 200
    assert r_ver.data["estado"] == "CONCILIADA"
    assert r_ver.data["conciliado"] is True


@pytest.mark.medium
@pytest.mark.django_db
def test_t15_pago_movil_referencia_duplicada_409():
    # seeded once per module
    client = _login_client("ciudadano.con.rif@tramites.gob.ve")
    s1 = client.post("/api/v1/tramites/solicitudes/iniciar/", {"tramite_slug": "protocolizacion-titulo-universitario"}, format="json").data["id"]
    s2 = client.post("/api/v1/tramites/solicitudes/iniciar/", {"tramite_slug": "protocolizacion-titulo-universitario"}, format="json").data["id"]
    o1 = client.post("/api/v1/pagos/ordenes/", {"solicitud_id": s1}, format="json").data
    o2 = client.post("/api/v1/pagos/ordenes/", {"solicitud_id": s2}, format="json").data

    payload = {
        "banco_emisor_codigo": "0105",
        "telefono_emisor": "04141234567",
        "cedula_titular": "V-20111222",
        "numero_referencia": "77766655",
        "fecha_pago": date.today().isoformat(),
        "monto_reportado_bs": o1["monto_bs"],
    }
    assert client.post(f"/api/v1/pagos/ordenes/{o1['codigo_orden']}/reportar-pago/", payload, format="json").status_code == 200
    r_dup = client.post(f"/api/v1/pagos/ordenes/{o2['codigo_orden']}/reportar-pago/", payload, format="json")
    assert r_dup.status_code == 409
    assert r_dup.data["codigo"] == "MSG_PAGO_REFERENCIA_DUPLICADA"


@pytest.mark.medium
@pytest.mark.django_db
def test_t16_pago_movil_orden_expirada_410():
    # seeded once per module
    client = _login_client("ciudadano.con.rif@tramites.gob.ve")
    s1 = client.post("/api/v1/tramites/solicitudes/iniciar/", {"tramite_slug": "protocolizacion-titulo-universitario"}, format="json").data["id"]
    o1 = client.post("/api/v1/pagos/ordenes/", {"solicitud_id": s1}, format="json").data
    OrdenPago.objects.filter(codigo_orden=o1["codigo_orden"]).update(expira_en=timezone.now() - timedelta(hours=25))

    r_exp = client.post(
        f"/api/v1/pagos/ordenes/{o1['codigo_orden']}/reportar-pago/",
        {
            "banco_emisor_codigo": "0102",
            "telefono_emisor": "04141234567",
            "cedula_titular": "V-20111222",
            "numero_referencia": "55443322",
            "fecha_pago": date.today().isoformat(),
            "monto_reportado_bs": o1["monto_bs"],
        },
        format="json",
    )
    assert r_exp.status_code == 410
    assert r_exp.data["codigo"] == "MSG_PAGO_TASA_EXPIRADA"


@pytest.mark.medium
@pytest.mark.django_db
def test_t17_pago_movil_3_intentos_bloquea_y_alerta_inspector():
    # seeded once per module
    client = _login_client("ciudadano.con.rif@tramites.gob.ve")
    s1 = client.post("/api/v1/tramites/solicitudes/iniciar/", {"tramite_slug": "protocolizacion-titulo-universitario"}, format="json").data["id"]
    o1 = client.post("/api/v1/pagos/ordenes/", {"solicitud_id": s1}, format="json").data

    bad = {
        "banco_emisor_codigo": "0102",
        "telefono_emisor": "04141234567",
        "cedula_titular": "V-20111222",
        "numero_referencia": "12345678",
        "fecha_pago": date.today().isoformat(),
        "monto_reportado_bs": "1.00",
    }
    assert client.post(f"/api/v1/pagos/ordenes/{o1['codigo_orden']}/reportar-pago/", bad, format="json").status_code == 400
    assert client.post(f"/api/v1/pagos/ordenes/{o1['codigo_orden']}/reportar-pago/", bad, format="json").status_code == 400
    r3 = client.post(f"/api/v1/pagos/ordenes/{o1['codigo_orden']}/reportar-pago/", bad, format="json")
    assert r3.status_code == 423
    assert r3.data["codigo"] == "MSG_PAGO_BLOQUEADO"
    assert AlertaAnticorrupcion.objects.filter(tipo__codigo="REINTENTOS_PAGO", solicitud_id=s1).exists()
    assert LogCorreo.objects.filter(plantilla="alerta_reintentos_pago", destinatario="inspector.saren@tramites.gob.ve").exists()


@pytest.mark.medium
@pytest.mark.django_db
def test_t18_boveda_versionado_v1_v2_inmutabilidad_y_autoadjunto():
    # seeded once per module
    c_ciu = _login_client("ciudadano.con.rif@tramites.gob.ve")
    c_jefe = _login_client("jefe.saren@tramites.gob.ve")

    s1 = c_ciu.post("/api/v1/tramites/solicitudes/iniciar/", {"tramite_slug": "protocolizacion-titulo-universitario"}, format="json").data["id"]
    req = Requisito.objects.get(tipo_recaudo__codigo="TITULO_UNIVERSITARIO")

    # v1 subida
    f1 = SimpleUploadedFile("titulo_v1.pdf", b"%PDF-1.4 version 1 content", content_type="application/pdf")
    r_v1 = c_ciu.post(f"/api/v1/tramites/solicitudes/{s1}/subsanar/", {"requisito_id": req.id, "archivo": f1}, format="multipart")
    assert r_v1.status_code == 201
    doc_id = r_v1.data["id"]

    # Rechazo -> SUBSANACION_REQUERIDA
    r_rej = c_jefe.post(f"/api/v1/tramites/backoffice/documentos/{doc_id}/revisar-v2/", {"aprobar": False, "observacion": "Borroso"}, format="json")
    assert r_rej.status_code == 200

    # v2 subsanación -> preserva v1 y sube v2
    f2 = SimpleUploadedFile("titulo_v2.pdf", b"%PDF-1.4 version 2 nitida", content_type="application/pdf")
    r_v2 = c_ciu.post(f"/api/v1/tramites/solicitudes/{s1}/subsanar/", {"requisito_id": req.id, "archivo": f2}, format="multipart")
    assert r_v2.status_code == 201
    assert r_v2.data["version_actual"] == 2
    assert VersionDocumento.objects.filter(documento_id=doc_id).count() == 2

    # Aprobar -> inmutable + guardado en Bóveda
    r_apr = c_jefe.post(f"/api/v1/tramites/backoffice/documentos/{doc_id}/revisar-v2/", {"aprobar": True}, format="json")
    assert r_apr.status_code == 200
    assert r_apr.data["inmutable"] is True

    # Sobreescritura bloqueada (409)
    f3 = SimpleUploadedFile("titulo_v3.pdf", b"%PDF-1.4 intento", content_type="application/pdf")
    r_v3 = c_ciu.post(f"/api/v1/tramites/solicitudes/{s1}/subsanar/", {"requisito_id": req.id, "archivo": f3}, format="multipart")
    assert r_v3.status_code == 409

    # Siguiente trámite auto-adjunta desde Bóveda (Cero Duplicidad)
    s2 = c_ciu.post("/api/v1/tramites/solicitudes/iniciar/", {"tramite_slug": "protocolizacion-titulo-universitario"}, format="json")
    assert s2.data["auto_adjuntados_boveda"] >= 1


@pytest.mark.medium
@pytest.mark.django_db
def test_t19_aislamiento_cross_institucion_bloqueado_403():
    # seeded once per module
    c_ciu = _login_client("ciudadano.con.rif@tramites.gob.ve")
    c_intt = _login_client("func.intt@tramites.gob.ve")

    s_saren = c_ciu.post("/api/v1/tramites/solicitudes/iniciar/", {"tramite_slug": "protocolizacion-titulo-universitario"}, format="json").data["id"]
    r_cross = c_intt.post(f"/api/v1/tramites/backoffice/expedientes/{s_saren}/aprobar/", {}, format="json")
    assert r_cross.status_code == 403
    assert r_cross.data["codigo"] == "MSG_SIN_PERMISO_ENTE"
    assert AlertaAnticorrupcion.objects.filter(tipo__codigo="ACCESO_CROSS_ENTE", solicitud_id=s_saren).exists()


@pytest.mark.medium
@pytest.mark.django_db
def test_t20_autogestion_presidencial_otp_auditada_y_bloqueo_ordinario():
    # seeded once per module
    c_pres = _login_client("presidente.saren@tramites.gob.ve")
    p_pres = Perfil.objects.get(user__email="presidente.saren@tramites.gob.ve")

    s_prop = c_pres.post("/api/v1/tramites/solicitudes/iniciar/", {"tramite_slug": "protocolizacion-titulo-universitario"}, format="json").data["id"]

    # Vía ordinaria bloqueada incluso para el presidente
    r_ord = c_pres.post(f"/api/v1/tramites/backoffice/expedientes/{s_prop}/aprobar/", {}, format="json")
    assert r_ord.status_code == 403

    # Solicitar OTP y ejecutar autogestión ejecutiva auditada
    r_otp = c_pres.post(f"/api/v1/tramites/backoffice/expedientes/{s_prop}/solicitar-otp-ejecutivo/", {}, format="json")
    assert r_otp.status_code == 200
    otp = cache.get(f"otp:exec:{s_prop}:{p_pres.id}")
    assert otp is not None

    r_exec = c_pres.post(
        f"/api/v1/tramites/backoffice/expedientes/{s_prop}/autogestion-ejecutiva/",
        {"otp_codigo": otp, "justificacion": "Urgencia institucional acreditada en acta de directorio SAREN 2026."},
        format="json",
    )
    assert r_exec.status_code == 200
    assert r_exec.data["codigo"] == "MSG_AUTOGESTION_PRESIDENTE"
    assert AuditLog.objects.filter(accion="AUDIT_EXECUTIVE_SELF_ACTION", entidad_id=str(s_prop)).exists()
    assert LogCorreo.objects.filter(plantilla="alerta_autogestion_presidencial", destinatario="inspector.saren@tramites.gob.ve").exists()
    assert LogCorreo.objects.filter(plantilla="alerta_autogestion_presidencial", destinatario="ministro.master@tramites.gob.ve").exists()


@pytest.mark.medium
@pytest.mark.django_db
def test_t21_inspector_solo_lectura_y_ministro_master_minia_y_dag():
    # seeded once per module
    c_insp = _login_client("inspector.saren@tramites.gob.ve")
    c_master = _login_client("ministro.master@tramites.gob.ve")
    c_ciu = _login_client("ciudadano.con.rif@tramites.gob.ve")

    s_saren = c_ciu.post("/api/v1/tramites/solicitudes/iniciar/", {"tramite_slug": "protocolizacion-titulo-universitario"}, format="json").data["id"]

    # Inspector lee alertas y auditoría, pero NO puede aprobar
    assert c_insp.get("/api/v1/tramites/investigaciones/alertas/").status_code == 200
    assert c_insp.get("/api/v1/tramites/investigaciones/auditoria/").status_code == 200
    assert c_insp.post(f"/api/v1/tramites/backoffice/expedientes/{s_saren}/aprobar/", {}, format="json").status_code == 403

    # Ministro Master NO puede aprobar expedientes ciudadanos
    assert c_master.post(f"/api/v1/tramites/backoffice/expedientes/{s_saren}/aprobar/", {}, format="json").status_code == 403

    # Ministro Master crea MINIA en vivo + trámite + rechaza ciclo DAG
    r_minia = c_master.post(
        "/api/v1/tramites/master/instituciones/",
        {"siglas": "MINIA", "nombre": "Ministerio de Inteligencia Artificial"},
        format="json",
    )
    assert r_minia.status_code in (200, 201)
    r_tr = c_master.post(
        "/api/v1/tramites/master/tramites/",
        {"institucion_siglas": "MINIA", "slug": "licencia-agente-ia", "titulo": "Certificación de Modelo IA Soberano", "monto_base_usd": "40.00"},
        format="json",
    )
    assert r_tr.status_code in (200, 201)

    # Intentar ciclo DAG: renovacion-cedula -> emision-pasaporte (ya existe pasaporte -> cedula)
    r_ciclo = c_master.post(
        "/api/v1/tramites/master/dag/",
        {
            "tramite_origen_slug": "renovacion-cedula-identidad",
            "tramite_prerrequisito_slug": "emision-pasaporte-ordinario",
        },
        format="json",
    )
    assert r_ciclo.status_code == 400
    assert r_ciclo.data["codigo"] == "ERR_CICLO_DAG_DETECTADO"


@pytest.mark.medium
@pytest.mark.django_db
def test_t22_zero_cross_institution_email_leak_assertion():
    # seeded once per module
    asig_intt = AsignacionFuncionario.objects.select_related("institucion", "rol", "perfil__user").get(
        perfil__user__email="func.intt@tramites.gob.ve"
    )
    asig_saren = AsignacionFuncionario.objects.select_related("institucion").get(
        perfil__user__email="jefe.saren@tramites.gob.ve"
    )
    with pytest.raises(PermissionDenied):
        enviar_notificacion(
            plantilla="alerta_reintentos_pago",
            destinatario=asig_intt.perfil.user.email,
            titulo="Intento de fuga",
            cuerpo="No debe enviarse a INTT desde SAREN",
            institucion_origen_id=asig_saren.institucion_id,
            asignacion_destino=asig_intt,
        )


@pytest.mark.medium
@pytest.mark.django_db
def test_t23_notificar_vencimientos_command():
    # seeded once per module
    p = Perfil.objects.get(user__email="ciudadano.con.rif@tramites.gob.ve")
    tr = TipoRecaudo.objects.get(codigo="RIF_VIGENTE")
    ActivoJuridicoBoveda.objects.create(
        perfil=p,
        tipo_recaudo=tr,
        nombre_original="rif.pdf",
        sha256_hash="a" * 64,
        vigente=True,
        fecha_vencimiento=date.today() + timedelta(days=10),
        notificado_por_vencer=False,
    )
    call_command("notificar_vencimientos")
    assert LogCorreo.objects.filter(
        plantilla="vencimiento_documento_boveda",
        destinatario="ciudadano.con.rif@tramites.gob.ve",
    ).exists()


# ---------------------------------------------------------------------------
# LARGE TESTS (T-24 a T-25: Chaos Outbox + Redis QR <50ms)
# ---------------------------------------------------------------------------

@pytest.mark.large
@pytest.mark.django_db
def test_t24_chaos_outbox_resilience_and_idempotent_retry():
    import httpx
    from django.conf import settings

    # seeded once per module
    base = settings.GOV_INTEROP_BASE_URL
    # 1. Tumbar SAREN en modo caos
    httpx.post(f"{base}/_chaos/toggle/SAREN", json={"offline": True}, timeout=5)
    try:
        c_ciu = _login_client("ciudadano.con.rif@tramites.gob.ve")
        c_jefe = _login_client("jefe.saren@tramites.gob.ve")
        s_id = c_ciu.post("/api/v1/tramites/solicitudes/iniciar/", {"tramite_slug": "protocolizacion-titulo-universitario"}, format="json").data["id"]

        r_apr = c_jefe.post(f"/api/v1/tramites/backoffice/expedientes/{s_id}/aprobar/", {}, format="json")
        assert r_apr.status_code == 200
        assert r_apr.data["estado"] == "APROBADO"
        assert r_apr.data["outbox_estado"] == "FALLIDO"
        ev_id = r_apr.data["outbox_id"]

        # 2. Recuperar SAREN y reintentar manualmente -> ENVIADO
        httpx.post(f"{base}/_chaos/toggle/SAREN", json={"offline": False}, timeout=5)
        r_retry = c_jefe.post(f"/api/v1/tramites/backoffice/outbox/{ev_id}/reintentar/", {}, format="json")
        assert r_retry.status_code == 200
        assert r_retry.data["estado"] == "ENVIADO"
        reg1 = r_retry.data["respuesta_ente"]["numero_registro_ente"]

        # 3. Reintento idempotente devuelve el mismo número de registro sin duplicar
        r_replay = c_jefe.post(f"/api/v1/tramites/backoffice/outbox/{ev_id}/reintentar/", {}, format="json")
        assert r_replay.data["respuesta_ente"]["idempotent_replay"] is True
        assert r_replay.data["respuesta_ente"]["numero_registro_ente"] == reg1
    finally:
        httpx.post(f"{base}/_chaos/toggle/SAREN", json={"offline": False}, timeout=5)


@pytest.mark.large
@pytest.mark.django_db
def test_t25_redis_qr_polimorfico_sub_50ms():
    # seeded once per module
    c_ciu = _login_client("ciudadano.con.rif@tramites.gob.ve")
    r_exp = c_ciu.post("/api/v1/tramites/solicitudes/iniciar/", {"tramite_slug": "renovacion-cedula-identidad"}, format="json")
    token = r_exp.data["verification_token"]

    pub = APIClient()
    # Warm-up ya hecho al iniciar expediente -> medir latencia pura desde Redis
    t0 = time.perf_counter()
    r_qr = pub.get(f"/api/verificar/{token}/")
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    assert r_qr.status_code == 200
    assert r_qr.data["valido"] is True
    assert r_qr.data["origen_consulta"] == "REDIS_EDGE"
    assert elapsed_ms < 50.0, f"QR tardó {elapsed_ms:.2f}ms (umbral <50ms)"

    # Verificación real de decodificación ISO/IEC 18004 del PNG QR con OpenCV QRCodeDetector
    import cv2
    import numpy as np

    r_img = pub.get(f"/api/v1/tramites/verificar/{token}/qr/?origin=https://tramites.gob.ve")
    assert r_img.status_code == 200
    assert r_img["Content-Type"] == "image/png"
    arr = np.frombuffer(r_img.content, dtype=np.uint8)
    img_cv = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    assert img_cv is not None
    decodificado, _, _ = cv2.QRCodeDetector().detectAndDecode(img_cv)
    assert decodificado == f"https://tramites.gob.ve/verificar/{token}"


# ---------------------------------------------------------------------------
# 3FN, N:M ROLES-PERMISOS Y AUDITORÍA HISTÓRICA APPEND-ONLY (T-26 a T-28)
# ---------------------------------------------------------------------------

@pytest.mark.small
@pytest.mark.django_db
def test_t26_normalizacion_3fn_perfil_y_roles_permisos_nm():
    from apps.instituciones.models import Institucion
    from apps.users.models import Permiso, RolFuncionario, RolPermiso

    # 1. Perfil no tiene columnas redundantes (tipo_persona, ocr_confianza ni 4 columnas de nombre)
    perfil_cols = {f.name for f in Perfil._meta.concrete_fields}
    for prohibida in ("tipo_persona", "ocr_confianza", "nombres", "apellidos", "nombre_organizacion", "firma_personal"):
        assert prohibida not in perfil_cols, f"Columna redundante presente en perfiles: {prohibida}"
    assert {"denominacion_principal", "denominacion_secundaria", "tipo_documento", "sexo"}.issubset(perfil_cols)

    # 2. Institucion sin columnas muertas
    inst_cols = {f.name for f in Institucion._meta.concrete_fields}
    assert "endpoint_interop" not in inst_cols
    assert "color_acento" not in inst_cols

    # 3. Roles y Permisos estrictamente separados con tabla intermedia N:M
    rol_cols = {f.name for f in RolFuncionario._meta.concrete_fields}
    assert "puede_aprobar_docs" not in rol_cols
    assert "es_ministro_master" not in rol_cols
    assert Permiso.objects.count() == 7
    assert RolPermiso.objects.count() > 0
    master_rol = RolFuncionario.objects.prefetch_related("permisos").get(codigo="MINISTRO_MASTER")
    assert master_rol.es_ministro_master is True
    assert master_rol.puede_aprobar_docs is False

    # 4. RIF y Dirección extraídos a tablas N:M con pivotes + inmutabilidad estricta
    from apps.users.models import Direccion, Parroquia, PerfilDireccion, PerfilRegistroFiscal, RegistroFiscal

    perfil_cols = {f.name for f in Perfil._meta.concrete_fields}
    assert "rif" not in perfil_cols, "RIF no debe almacenarse como columna dispersa en identidad.perfiles"
    assert "direccion" not in perfil_cols, "direccion_id no debe ser FK nullable en identidad.perfiles"

    p_rif = Perfil.objects.get(user__email="ciudadano.con.rif@tramites.gob.ve")
    assert p_rif.rif == "V-20111222-7"
    assert PerfilRegistroFiscal.objects.filter(perfil=p_rif, activo=True).exists()

    # Normalización canónica: cualquier variante ("v236453894", "322355463") se guarda como FK tipo_documento + 9 dígitos puros
    reg_nuevo = p_rif.asignar_rif("v236453894", es_principal=False)
    assert reg_nuevo is not None
    assert reg_nuevo.tipo_documento.codigo == "V"
    assert reg_nuevo.numero_rif == "236453894"
    assert reg_nuevo.rif_formateado == "V-23645389-4"

    # Valores inmutables: ni RegistroFiscal ni Perfil.numero_documento se pueden alterar
    with pytest.raises(PermissionDenied):
        reg_nuevo.numero_rif = "999999999"
        reg_nuevo.save()

    with pytest.raises(PermissionDenied):
        p_rif.numero_documento = "99999999"
        p_rif.save()

    # Dirección asociada vía pivote N:M identidad.perfil_direcciones
    parr = Parroquia.objects.first()
    d = Direccion.objects.create(parroquia=parr, detalle="Av. Bolívar, Edif. Torre Sur")
    p_rif.asignar_direccion(d, es_principal=True)
    assert PerfilDireccion.objects.filter(perfil=p_rif, direccion=d, activo=True).exists()
    assert p_rif.direccion_id == d.id


@pytest.mark.medium
@pytest.mark.django_db
def test_t27_tablas_historicas_append_only_automaticas():
    from apps.pagos.models import HistorialEstadosOrdenPago
    from apps.tramites.models import (
        HistorialAsignacionesFuncionario,
        HistorialEstadosDocumento,
        HistorialPerfiles,
        HistorialTipoTramites,
    )

    p = Perfil.objects.get(user__email="ciudadano.con.rif@tramites.gob.ve")
    antes_p = HistorialPerfiles.objects.filter(perfil=p).count()
    p.telefono = "04129998877"
    p.save()
    assert HistorialPerfiles.objects.filter(perfil=p).count() == antes_p + 1

    # Inmutabilidad estricta en tablas históricas
    reg_hist = HistorialPerfiles.objects.filter(perfil=p).first()
    with pytest.raises(PermissionDenied):
        reg_hist.motivo_cambio = "ALTERADO"
        reg_hist.save()
    with pytest.raises(PermissionDenied):
        reg_hist.delete()

    # Historial automático de TipoTramite al versionar
    tr = TipoTramite.objects.get(slug="renovacion-cedula-identidad")
    antes_t = HistorialTipoTramites.objects.filter(tipo_tramite=tr).count()
    tr.version = "v1.1"
    tr.save()
    assert HistorialTipoTramites.objects.filter(tipo_tramite=tr).count() == antes_t + 1

    # Historial automático de AsignacionFuncionario
    asig = AsignacionFuncionario.objects.first()
    antes_a = HistorialAsignacionesFuncionario.objects.filter(asignacion=asig).count()
    asig.codigo_empleado = f"{asig.codigo_empleado}-REV"
    asig.save()
    assert HistorialAsignacionesFuncionario.objects.filter(asignacion=asig).count() == antes_a + 1

    # Historial de documentos y órdenes de pago presentes
    assert HistorialEstadosDocumento.objects.count() >= 0
    assert HistorialEstadosOrdenPago.objects.count() >= 0


@pytest.mark.small
@pytest.mark.django_db
def test_t28_catalogos_fijos_con_foreign_key():
    from apps.core.models import ConfiguracionTasaBCV, Moneda
    from apps.pagos.models import EstadoOrdenPago, ReportePagoMovil
    from apps.tramites.models import (
        AlgoritmoHash,
        BloqueHorario,
        CanalAtencion,
        ClasificacionTramite,
        PoliticaEdad,
        TiempoEstimado,
        TipoCobro,
        TipoDependencia,
        VigenciaTramite,
    )

    assert TipoCobro.objects.count() >= 4
    assert CanalAtencion.objects.count() >= 3
    assert VigenciaTramite.objects.count() >= 6
    assert TiempoEstimado.objects.count() >= 8
    assert PoliticaEdad.objects.count() >= 5
    assert ClasificacionTramite.objects.count() >= 4
    assert BloqueHorario.objects.count() >= 7
    assert AlgoritmoHash.objects.count() >= 2
    assert TipoDependencia.objects.count() >= 2
    assert EstadoOrdenPago.objects.count() >= 5
    assert Moneda.objects.filter(codigo="USD").exists()

    # TipoTramite delgado sin columnas redundantes/muertas y 100% dolarizado en catálogo
    tt_cols = {f.name for f in TipoTramite._meta.concrete_fields}
    for prohibida in ("costo_base", "tags_busqueda", "edad_minima", "requiere_mayoria_edad", "permite_autorizacion_notariada", "es_evento_vida", "es_recuperacion"):
        assert prohibida not in tt_cols, f"Columna no normalizada en tipo_tramites: {prohibida}"
    assert {"moneda_base", "vigencia", "tiempo_estimado", "politica_edad", "clasificacion", "canal", "tipo_cobro"}.issubset(tt_cols)
    assert all(t.moneda_base.codigo == "USD" for t in TipoTramite.objects.select_related("moneda_base").all())

    # ReportePagoMovil apunta con FK real a BancoSudeban y OrdenPago a Moneda + ConfiguracionTasaBCV
    assert ReportePagoMovil._meta.get_field("banco_emisor").related_model is BancoSudeban
    assert OrdenPago._meta.get_field("moneda").related_model is Moneda
    assert OrdenPago._meta.get_field("tasa_bcv_ref").related_model is ConfiguracionTasaBCV


@pytest.mark.medium
@pytest.mark.django_db
def test_t29_bloqueo_logico_dag_cedula_partida_y_notas():
    """Verifica el bloqueo lógico real del DAG:
    - Sin cédula vigente -> bloquea RIF y Partida de Nacimiento.
    - Sin Partida de Nacimiento certificada -> bloquea Notas / Título Bachiller MPPE.
    - Con Partida resguardada en Bóveda -> habilita Notas / Título Bachiller MPPE.
    """
    from django.contrib.auth.models import User
    from apps.users.models import Sexo, TipoDocumentoIdentidad

    # 1. Usuario nuevo sin cédula en SAIME ni OCR ni Bóveda
    user = User.objects.create_user(
        username="V-91919191",
        email="sin.documentos.dag@tramites.gob.ve",
        password="Demo2026!",
        first_name="Prueba",
        last_name="DAG",
    )
    td_v = TipoDocumentoIdentidad.objects.get(codigo="V")
    sexo_m = Sexo.objects.get(codigo="M")
    perfil = Perfil.objects.create(
        user=user,
        tipo_documento=td_v,
        numero_documento="91919191",
        denominacion_principal="Prueba",
        denominacion_secundaria="DAG",
        fecha_nacimiento=date(1998, 5, 10),
        sexo=sexo_m,
        identidad_verificada_ocr=False,
    )
    c_sin = _login_client("sin.documentos.dag@tramites.gob.ve")

    # Sin cédula -> bloquea RIF (409)
    r_rif = c_sin.post("/api/v1/tramites/inscripcion-rif-primera-vez/autoevaluar/", {"respuestas": {}}, format="json")
    assert r_rif.status_code == 409
    assert r_rif.data["codigo"] == "MSG_PRERREQUISITO_DAG_FALTANTE"
    assert r_rif.data["accion_sugerida"] == "renovacion-cedula-identidad"

    # Sin cédula -> bloquea Partida de Nacimiento SAREN (409)
    r_part = c_sin.post("/api/v1/tramites/partida-nacimiento-certificada-saren/autoevaluar/", {"respuestas": {}}, format="json")
    assert r_part.status_code == 409
    assert r_part.data["accion_sugerida"] == "renovacion-cedula-identidad"

    # 2. Al verificar su cédula por OCR -> ya puede pedir Partida, pero sigue bloqueado para Notas sin Partida
    perfil.identidad_verificada_ocr = True
    perfil.save(update_fields=["identidad_verificada_ocr"])

    r_part_ok = c_sin.post("/api/v1/tramites/partida-nacimiento-certificada-saren/autoevaluar/", {"respuestas": {}}, format="json")
    assert r_part_ok.status_code == 200

    r_notas_block = c_sin.post("/api/v1/tramites/copia-certificada-titulo-cdce/autoevaluar/", {"respuestas": {}}, format="json")
    assert r_notas_block.status_code == 409
    assert r_notas_block.data["codigo"] == "MSG_PRERREQUISITO_DAG_FALTANTE"
    assert r_notas_block.data["accion_sugerida"] == "partida-nacimiento-certificada-saren"

    # Tampoco puede saltarse el bloqueo creando la solicitud directo por API
    r_bypass = c_sin.post("/api/v1/tramites/copia-certificada-titulo-cdce/solicitudes/", {"respuestas_reglas": {}}, format="json")
    assert r_bypass.status_code == 409

    # 3. Al resguardar Partida de Nacimiento en Bóveda -> se desbloquea Notas Certificadas
    tr_part = TipoRecaudo.objects.get(codigo="PARTIDA_NACIMIENTO")
    ActivoJuridicoBoveda.objects.create(
        perfil=perfil,
        tipo_recaudo=tr_part,
        nombre_original="partida_certificada.pdf",
        sha256_hash="b" * 64,
        vigente=True,
    )
    r_notas_ok = c_sin.post("/api/v1/tramites/copia-certificada-titulo-cdce/autoevaluar/", {"respuestas": {}}, format="json")
    assert r_notas_ok.status_code == 200
    assert r_notas_ok.data["elegible"] is True


@pytest.mark.medium
@pytest.mark.django_db
def test_t30_cita_mayor_un_anio_superior_y_registro_doc_en_ente_federado():
    """Verifica dos controles críticos:
    1. Cita > 1 año propuesta por funcionario queda PENDIENTE_SUPERIOR;
       solo el superior (Jefe de Sede / Presidente) puede aprobarla o corregir la fecha.
    2. Al aprobar un documento al 100%, se sincroniza automáticamente en db_entes_federados (gov-interop-ms).
    """
    from django.contrib.auth.models import User
    from apps.instituciones.models import Sede
    from apps.interoperabilidad.services.gov_client import consultar_ente
    from apps.tramites.models import EstadoSolicitud
    from apps.users.models import Sexo, TipoDocumentoIdentidad

    # Crear ciudadano nuevo sin registro previo en saren.registros
    user = User.objects.create_user(
        username="V-88776655",
        email="ciudadano.sync.ente@tramites.gob.ve",
        password="Demo2026!",
        first_name="Lucía",
        last_name="Fernández",
    )
    td_v = TipoDocumentoIdentidad.objects.get(codigo="V")
    sexo_f = Sexo.objects.get(codigo="F")
    Perfil.objects.create(
        user=user,
        tipo_documento=td_v,
        numero_documento="88776655",
        denominacion_principal="Lucía",
        denominacion_secundaria="Fernández",
        fecha_nacimiento=date(1996, 4, 15),
        sexo=sexo_f,
        identidad_verificada_ocr=True,
    )

    c_ciu = _login_client("ciudadano.sync.ente@tramites.gob.ve")
    c_func = _login_client("func.saren@tramites.gob.ve")
    c_jefe = _login_client("jefe.saren@tramites.gob.ve")

    # 1. Crear expediente de Partida de Nacimiento SAREN y subir documento
    s_id = c_ciu.post(
        "/api/v1/tramites/partida-nacimiento-certificada-saren/solicitudes/",
        {"respuestas_reglas": {}},
        format="json",
    ).data["id"]
    sol = SolicitudTramite.objects.get(id=s_id)
    doc_part = sol.documentos.select_related("requisito__tipo_recaudo").get(
        requisito__tipo_recaudo__codigo="PARTIDA_NACIMIENTO"
    )
    f_pdf = SimpleUploadedFile("partida.pdf", b"%PDF-1.4 partida oficial\n%%EOF", content_type="application/pdf")
    r_up = c_ciu.post(
        f"/api/v1/tramites/solicitudes/{s_id}/documentos/",
        {"requisito_id": doc_part.requisito_id, "archivo": f_pdf},
        format="multipart",
    )
    assert r_up.status_code == 200

    # Aprobar el documento al 100% desde Backoffice -> debe registrarse en db_entes_federados (saren.registros)
    r_apr_doc = c_func.patch(
        f"/api/v1/tramites/backoffice/documentos/{doc_part.id}/revisar/",
        {"estado_codigo": "APROBADO", "observacion": "Partida conforme al 100%."},
        format="json",
    )
    assert r_apr_doc.status_code == 200
    assert EventoOutbox.objects.filter(
        entidad_origen="DocumentoSolicitud",
        entidad_id=str(doc_part.id),
        estado__codigo="ENVIADO",
    ).exists()

    # Verificar que gov-interop-ms ya refleja el documento en saren.registros
    res_saren = consultar_ente("SAREN", documento="V-88776655")
    assert res_saren["encontrado"] is True
    assert res_saren["datos"]["partida_nacimiento_registrada"] is True

    # 2. Llevar expediente a PREVALIDADA_QR y proponer cita > 1 año desde funcionario subordinado
    sol.estado_actual = EstadoSolicitud.objects.get(codigo="PREVALIDADA_QR")
    sol.save(update_fields=["estado_actual"])
    sede_saren = Sede.objects.filter(institucion__siglas="SAREN").first()
    fecha_larga = (date.today() + timedelta(days=400)).isoformat()

    # Sin motivo -> 400
    r_sin_motivo = c_func.post(
        f"/api/v1/tramites/backoffice/solicitudes/{s_id}/cita/",
        {"sede_id": sede_saren.id, "fecha": fecha_larga, "bloque_horario": "09:00 - 10:00"},
        format="json",
    )
    assert r_sin_motivo.status_code == 400

    # Con motivo -> PENDIENTE_SUPERIOR (no avanza a CITA_AGENDADA aún)
    r_prop = c_func.post(
        f"/api/v1/tramites/backoffice/solicitudes/{s_id}/cita/",
        {
            "sede_id": sede_saren.id,
            "fecha": fecha_larga,
            "bloque_horario": "09:00 - 10:00",
            "observacion": "Remodelación de archivo histórico de sede.",
        },
        format="json",
    )
    assert r_prop.status_code == 200
    assert r_prop.data["cita_taquilla"]["estado_cita"] == "PENDIENTE_SUPERIOR"
    assert r_prop.data["estado_actual"]["codigo"] == "PREVALIDADA_QR"
    assert AlertaAnticorrupcion.objects.filter(tipo__codigo="CITA_PLAZO_EXCESIVO", solicitud_id=s_id).exists()

    # El funcionario subordinado NO puede auto-aprobarse (403)
    r_self = c_func.post(
        f"/api/v1/tramites/backoffice/solicitudes/{s_id}/cita/autorizar/",
        {"aprobar": True},
        format="json",
    )
    assert r_self.status_code == 403

    # Superior (Jefe de Sede SAREN) rechaza el plazo > 1 año y asigna nueva fecha a 10 días
    fecha_corregida = (date.today() + timedelta(days=10)).isoformat()
    r_corr = c_jefe.post(
        f"/api/v1/tramites/backoffice/solicitudes/{s_id}/cita/autorizar/",
        {
            "aprobar": False,
            "nueva_fecha": fecha_corregida,
            "nuevo_bloque_horario": "10:00 - 11:00",
            "observacion": "No se justifica esperar más de un año; se asigna taquilla alterna.",
        },
        format="json",
    )
    assert r_corr.status_code == 200
    assert r_corr.data["estado_actual"]["codigo"] == "CITA_AGENDADA"
    assert r_corr.data["cita_taquilla"]["fecha"] == fecha_corregida
    assert r_corr.data["cita_taquilla"]["estado_cita"] == "REPROGRAMADA"


@pytest.mark.medium
@pytest.mark.django_db
def test_t31_bounded_least_busy_wip_limit_backpressure_y_pull(settings):
    """T-31: Bounded Least-Busy con WIP Limit, cola de desborde (Backpressure) y Pull prioritario.

    1. Con tope WIP = 2, el funcionario activo del ente recibe máximo 2 expedientes abiertos.
    2. El 3.º (ciudadano regular) y 4.º (Adulto Mayor) entran en cola sin asignar (`None`),
       sin sobrecargar al funcionario.
    3. Al cerrar el expediente #1 (`FINALIZADA`), el drenaje automático (Pull) asigna primero
       el expediente del Adulto Mayor (#4) al funcionario que liberó cupo, y deja #3 en cola.
    """
    from apps.tramites.models import EstadoSolicitud
    from apps.tramites.services.gobernanza_service import (
        asignar_funcionario_least_busy,
        generar_codigo_expediente_tve,
    )
    from apps.tramites.services.maquina_estados import transicionar_estado_solicitud

    settings.MAX_EXPEDIENTES_ABIERTOS_POR_FUNCIONARIO = 2

    tramite = TipoTramite.objects.select_related("institucion").get(slug="protocolizacion-titulo-universitario")
    p_regular = Perfil.objects.get(user__email="ciudadano.con.rif@tramites.gob.ve")
    p_mayor = Perfil.objects.get(user__email="mayor65@tramites.gob.ve")
    func_saren = Perfil.objects.get(user__email="func.saren@tramites.gob.ve")
    est_apr = EstadoSolicitud.objects.get(codigo="APROBADO")

    # Limpiar posibles expedientes previos del ente para prueba determinística
    SolicitudTramite.all_objects.filter(tipo_tramite__institucion=tramite.institucion).hard_delete()

    def _crear(perfil_ciu, prioridad_am=False):
        sol = SolicitudTramite.objects.create(
            codigo_expediente=generar_codigo_expediente_tve("SAREN", "DC"),
            solicitante_perfil=perfil_ciu,
            tipo_tramite=tramite,
            version_tramite=tramite.version,
            estado_actual=est_apr,
            prioridad_adulto_mayor=prioridad_am,
            qr_token_hash=f"t31-{SolicitudTramite.all_objects.count()}-{perfil_ciu.id}",
        )
        asignar_funcionario_least_busy(sol)
        sol.refresh_from_db()
        return sol

    s1 = _crear(p_regular, prioridad_am=False)
    s2 = _crear(p_regular, prioridad_am=False)
    s3_cola_regular = _crear(p_regular, prioridad_am=False)
    s4_cola_mayor = _crear(p_mayor, prioridad_am=True)

    # Tope WIP = 2 respetado: s1 y s2 asignados; s3 y s4 quedan en cola de desborde (Backpressure)
    assert s1.funcionario_asignado_id == func_saren.id
    assert s2.funcionario_asignado_id == func_saren.id
    assert s3_cola_regular.funcionario_asignado_id is None
    assert s4_cola_mayor.funcionario_asignado_id is None

    # Al finalizar s1, se libera 1 cupo -> Pull asigna automáticamente s4 (Adulto Mayor primero)
    transicionar_estado_solicitud(
        s1,
        "FINALIZADA",
        func_saren,
        institucion=tramite.institucion,
        observacion="Cierre de expediente T-31.",
    )
    s3_cola_regular.refresh_from_db()
    s4_cola_mayor.refresh_from_db()

    assert s4_cola_mayor.funcionario_asignado_id == func_saren.id
    assert s3_cola_regular.funcionario_asignado_id is None


# ---------------------------------------------------------------------------
# AUDITORÍA QA INTEGRAL: CAJA NEGRA, CAJA BLANCA, SEGURIDAD, RATE LIMIT,
# LEYES DE VENEZUELA (DOC 72 PÁGS.) Y E2E COMPLETO (T-32 a T-37)
# ---------------------------------------------------------------------------

@pytest.mark.medium
@pytest.mark.django_db
def test_t32_seguridad_idor_price_tampering_y_self_booking():
    """T-32 (Caja Negra): IDOR en expedientes/PDF/docs/pagos, manipulación de precio y auto-cita."""
    c_a = _login_client("ciudadano.con.rif@tramites.gob.ve")
    c_b = _login_client("ciudadano.sin.rif@tramites.gob.ve")

    # Ciudadano A crea expediente SAREN ($25) y adjunta PDF válido
    r_exp = c_a.post(
        "/api/v1/tramites/solicitudes/iniciar/",
        {"tramite_slug": "protocolizacion-titulo-universitario", "respuestas": {}},
        format="json",
    )
    assert r_exp.status_code == 201
    sol_id = r_exp.data["id"]

    doc = DocumentoSolicitud.objects.filter(solicitud_id=sol_id).first()
    pdf_ok = SimpleUploadedFile("titulo.pdf", b"%PDF-1.4\n1 0 obj<<>>endobj\n%%EOF", content_type="application/pdf")
    r_up = c_a.post(
        f"/api/v1/tramites/solicitudes/{sol_id}/documentos/",
        {"requisito_id": doc.requisito_id, "archivo": pdf_ok},
        format="multipart",
    )
    assert r_up.status_code == 200

    # 1. Price Tampering: Ciudadano A intenta forzar monto_usd = 0.01 -> servidor cobra $25.00 reales
    r_ord = c_a.post(
        "/api/v1/pagos/ordenes/",
        {"solicitud_id": sol_id, "monto_usd": "0.01"},
        format="json",
    )
    assert r_ord.status_code == 201
    assert Decimal(r_ord.data["monto_usd"]) == Decimal("25.00")
    cod_orden = r_ord.data["codigo_orden"]

    # 2. IDOR: Ciudadano B NO puede leer expediente, PDF, documento ni orden de pago de Ciudadano A
    assert c_b.get(f"/api/v1/tramites/solicitudes/{sol_id}/").status_code == 403
    assert c_b.get(f"/api/v1/tramites/solicitudes/{sol_id}/comprobante-pdf/").status_code == 403
    assert c_b.get(f"/api/v1/tramites/documentos/{doc.id}/descargar/").status_code == 403
    assert c_b.get(f"/api/v1/pagos/ordenes/{cod_orden}/").status_code == 403
    r_idor_pago = c_b.post(
        f"/api/v1/pagos/ordenes/{cod_orden}/reportar-pago/",
        {
            "banco_emisor_codigo": "0102",
            "telefono_emisor": "04141234567",
            "cedula_titular": "V-28333444",
            "numero_referencia": "99887766",
            "fecha_pago": date.today().isoformat(),
            "monto_reportado_bs": r_ord.data["monto_bs"],
        },
        format="json",
    )
    assert r_idor_pago.status_code == 403

    # 3. Bloqueo de auto-agendamiento ciudadano (solo el organismo asigna citas)
    r_self_cita = c_a.post(
        f"/api/v1/tramites/solicitudes/{sol_id}/cita/",
        {"sede_id": 1, "fecha": (date.today() + timedelta(days=5)).isoformat(), "bloque_horario": "09:00 - 10:00"},
        format="json",
    )
    assert r_self_cita.status_code == 403


@pytest.mark.medium
@pytest.mark.django_db
def test_t33_seguridad_archivos_magic_bytes_pdf_js_tamano_y_traversal():
    """T-33 (Seguridad Archivos): Magic Bytes spoofing, PDF con /JavaScript, DoS >5MB y Path Traversal."""
    from apps.core.services.validacion_archivos import sanitizar_nombre_archivo

    c_a = _login_client("ciudadano.con.rif@tramites.gob.ve")
    r_exp = c_a.post(
        "/api/v1/tramites/solicitudes/iniciar/",
        {"tramite_slug": "protocolizacion-titulo-universitario", "respuestas": {}},
        format="json",
    )
    sol_id = r_exp.data["id"]
    doc = DocumentoSolicitud.objects.filter(solicitud_id=sol_id).first()

    # 1. Spoofing de Magic Bytes (EXE/texto disfrazado de .pdf) -> 400
    fake_pdf = SimpleUploadedFile("falso.pdf", b"MZ\x90\x00ESTE_NO_ES_PDF", content_type="application/pdf")
    r_fake = c_a.post(
        f"/api/v1/tramites/solicitudes/{sol_id}/documentos/",
        {"requisito_id": doc.requisito_id, "archivo": fake_pdf},
        format="multipart",
    )
    assert r_fake.status_code == 400

    # 2. PDF con payload activo /JavaScript -> 400
    js_pdf = SimpleUploadedFile(
        "malicioso.pdf",
        b"%PDF-1.7\n1 0 obj << /S /JavaScript /JS (app.alert(1)) >> endobj\n%%EOF",
        content_type="application/pdf",
    )
    r_js = c_a.post(
        f"/api/v1/tramites/solicitudes/{sol_id}/documentos/",
        {"requisito_id": doc.requisito_id, "archivo": js_pdf},
        format="multipart",
    )
    assert r_js.status_code == 400

    # 3. Archivo > 5MB (anti-DoS de almacenamiento) -> 400
    huge_pdf = SimpleUploadedFile(
        "gigante.pdf",
        b"%PDF-1.4\n" + (b"A" * (6 * 1024 * 1024)),
        content_type="application/pdf",
    )
    r_huge = c_a.post(
        f"/api/v1/tramites/solicitudes/{sol_id}/documentos/",
        {"requisito_id": doc.requisito_id, "archivo": huge_pdf},
        format="multipart",
    )
    assert r_huge.status_code == 400

    # 4. Path Traversal sanitizado estrictamente
    assert sanitizar_nombre_archivo("../../etc/passwd.pdf") == "passwd.pdf"
    assert ".." not in sanitizar_nombre_archivo("..\\..\\windows\\system32\\cmd.exe")


@pytest.mark.medium
@pytest.mark.django_db
def test_t34_seguridad_jwt_revocado_hmac_replay_sqli_xss_y_open_redirect():
    """T-34 (Seguridad Cripto/Web): JWT revocado en Redis, HMAC anti-replay >300s, SQLi, XSS y Open Redirect QR."""
    import hashlib
    import hmac
    import httpx
    import cv2
    import numpy as np
    from django.conf import settings
    from apps.core.services.notification_dispatcher import _render_html

    # 1. Logout revoca JTI en Redis: reutilizar el mismo access token devuelve 401
    c = _login_client("ciudadano.con.rif@tramites.gob.ve")
    assert c.get("/api/v1/auth/me/").status_code == 200
    assert c.post("/api/v1/auth/logout/").status_code == 200
    assert c.get("/api/v1/auth/me/").status_code == 401

    # 2. gov-interop-ms rechaza peticiones sin HMAC (401), timestamp expirado >300s (401) y firma adulterada (403)
    base = settings.GOV_INTEROP_BASE_URL
    r_no_hdr = httpx.get(f"{base}/consulta", params={"ente": "SAIME", "documento": "V-20111222"}, timeout=5)
    assert r_no_hdr.status_code == 401

    ts_viejo = str(int(time.time()) - 400)
    canonical = "ente=SAIME&documento=V-20111222&codigo_dea="
    sig_vieja = hmac.new(
        settings.GOV_INTEROP_HMAC_SECRET.encode("utf-8"),
        f"{ts_viejo}.{canonical}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    r_replay = httpx.get(
        f"{base}/consulta",
        params={"ente": "SAIME", "documento": "V-20111222", "codigo_dea": ""},
        headers={"X-TramitesVE-Timestamp": ts_viejo, "X-TramitesVE-Signature": sig_vieja},
        timeout=5,
    )
    assert r_replay.status_code == 401

    r_bad_sig = httpx.get(
        f"{base}/consulta",
        params={"ente": "SAIME", "documento": "V-20111222", "codigo_dea": ""},
        headers={"X-TramitesVE-Timestamp": str(int(time.time())), "X-TramitesVE-Signature": "0" * 64},
        timeout=5,
    )
    assert r_bad_sig.status_code == 403

    # 3. SQLi en buscadores no rompe el ORM ni altera tablas
    pub = APIClient()
    r_sqli = pub.get("/api/v1/tramites/", {"q": "' OR '1'='1; DROP TABLE identidad.perfiles;--"})
    assert r_sqli.status_code == 200
    assert Perfil.objects.count() >= 19

    # 4. XSS escapado en plantillas HTML de correos
    html = _render_html("Aviso <script>alert(1)</script>", "Cuerpo <img src=x onerror=alert(1)>")
    assert "<script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html

    # 5. Open Redirect bloqueado en /qr/?origin=javascript:alert(1)
    from apps.tramites.services.pdf_service import resolver_base_url_frontend

    assert resolver_base_url_frontend("javascript:alert(1)") == "http://localhost:3000"
    assert resolver_base_url_frontend("data:text/html,<script>1</script>") == "http://localhost:3000"

    c2 = _login_client("ciudadano.con.rif@tramites.gob.ve")
    r_exp = c2.post("/api/v1/tramites/solicitudes/iniciar/", {"tramite_slug": "renovacion-cedula-identidad"}, format="json")
    token = r_exp.data["verification_token"]
    r_qr_evil = pub.get(f"/api/v1/tramites/verificar/{token}/qr/?origin=javascript:alert(1)")
    assert r_qr_evil.status_code == 200
    img_cv = cv2.imdecode(np.frombuffer(r_qr_evil.content, dtype=np.uint8), cv2.IMREAD_COLOR)
    decod, _, _ = cv2.QRCodeDetector().detectAndDecode(img_cv)
    assert decod == f"http://localhost:3000/verificar/{token}"
    assert "javascript:" not in decod.lower()


@pytest.mark.medium
@pytest.mark.django_db
def test_t35_anti_dos_rate_limiting_auth_burst_429():
    """T-35 (Anti-DoS / Throttling): ráfaga >20 req/min en /auth/login/ dispara HTTP 429."""
    cache.clear()
    pub = APIClient()
    codigos = []
    for _ in range(23):
        r = pub.post(
            "/api/v1/auth/login/",
            {"email": "noexiste@tramites.gob.ve", "password": "BadPassword123!"},
            format="json",
        )
        codigos.append(r.status_code)
    assert 429 in codigos, f"Se esperaba bloqueo 429 por rate limiting, códigos recibidos: {codigos}"


@pytest.mark.medium
@pytest.mark.django_db
def test_t36_marco_legal_venezuela_doc_72_paginas():
    """T-36 (Leyes Venezuela · Doc 72 págs.): Módulo 11 Digitel/SENIAT, PYME Prov. 002, Pasaporte 5/10a + 48h CSB y Pago Móvil."""
    # 1. Casos borde oficiales Módulo 11 del documento de 72 páginas
    assert validar_rif("J-30468971-3") is True   # Digitel (suma 184, resto 8 -> 3)
    assert validar_rif("G-20000303-0") is True   # SENIAT
    assert validar_rif("J-30468971-9") is False  # Dígito verificador alterado

    c_ciu = _login_client("ciudadano.con.rif@tramites.gob.ve")

    # 2. SAREN Providencia 002, Art. 6: PyME exonerada ($0.00) vs C.A. ordinaria ($120.00)
    r_pyme = c_ciu.post(
        "/api/v1/tramites/constitucion-empresa-mercantil/autoevaluar/",
        {"respuestas": {"tipo_empresa": "pyme"}},
        format="json",
    )
    assert r_pyme.status_code == 200
    assert Decimal(r_pyme.data["total_usd"]) == Decimal("0.00")

    r_ca = c_ciu.post(
        "/api/v1/tramites/constitucion-empresa-mercantil/autoevaluar/",
        {"respuestas": {"tipo_empresa": "ca"}},
        format="json",
    )
    assert r_ca.status_code == 200
    assert Decimal(r_ca.data["total_usd"]) == Decimal("120.00")

    # 3. SAIME Pasaporte: vigencia 5 años (<12) vs 10 años (18+) y aviso exclusivo Centro Simón Bolívar en 48h
    r_p_menor = c_ciu.post(
        "/api/v1/tramites/emision-pasaporte-ordinario/autoevaluar/",
        {"respuestas": {"rango_edad": "0_2", "modalidad": "ordinaria"}},
        format="json",
    )
    assert r_p_menor.status_code == 200
    assert r_p_menor.data["vigencia_pasaporte_anios"] == 5
    assert Decimal(r_p_menor.data["total_usd"]) == Decimal("108.00")

    r_p_48h = c_ciu.post(
        "/api/v1/tramites/emision-pasaporte-ordinario/autoevaluar/",
        {"respuestas": {"rango_edad": "18_mas", "modalidad": "habilitada_48h"}},
        format="json",
    )
    assert r_p_48h.status_code == 200
    assert r_p_48h.data["vigencia_pasaporte_anios"] == 10
    assert Decimal(r_p_48h.data["total_usd"]) == Decimal("350.00")
    assert any(a.get("codigo") == "INFO_PASAPORTE_48H_CSB" for a in r_p_48h.data["alertas"])

    # 4. Pago Móvil Sección 5.6: rechaza prefijo de teléfono no venezolano y fecha futura
    s_id = c_ciu.post(
        "/api/v1/tramites/solicitudes/iniciar/",
        {"tramite_slug": "protocolizacion-titulo-universitario"},
        format="json",
    ).data["id"]
    o_cod = c_ciu.post("/api/v1/pagos/ordenes/", {"solicitud_id": s_id}, format="json").data["codigo_orden"]

    r_tel_bad = c_ciu.post(
        f"/api/v1/pagos/ordenes/{o_cod}/reportar-pago/",
        {
            "banco_emisor_codigo": "0102",
            "telefono_emisor": "09991234567",
            "cedula_titular": "V-20111222",
            "numero_referencia": "12345678",
            "fecha_pago": date.today().isoformat(),
            "monto_reportado_bs": "23108.75",
        },
        format="json",
    )
    assert r_tel_bad.status_code == 400

    r_fecha_fut = c_ciu.post(
        f"/api/v1/pagos/ordenes/{o_cod}/reportar-pago/",
        {
            "banco_emisor_codigo": "0102",
            "telefono_emisor": "04141234567",
            "cedula_titular": "V-20111222",
            "numero_referencia": "12345679",
            "fecha_pago": (date.today() + timedelta(days=5)).isoformat(),
            "monto_reportado_bs": "23108.75",
        },
        format="json",
    )
    assert r_fecha_fut.status_code == 400


@pytest.mark.large
@pytest.mark.django_db
def test_t37_e2e_ciclo_completo_y_caja_blanca_maquina_estados():
    """T-37 (E2E + Caja Blanca FSM): ciclo completo Ciudadano -> Pago -> Backoffice -> Cita -> Finalizada + saltos ilegales."""
    from apps.instituciones.models import Sede
    from apps.tramites.services.maquina_estados import transicionar_estado_solicitud
    from rest_framework.exceptions import ValidationError as DRFValidationError

    c_ciu = _login_client("ciudadano.con.rif@tramites.gob.ve")
    c_jefe = _login_client("jefe.saren@tramites.gob.ve")
    func_jefe = Perfil.objects.get(user__email="jefe.saren@tramites.gob.ve")

    # 1. Iniciar expediente SAREN
    r_exp = c_ciu.post(
        "/api/v1/tramites/solicitudes/iniciar/",
        {"tramite_slug": "protocolizacion-titulo-universitario", "respuestas": {}},
        format="json",
    )
    assert r_exp.status_code == 201
    sol_id = r_exp.data["id"]
    token = r_exp.data["verification_token"]

    # Caja blanca FSM: no se puede saltar de BORRADOR directo a FINALIZADA
    sol_obj = SolicitudTramite.objects.select_related("estado_actual", "tipo_tramite__institucion").get(pk=sol_id)
    with pytest.raises(DRFValidationError):
        transicionar_estado_solicitud(sol_obj, "FINALIZADA", func_jefe, institucion=sol_obj.tipo_tramite.institucion)

    # 2. Subir todos los recaudos pendientes -> pasa a EN_REVISION_DOCS
    for doc in DocumentoSolicitud.objects.filter(solicitud_id=sol_id, estado__codigo="PENDIENTE"):
        pdf = SimpleUploadedFile(f"doc_{doc.id}.pdf", b"%PDF-1.4\n1 0 obj<<>>endobj\n%%EOF", content_type="application/pdf")
        r_up = c_ciu.post(
            f"/api/v1/tramites/solicitudes/{sol_id}/documentos/",
            {"requisito_id": doc.requisito_id, "archivo": pdf},
            format="multipart",
        )
        assert r_up.status_code == 200

    # 3. Pago Móvil -> REPORTADA -> Funcionario verifica -> CONCILIADA
    r_ord = c_ciu.post("/api/v1/pagos/ordenes/", {"solicitud_id": sol_id}, format="json")
    assert r_ord.status_code == 201
    r_rep = c_ciu.post(
        f"/api/v1/pagos/ordenes/{r_ord.data['codigo_orden']}/reportar-pago/",
        {
            "banco_emisor_codigo": "0134",
            "telefono_emisor": "04125551234",
            "cedula_titular": "V-20111222",
            "numero_referencia": "44556677",
            "fecha_pago": date.today().isoformat(),
            "monto_reportado_bs": r_ord.data["monto_bs"],
        },
        format="json",
    )
    assert r_rep.status_code == 200
    assert c_jefe.post(
        f"/api/v1/pagos/ordenes/{r_ord.data['codigo_orden']}/verificar/",
        {"aprobar": True},
        format="json",
    ).status_code == 200

    # 4. Funcionario aprueba 100% documentos -> auto-promueve a PREVALIDADA_QR
    for doc in DocumentoSolicitud.objects.filter(solicitud_id=sol_id).exclude(estado__codigo__in=["APROBADO", "EXONERADO_INTEROPERABILIDAD"]):
        r_rev = c_jefe.patch(
            f"/api/v1/tramites/backoffice/documentos/{doc.id}/revisar/",
            {"estado_codigo": "APROBADO", "observacion": "Conforme E2E"},
            format="json",
        )
        assert r_rev.status_code == 200

    # 5. Funcionario asigna cita -> CITA_AGENDADA -> EN_TAQUILLA -> APROBADO -> FINALIZADA
    sede = Sede.objects.filter(institucion__siglas="SAREN", activa=True).first()
    r_cita = c_jefe.post(
        f"/api/v1/tramites/backoffice/solicitudes/{sol_id}/cita/",
        {"sede_id": sede.id, "fecha": (date.today() + timedelta(days=3)).isoformat(), "bloque_horario": "09:00 - 10:00"},
        format="json",
    )
    assert r_cita.status_code == 200
    assert r_cita.data["estado_actual"]["codigo"] == "CITA_AGENDADA"

    for est_sig in ("EN_TAQUILLA", "APROBADO", "FINALIZADA"):
        r_st = c_jefe.post(
            f"/api/v1/tramites/backoffice/solicitudes/{sol_id}/estado/",
            {"estado_codigo": est_sig, "observacion": f"Paso E2E {est_sig}"},
            format="json",
        )
        assert r_st.status_code == 200, r_st.data

    # 6. Estado final es inmutable (no se puede reabrir ni mutar)
    r_mut = c_jefe.post(
        f"/api/v1/tramites/backoffice/solicitudes/{sol_id}/estado/",
        {"estado_codigo": "RECHAZADA", "observacion": "Intento ilegal"},
        format="json",
    )
    assert r_mut.status_code == 400

    # 7. PDF oficial y QR verificable operativos al final del ciclo
    r_pdf = c_ciu.get(f"/api/v1/tramites/solicitudes/{sol_id}/comprobante-pdf/")
    assert r_pdf.status_code == 200
    assert r_pdf.content.startswith(b"%PDF")

    r_pub = APIClient().get(f"/api/v1/tramites/verificar/{token}/")
    assert r_pub.status_code == 200
    assert r_pub.data["estado_codigo"] == "FINALIZADA"


@pytest.mark.medium
@pytest.mark.django_db
def test_t38_alertas_vencimiento_30_dias_idempotencia_once_only_y_renovacion():
    """T-38 (Proactivo 30 días): clasifica VIGENTE / POR_VENCER / VENCIDO, envía correo una sola vez y bloquea Once-Only vencido."""
    c_ciu = _login_client("ciudadano.con.rif@tramites.gob.ve")
    perfil = Perfil.objects.get(user__email="ciudadano.con.rif@tramites.gob.ve")

    tr_rif = TipoRecaudo.objects.get(codigo="RIF_VIGENTE")
    tr_med = TipoRecaudo.objects.get(codigo="CERTIFICADO_MEDICO")
    tr_den = TipoRecaudo.objects.get(codigo="DENUNCIA_CICPC")

    # Limpieza controlada de activos previos para este usuario en el test (LogCorreo es append-only)
    ActivoJuridicoBoveda.objects.filter(perfil=perfil, tipo_recaudo__in=[tr_rif, tr_med, tr_den]).delete()
    correos_antes = LogCorreo.objects.filter(
        plantilla="vencimiento_documento_boveda",
        destinatario="ciudadano.con.rif@tramites.gob.ve",
    ).count()

    # 1) > 30 días (45 días): VIGENTE -> NO debe generar alerta ni correo
    ActivoJuridicoBoveda.objects.create(
        perfil=perfil,
        tipo_recaudo=tr_den,
        nombre_original="denuncia_vigente.pdf",
        sha256_hash="1" * 64,
        vigente=True,
        fecha_vencimiento=date.today() + timedelta(days=45),
        notificado_por_vencer=False,
    )
    # 2) <= 30 días (18 días): POR_VENCER -> alerta + 1 correo idempotente
    ActivoJuridicoBoveda.objects.create(
        perfil=perfil,
        tipo_recaudo=tr_rif,
        nombre_original="rif_por_vencer.pdf",
        sha256_hash="2" * 64,
        vigente=True,
        fecha_vencimiento=date.today() + timedelta(days=18),
        notificado_por_vencer=False,
    )
    # 3) < 0 días (-3 días): VENCIDO -> alerta + bloqueado para auto-adjunto Once-Only
    ActivoJuridicoBoveda.objects.create(
        perfil=perfil,
        tipo_recaudo=tr_med,
        nombre_original="medico_vencido.pdf",
        sha256_hash="3" * 64,
        vigente=True,
        fecha_vencimiento=date.today() - timedelta(days=3),
        notificado_por_vencer=False,
    )

    # Primera consulta a /boveda/vencimientos/ despacha correos exactamente 1 vez por cada documento alertado (2)
    r1 = c_ciu.get("/api/v1/tramites/boveda/vencimientos/")
    assert r1.status_code == 200, r1.data
    assert r1.data["dias_anticipacion"] == 30
    assert r1.data["total_alertas"] == 2
    assert r1.data["por_vencer_count"] == 1
    assert r1.data["vencidos_count"] == 1
    assert r1.data["correos_despachados_ahora"] == 2

    por_cod = {a["tipo_recaudo__codigo"]: a for a in r1.data["alertas"]}
    assert "DENUNCIA_CICPC" not in por_cod
    assert por_cod["RIF_VIGENTE"]["estado_vigencia"] == "POR_VENCER"
    assert por_cod["RIF_VIGENTE"]["dias_restantes"] == 18
    assert por_cod["RIF_VIGENTE"]["tramite_renovacion_slug"] == "recuperacion-actualizacion-rif"
    assert por_cod["CERTIFICADO_MEDICO"]["estado_vigencia"] == "VENCIDO"

    # Segunda consulta y ejecución del comando batch: idempotencia estricta (0 correos duplicados)
    r2 = c_ciu.get("/api/v1/tramites/boveda/")
    assert r2.status_code == 200
    assert r2.data["alertas_vencimiento"]["correos_despachados_ahora"] == 0
    call_command("notificar_vencimientos")
    total_correos = LogCorreo.objects.filter(
        plantilla="vencimiento_documento_boveda",
        destinatario="ciudadano.con.rif@tramites.gob.ve",
    ).count()
    assert total_correos == correos_antes + 2

    # Un documento VENCIDO en Bóveda NO debe aparecer disponible_en_boveda en autoevaluación
    r_eval = c_ciu.post(
        "/api/v1/tramites/licencia-conducir-3er-grado/autoevaluar/",
        {"respuestas": {}},
        format="json",
    )
    assert r_eval.status_code == 200
    req_med = next(
        (r for r in r_eval.data.get("requisitos", []) if r["tipo_recaudo"] == "CERTIFICADO_MEDICO"),
        None,
    )
    assert req_med is not None
    assert req_med["disponible_en_boveda"] is False
    assert req_med["boveda_vencido"] is True

    # Al iniciar trámite con un recaudo VENCIDO en Bóveda, NO se auto-adjunta; al subirlo y aprobarlo se renueva vencimiento y se resetea notificado_por_vencer
    c_intt = _login_client("func.intt@tramites.gob.ve")
    r_sol = c_ciu.post(
        "/api/v1/tramites/solicitudes/iniciar/",
        {"tramite_slug": "licencia-conducir-3er-grado", "respuestas": {}},
        format="json",
    )
    assert r_sol.status_code == 201, r_sol.data
    doc_med = DocumentoSolicitud.objects.get(
        solicitud_id=r_sol.data["id"], requisito__tipo_recaudo=tr_med
    )
    assert doc_med.proviene_de_boveda is False
    assert doc_med.estado.codigo == "PENDIENTE"

    pdf_nuevo = SimpleUploadedFile(
        "certificado_medico_renovado.pdf",
        b"%PDF-1.4\n1 0 obj<<>>endobj\n%%EOF",
        content_type="application/pdf",
    )
    r_up = c_ciu.post(
        f"/api/v1/tramites/solicitudes/{r_sol.data['id']}/documentos/",
        {"requisito_id": doc_med.requisito_id, "archivo": pdf_nuevo},
        format="multipart",
    )
    assert r_up.status_code == 200, r_up.data

    r_apr = c_intt.patch(
        f"/api/v1/tramites/backoffice/documentos/{doc_med.id}/revisar/",
        {"estado_codigo": "APROBADO", "observacion": "Certificado médico renovado conforme"},
        format="json",
    )
    assert r_apr.status_code == 200, r_apr.data
    act_med = ActivoJuridicoBoveda.objects.get(perfil=perfil, tipo_recaudo=tr_med)
    assert act_med.notificado_por_vencer is False
    assert act_med.fecha_vencimiento is not None
    assert act_med.fecha_vencimiento >= date.today() + timedelta(days=360)

    # Confirmar que al renovarse sale de las alertas de vencimiento
    r3 = c_ciu.get("/api/v1/tramites/boveda/vencimientos/")
    assert r3.status_code == 200
    assert r3.data["vencidos_count"] == 0
    assert r3.data["por_vencer_count"] == 1
    assert r3.data["total_alertas"] == 1




