-- ============================================================================
-- TrámitesVE · Base de Datos Federada Simulada: db_entes_federados
-- 8 Esquemas Aislados (SAIME, SENIAT, SAREN, INTT, SUNAVI_CATASTRO, SAPI, RNC, MPPE_EDUCACION)
-- Acceso EXCLUSIVO de gov-interop-ms (Django NUNCA se conecta aquí directamente).
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS saime;
CREATE SCHEMA IF NOT EXISTS seniat;
CREATE SCHEMA IF NOT EXISTS saren;
CREATE SCHEMA IF NOT EXISTS intt;
CREATE SCHEMA IF NOT EXISTS sunavi_catastro;
CREATE SCHEMA IF NOT EXISTS sapi;
CREATE SCHEMA IF NOT EXISTS rnc;
CREATE SCHEMA IF NOT EXISTS mppe_educacion;

-- 1. SAIME: Identidad civil y pasaportes
CREATE TABLE IF NOT EXISTS saime.ciudadanos (
    documento VARCHAR(24) PRIMARY KEY,
    nombres VARCHAR(120) NOT NULL,
    apellidos VARCHAR(120) NOT NULL,
    fecha_nacimiento DATE NOT NULL,
    sexo CHAR(1) NOT NULL CHECK (sexo IN ('M', 'F')),
    nacionalidad VARCHAR(20) NOT NULL DEFAULT 'VENEZOLANA',
    estado_civil VARCHAR(20) NOT NULL DEFAULT 'SOLTERO',
    cedula_vigente BOOLEAN NOT NULL DEFAULT TRUE,
    pasaporte_activo BOOLEAN NOT NULL DEFAULT FALSE,
    pasaporte_serial VARCHAR(30) DEFAULT '',
    pasaporte_extraviado_sin_anular BOOLEAN NOT NULL DEFAULT FALSE,
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. SENIAT: RIF y solvencia fiscal
CREATE TABLE IF NOT EXISTS seniat.contribuyentes (
    documento VARCHAR(24) PRIMARY KEY,
    rif VARCHAR(20) UNIQUE NOT NULL,
    razon_social VARCHAR(180) NOT NULL,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    solvente_islr BOOLEAN NOT NULL DEFAULT TRUE,
    ultima_declaracion DATE DEFAULT CURRENT_DATE,
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. SAREN: Registros mercantiles, civiles y títulos protocolizados
CREATE TABLE IF NOT EXISTS saren.registros (
    documento VARCHAR(24) PRIMARY KEY,
    partida_nacimiento_registrada BOOLEAN NOT NULL DEFAULT TRUE,
    titulo_universitario_protocolizado BOOLEAN NOT NULL DEFAULT FALSE,
    empresas_registradas JSONB NOT NULL DEFAULT '[]'::jsonb,
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. INTT: Licencias y vehículos
CREATE TABLE IF NOT EXISTS intt.conductores (
    documento VARCHAR(24) PRIMARY KEY,
    licencia_grado VARCHAR(20) DEFAULT '',
    licencia_vigente BOOLEAN NOT NULL DEFAULT FALSE,
    multas_pendientes INTEGER NOT NULL DEFAULT 0,
    vehiculos JSONB NOT NULL DEFAULT '[]'::jsonb,
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. SUNAVI / Catastro Municipal
CREATE TABLE IF NOT EXISTS sunavi_catastro.inmuebles (
    documento VARCHAR(24) PRIMARY KEY,
    codigo_catastral VARCHAR(40) NOT NULL,
    solvencia_derecho_frente BOOLEAN NOT NULL DEFAULT TRUE,
    gravamenes_activos BOOLEAN NOT NULL DEFAULT FALSE,
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. SAPI: Propiedad Intelectual y Marcas
CREATE TABLE IF NOT EXISTS sapi.titulares (
    documento VARCHAR(24) PRIMARY KEY,
    marcas_registradas JSONB NOT NULL DEFAULT '[]'::jsonb,
    en_tramite BOOLEAN NOT NULL DEFAULT FALSE,
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 7. RNC / Alcaldías: Registro Nacional de Contratistas
CREATE TABLE IF NOT EXISTS rnc.contratistas (
    documento VARCHAR(24) PRIMARY KEY,
    habilitado_contratar BOOLEAN NOT NULL DEFAULT FALSE,
    nivel_financiero VARCHAR(10) DEFAULT 'I',
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 8. MPPE / CDCE: Planteles educativos por Código DEA
CREATE TABLE IF NOT EXISTS mppe_educacion.planteles (
    codigo_dea VARCHAR(30) PRIMARY KEY,
    nombre_plantel VARCHAR(180) NOT NULL,
    estado_entidad VARCHAR(60) NOT NULL,
    municipio VARCHAR(80) NOT NULL,
    estatus VARCHAR(20) NOT NULL CHECK (estatus IN ('ACTIVO', 'CERRADO')),
    zona_educativa_custodia VARCHAR(160) NOT NULL,
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Tablas de recepción idempotente de expedientes en cada esquema federado
CREATE TABLE IF NOT EXISTS saime.recepciones_expedientes (
    id BIGSERIAL PRIMARY KEY,
    idempotency_key VARCHAR(120) UNIQUE NOT NULL,
    expediente_codigo VARCHAR(64) NOT NULL,
    numero_registro_ente VARCHAR(64) NOT NULL,
    payload JSONB NOT NULL,
    recibido_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS seniat.recepciones_expedientes (
    id BIGSERIAL PRIMARY KEY,
    idempotency_key VARCHAR(120) UNIQUE NOT NULL,
    expediente_codigo VARCHAR(64) NOT NULL,
    numero_registro_ente VARCHAR(64) NOT NULL,
    payload JSONB NOT NULL,
    recibido_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS saren.recepciones_expedientes (
    id BIGSERIAL PRIMARY KEY,
    idempotency_key VARCHAR(120) UNIQUE NOT NULL,
    expediente_codigo VARCHAR(64) NOT NULL,
    numero_registro_ente VARCHAR(64) NOT NULL,
    payload JSONB NOT NULL,
    recibido_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS intt.recepciones_expedientes (
    id BIGSERIAL PRIMARY KEY,
    idempotency_key VARCHAR(120) UNIQUE NOT NULL,
    expediente_codigo VARCHAR(64) NOT NULL,
    numero_registro_ente VARCHAR(64) NOT NULL,
    payload JSONB NOT NULL,
    recibido_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS sunavi_catastro.recepciones_expedientes (
    id BIGSERIAL PRIMARY KEY,
    idempotency_key VARCHAR(120) UNIQUE NOT NULL,
    expediente_codigo VARCHAR(64) NOT NULL,
    numero_registro_ente VARCHAR(64) NOT NULL,
    payload JSONB NOT NULL,
    recibido_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS sapi.recepciones_expedientes (
    id BIGSERIAL PRIMARY KEY,
    idempotency_key VARCHAR(120) UNIQUE NOT NULL,
    expediente_codigo VARCHAR(64) NOT NULL,
    numero_registro_ente VARCHAR(64) NOT NULL,
    payload JSONB NOT NULL,
    recibido_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS rnc.recepciones_expedientes (
    id BIGSERIAL PRIMARY KEY,
    idempotency_key VARCHAR(120) UNIQUE NOT NULL,
    expediente_codigo VARCHAR(64) NOT NULL,
    numero_registro_ente VARCHAR(64) NOT NULL,
    payload JSONB NOT NULL,
    recibido_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS mppe_educacion.recepciones_expedientes (
    id BIGSERIAL PRIMARY KEY,
    idempotency_key VARCHAR(120) UNIQUE NOT NULL,
    expediente_codigo VARCHAR(64) NOT NULL,
    numero_registro_ente VARCHAR(64) NOT NULL,
    payload JSONB NOT NULL,
    recibido_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================================
-- SEEDS IDEMPOTENTES DE CIUDADANOS Y PLANTELES (ESCENARIOS OFICIALES DE PRUEBA)
-- ============================================================================

INSERT INTO saime.ciudadanos (documento, nombres, apellidos, fecha_nacimiento, sexo, cedula_vigente, pasaporte_activo, pasaporte_serial, pasaporte_extraviado_sin_anular)
VALUES
    -- Adulto con RIF (Carlos Mendoza, 32 años)
    ('V-20111222', 'Carlos Eduardo', 'Mendoza Rivas', '1994-05-14', 'M', TRUE, FALSE, '', FALSE),
    -- Adulto SIN RIF (María Fernanda, 24 años)
    ('V-28333444', 'María Fernanda', 'Castillo Peña', '2002-08-22', 'F', TRUE, FALSE, '', FALSE),
    -- Adulto con pasaporte extraviado sin anular (Luis Alberto, 35 años)
    ('V-19444555', 'Luis Alberto', 'Salazar Gómez', '1991-02-10', 'M', TRUE, TRUE, 'VE-99887766', TRUE),
    -- Menor 15 años (Sofía Valentina)
    ('V-34555666', 'Sofía Valentina', 'Pérez Morales', '2011-04-12', 'F', TRUE, FALSE, '', FALSE),
    -- Menor 17 años (Diego Alejandro - Licencia Juvenil 3er grado INTT)
    ('V-32666777', 'Diego Alejandro', 'Rojas Herrera', '2009-03-18', 'M', TRUE, FALSE, '', FALSE),
    -- Adulto Mayor Hombre 65 años (José Gregorio - Prioridad automática)
    ('V-6777888', 'José Gregorio', 'Hernández Díaz', '1961-01-20', 'M', TRUE, FALSE, '', FALSE),
    -- Adulto Mayor Mujer 57 años (Carmen Elena - Prioridad automática >= 55)
    ('V-10888999', 'Carmen Elena', 'Vargas Blanco', '1969-07-05', 'F', TRUE, FALSE, '', FALSE),
    -- Ciudadano-Funcionario INTT (Contexto Dual)
    ('V-18222333', 'Andrés Felipe', 'Suárez León', '1988-11-09', 'M', TRUE, TRUE, 'VE-55443322', FALSE),
    -- Jefe Sede SAREN
    ('V-15111000', 'Patricia Isabel', 'Delgado Torres', '1982-06-30', 'F', TRUE, FALSE, '', FALSE),
    -- Presidente SAREN
    ('V-12000111', 'Ricardo Antonio', 'Brito Navarro', '1975-09-15', 'M', TRUE, FALSE, '', FALSE),
    -- Inspector de Investigaciones SAREN
    ('V-14999888', 'Elena Beatriz', 'Quintero Silva', '1980-12-03', 'F', TRUE, FALSE, '', FALSE),
    -- Ministro Master
    ('V-11000001', 'Héctor Manuel', 'Zambrano Acosta', '1972-03-25', 'M', TRUE, FALSE, '', FALSE)
ON CONFLICT (documento) DO NOTHING;

INSERT INTO seniat.contribuyentes (documento, rif, razon_social, activo, solvente_islr)
VALUES
    ('V-20111222', 'V-20111222-7', 'MENDOZA RIVAS CARLOS EDUARDO', TRUE, TRUE),
    ('V-19444555', 'V-19444555-3', 'SALAZAR GOMEZ LUIS ALBERTO', TRUE, TRUE),
    ('V-6777888',  'V-06777888-2', 'HERNANDEZ DIAZ JOSE GREGORIO', TRUE, TRUE),
    ('V-10888999', 'V-10888999-5', 'VARGAS BLANCO CARMEN ELENA', TRUE, TRUE),
    ('V-18222333', 'V-18222333-1', 'SUAREZ LEON ANDRES FELIPE', TRUE, TRUE),
    ('V-12000111', 'V-12000111-9', 'BRITO NAVARRO RICARDO ANTONIO', TRUE, TRUE)
ON CONFLICT (documento) DO NOTHING;

INSERT INTO saren.registros (documento, partida_nacimiento_registrada, titulo_universitario_protocolizado)
VALUES
    ('V-20111222', TRUE, TRUE),
    ('V-28333444', TRUE, FALSE),
    ('V-6777888', TRUE, TRUE),
    ('V-18222333', TRUE, TRUE)
ON CONFLICT (documento) DO NOTHING;

INSERT INTO intt.conductores (documento, licencia_grado, licencia_vigente, multas_pendientes)
VALUES
    ('V-20111222', '3ER_GRADO', TRUE, 0),
    ('V-18222333', '3ER_GRADO', TRUE, 0),
    ('V-32666777', '', FALSE, 0)
ON CONFLICT (documento) DO NOTHING;

INSERT INTO sunavi_catastro.inmuebles (documento, codigo_catastral, solvencia_derecho_frente, gravamenes_activos)
VALUES
    ('V-20111222', 'CAT-MIR-BAR-004921', TRUE, FALSE),
    ('V-6777888',  'CAT-DC-LIB-001182', TRUE, FALSE)
ON CONFLICT (documento) DO NOTHING;

INSERT INTO sapi.titulares (documento, marcas_registradas, en_tramite)
VALUES
    ('V-20111222', '[{"marca": "CAFE ANDINO VE", "clase": 30, "estatus": "VIGENTE"}]'::jsonb, FALSE)
ON CONFLICT (documento) DO NOTHING;

INSERT INTO rnc.contratistas (documento, habilitado_contratar, nivel_financiero)
VALUES
    ('V-20111222', TRUE, 'V')
ON CONFLICT (documento) DO NOTHING;

INSERT INTO mppe_educacion.planteles (codigo_dea, nombre_plantel, estado_entidad, municipio, estatus, zona_educativa_custodia)
VALUES
    ('S0123D0101', 'U.E.N. Liceo Andrés Bello', 'Distrito Capital', 'Libertador', 'ACTIVO', 'CDCE Distrito Capital - Parroquia La Candelaria'),
    ('S0987D1504', 'U.E. Colegio Simón Rodríguez (Cerrado 2018)', 'Miranda', 'Sucre', 'CERRADO', 'CDCE Miranda - Zona Educativa Petare')
ON CONFLICT (codigo_dea) DO NOTHING;
