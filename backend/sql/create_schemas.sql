-- ============================================================================
-- TrámitesVE · Esquemas PostgreSQL por Dominio Funcional (3FN · 6 Esquemas)
-- Ejecutar antes de `python manage.py migrate`
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS seguridad;
COMMENT ON SCHEMA seguridad IS 'Bitácora inmutable de auditoría, descargas seguras y alertas de integridad.';

CREATE SCHEMA IF NOT EXISTS identidad;
COMMENT ON SCHEMA identidad IS 'Identidad unificada de ciudadanos, organizaciones, ubicación geográfica, roles y asignaciones de funcionarios.';

CREATE SCHEMA IF NOT EXISTS institucional;
COMMENT ON SCHEMA institucional IS 'Red de instituciones públicas (SAIME, SAREN, SENIAT, MINCYT), tipos de entidad y sedes físicas.';

CREATE SCHEMA IF NOT EXISTS catalogo;
COMMENT ON SCHEMA catalogo IS 'Catálogo versionado de trámites, recaudos, campos dinámicos, reglas condicionales y conceptos de pago.';

CREATE SCHEMA IF NOT EXISTS expedientes;
COMMENT ON SCHEMA expedientes IS 'Expedientes digitales, máquina de estados, recaudos firmados (BLAKE2b + HMAC-SHA3), historial inmutable y citas en taquilla.';

CREATE SCHEMA IF NOT EXISTS verificaciones;
COMMENT ON SCHEMA verificaciones IS 'Registro jurídico e inmutable de verificaciones: cruces entre entes, auditorías documentales, escaneos QR en taquilla y chequeos criptográficos.';
