-- ============================================================================
-- TrámitesVE · Esquemas PostgreSQL por Dominio Funcional (3FN · 8 Esquemas)
-- Base de datos exclusiva de Django: db_tramitesve
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS seguridad;
COMMENT ON SCHEMA seguridad IS 'Bitácora inmutable de auditoría, tasa BCV, outbox transaccional y log de correos.';

CREATE SCHEMA IF NOT EXISTS identidad;
COMMENT ON SCHEMA identidad IS 'Identidad unificada de ciudadanos, organizaciones, ubicación geográfica, roles RBAC y asignaciones.';

CREATE SCHEMA IF NOT EXISTS institucional;
COMMENT ON SCHEMA institucional IS 'Red de instituciones públicas (SAIME, SENIAT, SAREN, INTT, SUNAVI_CAT, SAPI, RNC_MUN, MPPE_CDCE, MINIA) y sedes.';

CREATE SCHEMA IF NOT EXISTS catalogo;
COMMENT ON SCHEMA catalogo IS 'Catálogo versionado de trámites, recaudos, reglas condicionales, aranceles y grafo DAG de dependencias.';

CREATE SCHEMA IF NOT EXISTS expedientes;
COMMENT ON SCHEMA expedientes IS 'Expedientes digitales, bóveda documental (UUIDv4 + SHA-256), versiones, chat contextual y citas.';

CREATE SCHEMA IF NOT EXISTS pagos;
COMMENT ON SCHEMA pagos IS 'Bancos SUDEBAN, órdenes de pago congeladas 24h a tasa BCV y reportes Pago Móvil estilo Cashea.';

CREATE SCHEMA IF NOT EXISTS verificaciones;
COMMENT ON SCHEMA verificaciones IS 'Comprobantes QR polimórficos sellados con HMAC-SHA256, verificaciones entre entes y escaneos.';

CREATE SCHEMA IF NOT EXISTS historial;
COMMENT ON SCHEMA historial IS 'Línea de tiempo inmutable (append-only) de transiciones de estado y alertas anticorrupción.';
