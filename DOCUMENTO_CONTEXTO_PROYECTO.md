# TrámitesVE — Documento Maestro de Contexto del Proyecto

> **Hackathon Venezuela Innova 2026 · MinCyT**
> **Rama activa de desarrollo:** `desarrollo`
> **Última actualización:** Noviembre 2026

---

## 1. Visión General y Propósito

**TrámitesVE** es una **Ventanilla Única Digital de Interoperabilidad Estatal** diseñada para centralizar y estandarizar los trámites públicos venezolanos bajo el principio de **Cero Duplicidad (Once-Only)** y **trazabilidad verificable**.

Conecta de manera federada a **8 instituciones públicas venezolanas** (y permite crear nuevos entes dinámicamente en vivo desde el Panel Ministro Master):

| Siglas | Institución | Trámites Principales |
| :--- | :--- | :--- |
| **SAIME** | Servicio Administrativo de Identificación, Migración y Extranjería | Renovación de Cédula, Emisión de Pasaporte Ordinario / Express, Anulación de Pasaporte |
| **SENIAT** | Servicio Nacional Integrado de Administración Aduanera y Tributaria | Inscripción de RIF (1ra vez), Recuperación y Actualización de RIF |
| **SAREN** | Servicio Autónomo de Registros y Notarías | Protocolización de Título Universitario, Constitución de Empresa Mercantil (C.A. / PyME) |
| **INTT** | Instituto Nacional de Transporte Terrestre | Licencia de Conducir 3er Grado (incluyendo juvenil 16–17 años) |
| **SUNAVI_CAT** | Superintendencia Nacional de Vivienda / Catastro Municipal | Solvencia de Catastro Municipal |
| **SAPI** | Servicio Autónomo de la Propiedad Intelectual | Registro de Marca Comercial |
| **RNC_MUN** | Registro Nacional de Contratistas / Alcaldías | Inscripción en Registro Nacional de Contratistas |
| **MPPE_CDCE** | Ministerio de Educación · Centros de Desarrollo de la Calidad Educativa | Copia Certificada de Título de Bachiller y Notas (incluyendo planteles cerrados por Código DEA) |

---

## 2. Arquitectura Técnica y Topología Docker

El sistema opera con una arquitectura **stateless, balanceada y con aislamiento estricto de bases de datos** orquestada en `docker-compose.yml`:

```
Navegador (Usuario / Funcionario)
   │
   ├── http://localhost:3000 ──► frontend (Next.js 16 + React 19 + Tailwind CSS v4)
   │                                  │ (SSR interno vía INTERNAL_API_URL=http://nginx-lb/api/v1)
   └── http://localhost:8080 ──► nginx-lb (Nginx Reverse Proxy & Load Balancer con failover)
                                      ├── api-node-1 (Django 5 + DRF + Gunicorn)
                                      └── api-node-2 (Django 5 + DRF + Gunicorn)
                                            ├── pg-db (PostgreSQL 16 · db_tramitesve · 8 esquemas)
                                            ├── redis-edge (Redis 7 · OTP, caché QR <50ms, revocación JWT)
                                            ├── SMTP Gmail real (configurado en .env) / mailpit (puerto 8025)
                                            └── gov-interop-ms (FastAPI · Bus HMAC-SHA256 · puerto 8090)
                                                  └── pg-db (PostgreSQL 16 · db_entes_federados · 8 esquemas)
```

### Reglas Arquitectónicas Clave
1. **Aislamiento de Bases de Datos:** Django **NUNCA** se conecta directamente a `db_entes_federados`. Toda consulta o notificación a los entes públicos viaja por HTTP firmado con **HMAC-SHA256** hacia `gov-interop-ms`.
2. **Patrón Transactional Outbox:** Si un ente federado entra en caída o contingencia (HTTP 503), la aprobación de expedientes queda encolada de forma idempotente en `core.eventos_outbox` y puede reintentarse en 1 clic desde el **Monitor Outbox** del Backoffice sin pérdida de datos.
3. **Autenticación Segura con Cookies HttpOnly:** Tokens JWT (`access` + `refresh`) almacenados en cookies `HttpOnly` con rotación, revocación en Redis y soporte multi-contexto (`CIUDADANO` ↔ `FUNCIONARIO:<SIGLAS>:<ROL>`).
4. **Claves Primarias BIGINT + DocumentUUID:** Todas las tablas principales usan `BIGINT` secuencial y los documentos/activos jurídicos exponen un `documento_uuid` + huella criptográfica `SHA-256` + sello `HMAC-SHA256`.

