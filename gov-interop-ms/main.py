import hashlib
import hmac
import json
import os
import time
import uuid
from contextlib import contextmanager
from typing import Any

import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI, Header, HTTPException, Query, Request
from pydantic import BaseModel

app = FastAPI(title="TrámitesVE · Microservicio Federado de Entes (gov-interop-ms)", version="1.0.0")

HMAC_SECRET = os.getenv("GOV_INTEROP_HMAC_SECRET", "tramitesve-interop-hmac-secret-2026")
DB_NAME = os.getenv("ENTES_DB_NAME", "db_entes_federados")
DB_USER = os.getenv("ENTES_DB_USER", "postgres")
DB_PASSWORD = os.getenv("ENTES_DB_PASSWORD", "hackathon")
DB_HOST = os.getenv("ENTES_DB_HOST", "host.docker.internal")
DB_PORT = os.getenv("ENTES_DB_PORT", "5432")

ENTE_SCHEMA_MAP = {
    "SAIME": "saime",
    "SENIAT": "seniat",
    "SAREN": "saren",
    "INTT": "intt",
    "SUNAVI_CAT": "sunavi_catastro",
    "SUNAVI_CATASTRO": "sunavi_catastro",
    "SAPI": "sapi",
    "RNC": "rnc",
    "RNC_MUN": "rnc",
    "MPPE_CDCE": "mppe_educacion",
    "MPPE_EDUCACION": "mppe_educacion",
}

# Estado en memoria para simulación controlada de caídas de entes (Chaos Engineering)
CHAOS_OFFLINE: dict[str, bool] = {k: False for k in set(ENTE_SCHEMA_MAP.values())}


