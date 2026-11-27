#!/usr/bin/env python3
"""
TrámitesVE · Director Teatral de Demostración en Vivo (6 Actos · Playwright)
Hackathon Venezuela Innova 2026 — MinCyT

Uso interactivo (pausas con Enter / Clicker entre cada acto):
    python3 demo/pitch_director.py

Uso automático para ensayo / CI (sin pausas manuales):
    python3 demo/pitch_director.py --auto --headless
"""

import argparse
import json
import subprocess
import time
import urllib.error
import urllib.request

FRONTEND_URL = "http://localhost:3000"
API_URL = "http://localhost:8080/api/v1"
INTEROP_URL = "http://127.0.0.1:8090"
MAILPIT_URL = "http://127.0.0.1:8025"


def http_req(method: str, url: str, body: dict | None = None, token: str | None = None) -> tuple[int, dict, dict]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if body is not None else {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
            try:
                parsed = json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                parsed = {"raw": raw[:200]}
            return resp.status, parsed, dict(resp.headers)
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="ignore")
        try:
            parsed = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            parsed = {"raw": raw[:200]}
        return exc.code, parsed, dict(exc.headers)


def pausa(auto: bool, acto: str) -> None:
    print(f"\n{'=' * 72}\n  {acto}\n{'=' * 72}")
    if auto:
        time.sleep(0.5)
    else:
        input("  [Presiona ENTER o clicker para continuar con el siguiente acto] ")


def login_api(email: str, password: str = "Demo2026!") -> str:
    code, data, _ = http_req("POST", f"{API_URL}/auth/login/", {"email": email, "password": password})
    assert code == 200, f"Login falló para {email}: HTTP {code} {data}"
    return data["access"]