---

## 3. Esquema de Bases de Datos (PostgreSQL 16 — 3FN)

### Base de datos `db_tramitesve` (8 esquemas)
- `auth_seguridad`: Usuarios, perfiles, tipos de documento, roles de funcionario, asignaciones multi-institucionales.
- `territorio`: División político-territorial de Venezuela (Estados, Municipios, Parroquias, Direcciones).
- `instituciones`: Tipos de entidad, instituciones activas y sedes físicas.
- `catalogo`: Categorías, tipos de trámite versionados, tipos de recaudo, requisitos, reglas condicionales 2026 y grafo acíclico dirigido (`DAG`) de prerrequisitos.
- `expedientes`: Solicitudes (`TVE-2026-<ENTE>-<ESTADO>-<SEQ>`), estados, documentos versionados, citas en taquilla, verificaciones, mensajes, certificados emitidos y `ActivoJuridicoBoveda` (Bóveda Ciudadana).
- `pagos`: Catálogo de 27 bancos SUDEBAN, tasa BCV oficial, órdenes de pago (congelación 24h en Bs.) y reportes de Pago Móvil con captura de comprobante (`captura_comprobante` + `captura_sha256`).
- `auditoria`: `AuditLog` inmutable, `AlertaAnticorrupcion` y `NotificacionLog`.
- `core`: `EventoOutbox` transaccional y catálogo de mensajes institucionales.

### Base de datos `db_entes_federados` (8 esquemas independientes)
- `saime.ciudadanos` (con columnas separadas `prefijo` y `numero_documento` + `documento`), `seniat.contribuyentes`, `saren.registros`, `intt.licencias`, `sunavi_catastro.inmuebles`, `sapi.marcas`, `rnc.contratistas`, `mppe_educacion.planteles`.

---

## 4. Módulos y Funcionalidades Implementadas

### 4.1 Portal Ciudadano (`/`, `/tramites/[slug]`, `/recuperar`, `/verificar/[token]`)
- **Catálogo unificado y buscador inteligente** con filtros dinámicos por institución y categoría sincronizada, más rastreador de expedientes en el hero.
- **Asistente de Pre-validación 2026 (`/tramites/[slug]`):**
  - Motor de reglas normativas venezolanas en vivo (`/autoevaluar/`): bloqueo de inscripción de RIF duplicado (409), alerta de pasaporte extraviado, prioridad automática para **Adulto Mayor** (≥ 60 años / ≥ 55 mujeres), licencia juvenil 16–17 años, validación de dirección registrada mediante modal con retorno automático al trámite.
  - Desglose de aranceles en **USD y Bolívares a tasa oficial BCV**.
  - **Módulo de Pago Móvil estilo Cashea** con congelación por 24h, copiado en 1 clic de datos destino reales (**BNC `0191` · `V-32235546` · `0414-3387659`**), selector de 27 bancos SUDEBAN y **carga obligatoria de captura del comprobante** (guardada con hash SHA-256).
- **Recuperación de Documentos y Planteles Cerrados (`/recuperar`):** Diagnóstico por Código DEA ante MPPE/CDCE y orientación paso a paso para documentos extraviados.
- **Verificación de Comprobantes y PDF Oficial (`/verificar/[token]`):**
  - Acepta código de expediente (`TVE-2026-...`, `EXP-2026-...`), token QR completo o prefijo de 16 caracteres, código de verificación estatal (`SAIME-...`), número de registro del ente o código de respaldo.
  - Muestra el titular real completo cuando consulta el **propietario autenticado** o un **funcionario**, y enmascarado (`G*** G***`) para consultas anónimas de terceros.
  - **Descarga de Comprobante PDF Oficial** generado con `reportlab` + código **QR escaneable real** (`qrcode`) y sello de integridad.

### 4.2 Autenticación, Registro con OCR y Recuperación de Acceso
- **Registro ciudadano de 3 pasos:** Credenciales → Identidad con validación de longitud según prefijo (`V/E/P/J/G`) y **verificación OCR de foto de cédula** → Confirmación por código OTP de 6 dígitos con plantilla HTML oficial.
- **Recuperación de Contraseña (`¿Olvidaste tu contraseña?`):** Envío de OTP de 6 dígitos al correo (con plantilla HTML institucional) → confirmación con nueva contraseña ingresada dos veces.
- **Recuperación de Cuenta (`¿Problemas para acceder? Recuperar mi cuenta`):** Flujo en 3 pasos estilo Instagram/Facebook:
  1. Búsqueda de cuenta por correo electrónico (muestra nombre y documento enmascarados).
  2. Verificación de identidad solicitando el número de cédula/documento completo.
  3. Envío de código OTP de 6 dígitos al correo → cambio de contraseña (x2) e **inicio de sesión automático**.