@contextmanager
def get_conn():
    conn = psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT,
        cursor_factory=RealDictCursor,
    )
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def verify_hmac(timestamp: str | None, signature: str | None, payload: str) -> None:
    if not timestamp or not signature:
        raise HTTPException(status_code=401, detail="Faltan cabeceras criptográficas X-TramitesVE-Timestamp / X-TramitesVE-Signature.")
    try:
        ts = int(timestamp)
    except ValueError:
        raise HTTPException(status_code=401, detail="Timestamp HMAC inválido.")
    if abs(int(time.time()) - ts) > 300:
        raise HTTPException(status_code=401, detail="Firma HMAC expirada (>300s).")
    expected = hmac.new(
        HMAC_SECRET.encode("utf-8"),
        f"{timestamp}.{payload}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(expected, signature):
        raise HTTPException(status_code=403, detail="Firma HMAC-SHA256 inválida.")


def resolve_schema(ente: str) -> str:
    key = ente.strip().upper()
    if key not in ENTE_SCHEMA_MAP:
        raise HTTPException(status_code=404, detail=f"Ente federado '{ente}' no soportado.")
    return ENTE_SCHEMA_MAP[key]


def assert_ente_online(schema: str, ente: str) -> None:
    if CHAOS_OFFLINE.get(schema, False):
        raise HTTPException(
            status_code=503,
            detail=f"Ente federado {ente.upper()} temporalmente fuera de línea (modo caos activo).",
        )


@app.get("/health")
def health():
    db_ok = True
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
    except Exception as exc:
        db_ok = False
        return {"status": "error", "database": str(exc), "chaos": CHAOS_OFFLINE}
    return {"status": "ok", "database": "db_entes_federados", "chaos": CHAOS_OFFLINE}


@app.get("/consulta")
def consultar_ente(
    ente: str = Query(...),
    documento: str = Query(default=""),
    codigo_dea: str = Query(default=""),
    x_tramitesve_timestamp: str | None = Header(default=None),
    x_tramitesve_signature: str | None = Header(default=None),
):
    canonical = f"ente={ente}&documento={documento}&codigo_dea={codigo_dea}"
    verify_hmac(x_tramitesve_timestamp, x_tramitesve_signature, canonical)

    schema = resolve_schema(ente)
    assert_ente_online(schema, ente)

    with get_conn() as conn:
        with conn.cursor() as cur:
            if schema == "mppe_educacion":
                cur.execute(
                    "SELECT * FROM mppe_educacion.planteles WHERE codigo_dea = %s",
                    (codigo_dea.strip().upper(),),
                )
                row = cur.fetchone()
                return {
                    "ente": "MPPE_CDCE",
                    "encontrado": row is not None,
                    "datos": dict(row) if row else None,
                }

            doc = documento.strip().upper()
            table_map = {
                "saime": "saime.ciudadanos",
                "seniat": "seniat.contribuyentes",
                "saren": "saren.registros",
                "intt": "intt.conductores",
                "sunavi_catastro": "sunavi_catastro.inmuebles",
                "sapi": "sapi.titulares",
                "rnc": "rnc.contratistas",
            }
            cur.execute(f"SELECT * FROM {table_map[schema]} WHERE documento = %s", (doc,))
            row = cur.fetchone()
            return {
                "ente": ente.upper(),
                "schema": schema,
                "encontrado": row is not None,
                "datos": dict(row) if row else None,
            }


class RecepcionPayload(BaseModel):
    ente: str
    expediente_codigo: str
    payload: dict[str, Any] = {}


@app.post("/recepcion/registrar")
async def registrar_recepcion(
    request: Request,
    body: RecepcionPayload,
    x_tramitesve_timestamp: str | None = Header(default=None),
    x_tramitesve_signature: str | None = Header(default=None),
    x_idempotency_key: str | None = Header(default=None),
):
    raw_body = (await request.body()).decode("utf-8")
    verify_hmac(x_tramitesve_timestamp, x_tramitesve_signature, raw_body)

    if not x_idempotency_key:
        raise HTTPException(status_code=400, detail="Cabecera X-Idempotency-Key es obligatoria.")

    schema = resolve_schema(body.ente)
    assert_ente_online(schema, body.ente)

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"SELECT numero_registro_ente, recibido_en FROM {schema}.recepciones_expedientes WHERE idempotency_key = %s",
                (x_idempotency_key,),
            )
            existing = cur.fetchone()
            if existing:
                return {
                    "ok": True,
                    "idempotent_replay": True,
                    "ente": body.ente.upper(),
                    "numero_registro_ente": existing["numero_registro_ente"],
                    "recibido_en": existing["recibido_en"].isoformat(),
                }

            numero_registro = f"{body.ente.upper()}-{uuid.uuid4().hex[:10].upper()}"
            cur.execute(
                f"""
                INSERT INTO {schema}.recepciones_expedientes (idempotency_key, expediente_codigo, numero_registro_ente, payload)
                VALUES (%s, %s, %s, %s::jsonb)
                RETURNING numero_registro_ente, recibido_en
                """,
                (x_idempotency_key, body.expediente_codigo, numero_registro, json.dumps(body.payload)),
            )
            inserted = cur.fetchone()
            return {
                "ok": True,
                "idempotent_replay": False,
                "ente": body.ente.upper(),
                "numero_registro_ente": inserted["numero_registro_ente"],
                "recibido_en": inserted["recibido_en"].isoformat(),
            }


class ChaosToggleBody(BaseModel):
    offline: bool | None = None


@app.post("/_chaos/toggle/{ente}")
def toggle_chaos(ente: str, body: ChaosToggleBody | None = None):
    key = ente.strip().upper()
    if key == "ALL":
        new_val = body.offline if (body and body.offline is not None) else True
        for s in CHAOS_OFFLINE:
            CHAOS_OFFLINE[s] = new_val
        return {"ok": True, "chaos": CHAOS_OFFLINE}

    schema = resolve_schema(ente)
    if body and body.offline is not None:
        CHAOS_OFFLINE[schema] = body.offline
    else:
        CHAOS_OFFLINE[schema] = not CHAOS_OFFLINE[schema]
    return {"ok": True, "ente": key, "schema": schema, "offline": CHAOS_OFFLINE[schema], "chaos": CHAOS_OFFLINE}


@app.get("/_chaos/status")
def chaos_status():
    return {"chaos": CHAOS_OFFLINE}