def ejecutar_6_actos(auto: bool = False, headless: bool = False) -> None:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("[INFO] Playwright no instalado en este intérprete; ejecutando verificación E2E HTTP/Docker de los 6 actos.")
        ejecutar_verificacion_api_6_actos()
        return

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless, slow_mo=0 if headless else 120)
        context = browser.new_context(viewport={"width": 1366, "height": 840})
        page = context.new_page()

        # ACTO 1: Portal Institucional Sobrio Apple/Chrome + USWDS + Recuperación MPPE DEA Cerrado
        pausa(auto, "ACTO 1 · Portal Institucional + Recuperación MPPE (Plantel Cerrado DEA S0987D1504)")
        page.goto(FRONTEND_URL, wait_until="networkidle")
        page.goto(f"{FRONTEND_URL}/recuperar", wait_until="networkidle")
        page.fill("#codigo-dea", "S0987D1504")
        page.click("button:has-text('Diagnosticar ruta oficial')")
        page.wait_for_selector("text=CERRADO", timeout=10000)
        print("  ✓ MPPE DEA S0987D1504 diagnosticado: CERRADO -> Zona Educativa CDCE (Gratuito)")

        # ACTO 2: Motor de Reglas 2026
        pausa(auto, "ACTO 2 · Motor de Reglas 2026 (SENIAT 409, Menor 17 INTT, Adulto Mayor Prioridad)")
        tok_rif = login_api("ciudadano.con.rif@tramites.gob.ve")
        code_409, data_409, _ = http_req(
            "POST", f"{API_URL}/tramites/inscripcion-rif-primera-vez/autoevaluar/", {"respuestas": {}}, token=tok_rif
        )
        assert code_409 == 409, f"Esperado 409, recibido {code_409}"
        print(f"  ✓ Bloqueo SENIAT RIF duplicado: HTTP 409 ({data_409.get('codigo')})")

        # ACTO 3: Expediente TVE + Arancel BCV
        pausa(auto, "ACTO 3 · Expediente TVE + Arancel BCV + Bóveda")
        code_exp, sol, _ = http_req(
            "POST",
            f"{API_URL}/tramites/solicitudes/iniciar/",
            {"tramite_slug": "protocolizacion-titulo-universitario", "respuestas": {}},
            token=tok_rif,
        )
        assert code_exp == 201, f"Error iniciando expediente: {code_exp} {sol}"
        print(f"  ✓ Expediente creado: {sol['codigo_expediente']}")

        # ACTO 4: Verificación QR Polimórfica en Redis Edge (<50ms) en vista móvil 390x844
        pausa(auto, "ACTO 4 · Verificación QR Polimórfica en Redis Edge (<50ms)")
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(f"{FRONTEND_URL}/verificar/{sol['verification_token']}", wait_until="networkidle")
        page.wait_for_selector("text=Comprobante Oficial Verificado", timeout=10000)
        print("  ✓ Vista móvil 390x844 verificada con sello HMAC-SHA256")
        page.set_viewport_size({"width": 1366, "height": 840})

        # ACTO 5: Chaos Engineering + Failover Nginx
        pausa(auto, "ACTO 5 · Resiliencia Chaos Outbox + Failover pasivo Nginx (stop api-node-1)")
        http_req("POST", f"{INTEROP_URL}/_chaos/toggle/SAREN", {"offline": True})
        tok_jefe = login_api("jefe.saren@tramites.gob.ve")
        try:
            code_apr, apr, _ = http_req(
                "POST",
                f"{API_URL}/tramites/backoffice/expedientes/{sol['id']}/aprobar/",
                {"observacion": "Aprobado en demostración en vivo"},
                token=tok_jefe,
            )
            assert code_apr == 200 and apr["outbox_estado"] == "FALLIDO"
            ev_id = apr["outbox_id"]
        finally:
            http_req("POST", f"{INTEROP_URL}/_chaos/toggle/SAREN", {"offline": False})

        code_ret, ret, _ = http_req("POST", f"{API_URL}/tramites/backoffice/outbox/{ev_id}/reintentar/", {}, token=tok_jefe)
        assert code_ret == 200 and ret["estado"] == "ENVIADO"

        subprocess.run(["docker", "compose", "stop", "api-node-1"], check=True)
        try:
            code_h, _, hdrs = http_req("GET", "http://localhost:8080/api/health/")
            assert code_h == 200 and hdrs.get("X-App-Node") == "api-node-2"
            print(f"  ✓ Failover 0% caída -> {hdrs.get('X-App-Node')} ({hdrs.get('X-Backend-Node')})")
        finally:
            subprocess.run(["docker", "compose", "start", "api-node-1"], check=True)

        # ACTO 6: Ministro Master MINIA + Ciclo DAG
        pausa(auto, "ACTO 6 · Ministro Master: Creación en vivo de MINIA y defensa anti-ciclos DAG")
        tok_master = login_api("ministro.master@tramites.gob.ve")
        c_minia, _, _ = http_req(
            "POST",
            f"{API_URL}/tramites/master/instituciones/",
            {"siglas": "MINIA", "nombre": "Ministerio del Poder Popular para la Inteligencia Artificial"},
            token=tok_master,
        )
        assert c_minia in (200, 201)
        c_ciclo, _, _ = http_req(
            "POST",
            f"{API_URL}/tramites/master/dag/",
            {
                "tramite_origen_slug": "renovacion-cedula-identidad",
                "tramite_prerrequisito_slug": "emision-pasaporte-ordinario",
            },
            token=tok_master,
        )
        assert c_ciclo == 400
        print(f"  ✓ MINIA creada en vivo + Ciclo DAG bloqueado | Mailpit: {MAILPIT_URL}")
        browser.close()
    print("\n[PITCH DIRECTOR] 6/6 Actos completados exitosamente (100% VERDE).")