### 4.3 Mi Panel Ciudadano (`/mi-panel`)
- **Mis trámites:** Seguimiento visual por colores de estado, barra de progreso de etapas, tarjeta QR con **descarga PDF oficial**, **instrucciones directas de la institución**, **visor modal in-app de documentos** (imágenes con zoom y rotación 90°, PDFs embebidos y descarga opcional), agendamiento de citas presenciales e historial completo.
- **Mi Bóveda Digital (`?seccion=boveda`):** Visualización de activos jurídicos validados reutilizables bajo Cero Duplicidad (Once-Only).
- **Información personal y Seguridad:** Actualización de perfil, dirección territorial (Estado/Municipio/Parroquia), cambio de correo con OTP y cambio de contraseña.

### 4.4 Backoffice Multi-Institucional (`/backoffice`)
- **Aislamiento RBAC por ente:** Cada funcionario opera exclusivamente los expedientes de su institución asignada y puede alternar entre `Modo <ENTE>` y `Modo Ciudadano`.
- **Flujo Operativo Guiado en 4 Etapas:**
  1. *Revisión documental*: barra de progreso de recaudos (`X de Y conformes`), visor modal in-app sin salir de la pantalla (`Ver aquí` / `Descargar`), y colapso automático al aprobar cada recaudo.
  2. *Validación / Taquilla*: diferencia automáticamente trámites **100% Digitales** (ej. Recuperación de RIF, aprobables sin cita presencial) de trámites con **Cita Presencial**.
  3. *Resolución y aviso*: el funcionario redacta instrucciones de entrega o descarga que se envían por correo electrónico al ciudadano y se destacan en `/mi-panel`.
  4. *Entregado / Cierre*: confirmación final y cierre del expediente.
- **Monitor Outbox:** Tabla en tiempo real de eventos enviados a entes federados con botón **Reintentar sincronización**.
- **Autogestión Ejecutiva Auditada (OTP):** Exclusiva para `PRESIDENTE_INSTITUCION`; exige OTP al correo oficial + justificación escrita obligatoria y genera automáticamente una alerta inmutable en Inspectoría.
- **Versionado de Trámites:** Actualización controlada de versiones de requisitos y costos sin alterar expedientes previos.

### 4.5 Inspectoría Anticorrupción (`/investigaciones`) y Ministro Master (`/master`)
- **Inspectoría (`/investigaciones`):** Acceso de solo lectura para auditar `AlertaAnticorrupcion` (ej. autogestión presidencial, intentos sospechosos de Pago Móvil) y `AuditLog`.
- **Ministro Master (`/master`):** Creación en vivo de nuevas instituciones (ej. `MINIA`), nuevos trámites, versionado y gestión del grafo de prerrequisitos (`DAG`) con prevención automática de ciclos.

---

## 5. Cuentas de Prueba Sembradas (`seed_data`)

> **Contraseña universal para cuentas de prueba:** `Demo2026!`

### Funcionarios por Ente (Nivel 2 — Revisores y Taquilla)
| Ente | Correo | Rol |
| :--- | :--- | :--- |
| **SAIME** | `func.saime@tramites.gob.ve` | Funcionario Revisor Nivel 2 |
| **SENIAT** | `func.seniat@tramites.gob.ve` | Funcionario Revisor Nivel 2 |
| **SAREN** | `func.saren@tramites.gob.ve` | Funcionario Revisor Nivel 2 |
| **INTT** | `func.intt@tramites.gob.ve` | Funcionario Revisor Nivel 2 |
| **SUNAVI_CAT** | `func.sunavi@tramites.gob.ve` | Funcionario Revisor Nivel 2 |
| **SAPI** | `func.sapi@tramites.gob.ve` | Funcionario Revisor Nivel 2 |
| **RNC_MUN** | `func.rnc@tramites.gob.ve` | Funcionario Revisor Nivel 2 |
| **MPPE_CDCE** | `func.mppe@tramites.gob.ve` | Funcionario Revisor Nivel 2 |