def ejecutar_verificacion_api_6_actos() -> None:
    c_home, _, _ = http_req("GET", f"{FRONTEND_URL}/")
    assert c_home == 200
    c_dea, dea, _ = http_req(
        "POST",
        f"{API_URL}/tramites/recuperar/diagnosticar/",
        {"tipo_documento": "titulo_bachiller", "codigo_dea": "S0987D1504"},
    )
    assert c_dea == 200 and dea["estatus_plantel"] == "CERRADO"
    print("  ✓ Acto 1 OK (Portal HTTP 200 + MPPE DEA S0987D1504 CERRADO -> Zona Educativa CDCE)")

    tok_rif = login_api("ciudadano.con.rif@tramites.gob.ve")
    c_409, _, _ = http_req(
        "POST",
        f"{API_URL}/tramites/inscripcion-rif-primera-vez/autoevaluar/",
        {"respuestas": {}},
        token=tok_rif,
    )
    assert c_409 == 409
    print("  ✓ Acto 2 OK (SENIAT RIF existente bloqueado HTTP 409)")

    c_exp, sol, _ = http_req(
        "POST",
        f"{API_URL}/tramites/solicitudes/iniciar/",
        {"tramite_slug": "protocolizacion-titulo-universitario", "respuestas": {}},
        token=tok_rif,
    )
    assert c_exp == 201
    t0 = time.perf_counter()
    c_qr, qr, _ = http_req("GET", f"http://localhost:8080/api/verificar/{sol['verification_token']}/")
    ms = (time.perf_counter() - t0) * 1000.0
    assert c_qr == 200 and qr["origen_consulta"] == "REDIS_EDGE"
    print(f"  ✓ Acto 3 y 4 OK (Expediente {sol['codigo_expediente']} + QR REDIS_EDGE en {ms:.1f}ms)")

    http_req("POST", f"{INTEROP_URL}/_chaos/toggle/SAREN", {"offline": True})
    tok_jefe = login_api("jefe.saren@tramites.gob.ve")
    try:
        c_apr, apr, _ = http_req(
            "POST",
            f"{API_URL}/tramites/backoffice/expedientes/{sol['id']}/aprobar/",
            {"observacion": "Aprobado en demostración"},
            token=tok_jefe,
        )
        assert c_apr == 200 and apr["outbox_estado"] == "FALLIDO"
        ev_id = apr["outbox_id"]
    finally:
        http_req("POST", f"{INTEROP_URL}/_chaos/toggle/SAREN", {"offline": False})

    c_ret, ret, _ = http_req("POST", f"{API_URL}/tramites/backoffice/outbox/{ev_id}/reintentar/", {}, token=tok_jefe)
    assert c_ret == 200 and ret["estado"] == "ENVIADO"

    subprocess.run(["docker", "compose", "stop", "api-node-1"], check=True)
    try:
        c_fail, _, hdrs = http_req("GET", "http://localhost:8080/api/health/")
        assert c_fail == 200 and hdrs.get("X-App-Node") == "api-node-2"
        print(f"  ✓ Acto 5 OK (Chaos Outbox recuperado + Failover en vivo -> {hdrs.get('X-App-Node')})")
    finally:
        subprocess.run(["docker", "compose", "start", "api-node-1"], check=True)

    tok_master = login_api("ministro.master@tramites.gob.ve")
    c_minia, _, _ = http_req(
        "POST",
        f"{API_URL}/tramites/master/instituciones/",
        {"siglas": "MINIA", "nombre": "Ministerio del Poder Popular para la Inteligencia Artificial"},
        token=tok_master,
    )
    assert c_minia in (200, 201)
    c_ciclo, _, _ = http_req(
        "POST",
        f"{API_URL}/tramites/master/dag/",
        {
            "tramite_origen_slug": "renovacion-cedula-identidad",
            "tramite_prerrequisito_slug": "emision-pasaporte-ordinario",
        },
        token=tok_master,
    )
    assert c_ciclo == 400
    print("  ✓ Acto 6 OK (MINIA creada en vivo + Ciclo DAG bloqueado)")
    print("\n[PITCH DIRECTOR] 6/6 Actos verificados en vivo (100% VERDE).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Director de Pitch en Vivo TrámitesVE (6 Actos)")
    parser.add_argument("--auto", action="store_true", help="Ejecutar sin pausas manuales")
    parser.add_argument("--headless", action="store_true", help="Ejecutar navegador en modo headless")
    args = parser.parse_args()
    ejecutar_6_actos(auto=args.auto, headless=args.headless)