### Roles Ejecutivos, Auditoría y Master
| Correo | Ente | Rol |
| :--- | :--- | :--- |
| `jefe.saren@tramites.gob.ve` | SAREN | Jefe de Oficina / Emisión |
| `presidente.saren@tramites.gob.ve` | SAREN | Presidente de Institución (Autogestión OTP) |
| `inspector.saren@tramites.gob.ve` | SAREN | Inspector Anticorrupción (Solo Lectura `/investigaciones`) |
| `ministro.master@tramites.gob.ve` | Global | Ministro Master (`/master`, creación en vivo de entes y DAG) |

### Ciudadanos de Prueba (Escenarios Normativos 2026)
- `ciudadano.con.rif@tramites.gob.ve` (Adulto con RIF vigente — prueba bloqueo 409 en inscripción RIF)
- `ciudadano.sin.rif@tramites.gob.ve` (Adulto sin RIF)
- `pasaporte.extraviado@tramites.gob.ve` (Caso de pasaporte extraviado)
- `menor15@tramites.gob.ve` / `menor17@tramites.gob.ve` (Reglas de menores y licencia juvenil 16–17)
- `mayor65@tramites.gob.ve` / `mayor57@tramites.gob.ve` (Prioridad Adulto Mayor)

---

## 6. Principales Endpoints API (`/api/v1/`)

- **Auth y Recuperación (`/auth/`):** `POST /login/`, `POST /logout/`, `GET /me/`, `POST /registro/iniciar/`, `POST /registro/confirmar/`, `POST /verificar-cedula-ocr/`, `POST /switch-context/`, `POST /recuperar-clave/solicitar/`, `POST /recuperar-clave/confirmar/`, `POST /recuperar-cuenta/buscar/`, `POST /recuperar-cuenta/verificar-cedula/`, `POST /recuperar-cuenta/restablecer/`.
- **Catálogo y Expedientes (`/tramites/`):** `GET /`, `GET /<slug>/`, `POST /<slug>/autoevaluar/`, `POST /solicitudes/iniciar/`, `GET /solicitudes/`, `POST /solicitudes/<id>/documentos/`, `POST /solicitudes/<id>/cita/`, `GET /documentos/<id>/descargar/`, `GET /boveda/`, `POST /recuperar/diagnosticar/`, `GET /verificar/<token>/`, `GET /verificar/<token>/pdf/`, `GET /solicitudes/<id>/comprobante-pdf/`.
- **Pagos (`/pagos/`):** `GET /bancos/`, `POST /ordenes/`, `POST /ordenes/<codigo>/reportar-pago/` (multipart con `captura_comprobante`).
- **Interoperabilidad (`/interoperabilidad/`):** `GET /estado-entes/`, `POST /consultar/`, `POST /solicitudes/<id>/cruzar/`.
- **Backoffice, Inspectoría y Master (`/tramites/`):** `GET /backoffice/solicitudes/`, `PATCH /backoffice/documentos/<id>/revisar/`, `POST /backoffice/solicitudes/<id>/estado/`, `GET /backoffice/outbox/`, `POST /backoffice/outbox/<id>/reintentar/`, `POST /backoffice/expedientes/<id>/solicitar-otp-ejecutivo/`, `POST /backoffice/expedientes/<id>/autogestion-ejecutiva/`, `GET /investigaciones/alertas/`, `GET /investigaciones/auditoria/`, `GET|POST /master/instituciones/`, `POST /master/tramites/`, `GET|POST /master/dag/`.

---

## 7. Comandos de Operación y Verificación

```bash
# Levantar toda la plataforma (8 servicios)
docker compose up --build -d

# Ver estado de contenedores
docker compose ps

# Ejecutar suite automatizada de 25 escenarios backend (T-01 a T-25)
docker compose exec api-node-1 pytest -v

# Verificar tipado TypeScript del frontend
cd frontend && pnpm exec tsc --noEmit

# Reiniciar estado limpio para demostración / pitch
docker compose exec api-node-1 python manage.py reset_demo_state

# Ejecutar guion interactivo de demostración (6 Actos)
python demo/pitch_director.py
```

### URLs Locales Activas
- **Portal Web (Frontend):** `http://localhost:3000`
- **API Balanceada (Nginx):** `http://localhost:8080/api/v1/`
- **Microservicio Federado (`gov-interop-ms`):** `http://127.0.0.1:8090/health`
- **Bandeja Mailpit (alternativa local si no se usa SMTP Gmail):** `http://127.0.0.1:8025`
