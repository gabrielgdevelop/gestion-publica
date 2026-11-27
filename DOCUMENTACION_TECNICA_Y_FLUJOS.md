# Documentación Técnica y Flujos Core — TrámitesVE

Índice completo de documentación para desarrolladores y evaluación técnica:

- **[MER_BASE_DE_DATOS.md](file:///home/participante/Escritorio/hackathon/MER_BASE_DE_DATOS.md)** — Modelo Entidad-Relación v3.1 en 3FN/BCNF (74 tablas, 8 esquemas, 124 FKs, 65 `UNIQUE`, 566 `CHECK`, pivotes `N:M` para RIF y direcciones, valores de identidad inmutables y 7 tablas históricas *append-only*).
- **[PRUEBAS_AUTOMATIZADAS.md](file:///home/participante/Escritorio/hackathon/PRUEBAS_AUTOMATIZADAS.md)** — Cómo ejecutar las 37 pruebas automatizadas (`T-01` a `T-37`: E2E, caja blanca/negra, seguridad, QR ISO 18004 y marco legal) y qué valida cada una.
- **Este documento (`DOCUMENTACION_TECNICA_Y_FLUJOS.md`)** — Arquitectura de servicios, flujos core paso a paso, seguridad y operación del entorno.

---

## 1. Arquitectura del Sistema (Stateless + Docker)

```mermaid
flowchart LR
    U["Navegador Ciudadano / Funcionario"] --> FE["frontend (Next.js + React + pnpm :3000)"]
    FE --> LB["nginx-lb (Balanceador HTTP :8080)"]
    LB --> API1["api-node-1 (Django 6.1 + DRF)"]
    LB --> API2["api-node-2 (Django 6.1 + DRF)"]
    API1 --> PG["pg-db (PostgreSQL 16 · 8 esquemas)"]
    API2 --> PG
    API1 --> RD["redis-edge (Caché QR, OTP, Revocación JWT, Throttling)"]
    API2 --> RD
    API1 --> INT["gov-interop-ms (FastAPI · Entes Federados + Modo Caos)"]
    API2 --> INT
    API1 --> MP["mailpit (SMTP / Bandeja Web :8025)"]
    API2 --> MP
```

### Componentes clave
- **Backend:** Python 3.12, Django 6.1, Django REST Framework, `SimpleJWT` en cookies `HttpOnly`, OpenCV + Tesseract (OCR local 100% sin APIs externas), ReportLab (PDF verificable con QR).
- **Frontend:** Next.js (App Router), React, TypeScript, Tailwind CSS, gestor de paquetes **`pnpm`** (`--frozen-lockfile` para reproducibilidad sin descargas no autorizadas).
- **Base de datos:** PostgreSQL 16 normalizado en 3FN/BCNF en 8 esquemas (`identidad`, `geografia`, `instituciones`, `catalogo`, `expedientes`, `pagos`, `auditoria`, `historial`).
- **Estado distribuido:** Redis (`redis-edge`) para caché de verificación QR sub-50ms, revocación inmediata de tokens JWT al logout, OTPs con TTL y *rate limiting*.

---

## 2. Flujos Core del Sistema

### 2.1 Registro Ciudadano, OCR Local e Historial Jurídico Estratégico

```mermaid
flowchart TD
    A["Paso 1: Correo + Contraseña"] --> B["Paso 2: Identidad (Tipo Doc, Cédula, Nombres, Fecha Nac., Sexo, Teléfono/RIF opcional)"]
    B --> C["Verificación OCR local multipase (Pillow EXIF + Rotaciones + CLAHE/Canal Rojo + Tesseract)"]
    C -->|Coincide| D["Paso 3: Código OTP de 6 dígitos enviado al correo"]
    C -->|No coincide| B
    D --> E["Creación atómica de User + Perfil en identidad.perfiles"]
    E --> F["Historial Jurídico Estratégico por edad (Partida 0+, Cédula 9+, RIF 18+, Adulto Mayor F>=55/M>=60)"]
```

- **Principio estratégico del Historial Jurídico (`historial_juridico.py`):** solo recomienda hitos universales en Venezuela según la edad real del ciudadano. Los registros opcionales (**INTT**, **Pasaporte**, **Títulos**, **Empresas/Vivienda**) **solo aparecen si el ciudadano los registra o tramita**.

---

### 2.2 Bloqueo Lógico de Prerrequisitos (Grafo DAG Interinstitucional)

Antes de permitir iniciar un trámite (tanto en `/autoevaluar/` como en `/solicitudes/` y en el botón del frontend), `evaluar_prerrequisitos_dag()` valida las dependencias obligatorias configuradas en `catalogo.dependencias_tramite_dag`:

```mermaid
flowchart LR
    CED["Cédula de Identidad (SAIME)"] --> RIF["Inscripción de RIF (SENIAT)"]
    CED --> PAS["Pasaporte Electrónico (SAIME)"]
    CED --> PAR["Partida de Nacimiento Certificada (SAREN)"]
    PAR --> NOT["Título Bachiller y Notas Certificadas (MPPE / CDCE)"]
    RIF --> EMP["Constitución de Empresa (SAREN)"]
    RIF --> MAR["Registro de Marca (SAPI)"]
    EMP --> RNC["Registro Nacional de Contratistas (RNC)"]
```

- **Cómo se cumple un prerrequisito:**
  - Tener el trámite previo aprobado/finalizado/prevalidado, **O**
  - Tener el documento vigente en **`ActivoJuridicoBoveda`** (Bóveda Once-Only), **O**
  - En el caso de Cédula/RIF, contar con verificación OCR (`identidad_verificada_ocr=True`) o cruce federado SAIME/SENIAT vigente.
- **Si falta un prerrequisito:** el backend retorna **`409 Conflict` (`MSG_PRERREQUISITO_DAG_FALTANTE`)**, deshabilita el botón de inicio en el asistente y muestra acceso directo al trámite previo requerido.
- **Gestión en vivo por Ministro Master:** desde Backoffice → **Instituciones y Requisitos** (`MasterPanel.tsx`), el usuario `ministro.master@tramites.gob.ve` puede crear **nuevas instituciones**, publicar **nuevos trámites** y enlazar **nuevos prerrequisitos DAG** con protección DFS 3-colores contra ciclos.

---

### 2.3 Ciclo de Vida Completo de un Trámite (Ciudadano ↔ Funcionario)

```mermaid
sequenceDiagram
    participant C as Ciudadano
    participant API as Backend TrámitesVE
    participant M as Mailpit / SMTP
    participant F as Funcionario Backoffice

    C->>API: 1. Autoevaluación + Bloqueo DAG (edad, RIF, pasaporte, prerrequisitos)
    C->>API: 2. Crear expediente + Cruce Once-Only (Bóveda + Entes)
    C->>API: 3. Subir recaudos (magic bytes + BLAKE2b + HMAC-SHA3) y reportar Pago Móvil (REPORTADA)
    API->>M: Correo 1: "Tu trámite ya está siendo procesado" (EN_REVISION_DOCS)
    C->>C: 4. Visualiza / descarga Comprobante QR y pasa a "Mis trámites"

    F->>API: 5. Revisa recaudos (APROBADO / RECHAZADO) y valida Pago Móvil manualmente (CONCILIADA)
    API->>API: Auto-promoción a PREVALIDADA_QR al completar recaudos
    F->>API: 6. Asigna Cita Presencial (Sede, Fecha, Bloque horario, Instrucciones) -> CITA_AGENDADA
    API->>M: Correo 2: "Tu trámite está listo para acudir a sede" (Día, Fecha, Hora y Lugar)
    F->>API: 7. Atiende en taquilla (EN_TAQUILLA -> APROBADO -> FINALIZADA)
    API->>M: Correo de resolución / entrega + sellado en Bóveda Digital Once-Only
```

---

### 2.4 Recuperación de Cuenta Segura (Sin Exponer Cédula)

1. **Paso 1 (`/auth/recuperar-cuenta/buscar/`):** recibe correo y retorna nombre enmascarado + si tiene teléfono registrado (sin exponer cédula ni tipo de documento).
2. **Paso 2 (`/auth/recuperar-cuenta/verificar/`):**
   - Si tiene **teléfono registrado:** valida el número (máx. 5 intentos / 10 min en Redis) y envía código OTP de 6 dígitos al correo.
   - Si **no tiene teléfono** (o elige esa opción): valida la **última contraseña**; si coincide, habilita cambio de clave inmediato sin OTP.
   - Si **no recuerda teléfono ni clave:** envía código OTP de 6 dígitos al correo registrado.
3. **Paso 3 (`/auth/recuperar-cuenta/restablecer/`):** cambia la contraseña e inicia sesión automáticamente con cookies `HttpOnly`.

---

## 3. Controles de Seguridad Activos

- **Sesión JWT `HttpOnly` + Redis:** cookies inaccesibles desde JS, `SameSite=Lax`, rotación de *refresh token* y revocación inmediata del `jti` al hacer logout.
- **RBAC N:M y aislamiento multi-ente:** cada operación en Backoffice (documentos, pagos, citas, transiciones) valida que el funcionario pertenezca a la institución dueña del expediente (`403` + `AlertaAnticorrupcion` en intentos cruzados).
- **Seguridad documental:** verificación de *magic bytes* (`%PDF`, JPEG, PNG), bloqueo de PDFs con `/JavaScript`, `/JS`, `/Launch` o `/EmbeddedFile`, huella **BLAKE2b-256** + **HMAC-SHA3-256** y bloqueo de sobrescritura (`409`) en documentos aprobados.
- **Pagos antifraude:** tasa BCV desde tabla `auditoria.core_tasas_bcv` congelada 24h (`410` expirada), `UNIQUE(banco_emisor, numero_referencia, fecha_pago)` (`409` duplicada), bloqueo tras 3 intentos fallidos (`423` + alerta a Inspectoría), y validación manual por funcionario con captura obligatoria.
- **Inmutabilidad forense:** `AuditLog`, `LogCorreo`, `AlertaAnticorrupcion` y las 7 tablas del esquema `historial` son *append-only* (`PermissionDenied` en `UPDATE`/`DELETE`).
- **Privacidad en QR público:** enmascara datos del titular a terceros; solo muestra ficha completa al titular autenticado o funcionario del ente.
- **Control jerárquico de citas > 1 año:** si un funcionario subordinado intenta fijar una fecha de cita a más de 365 días, debe justificar el motivo y la cita queda en `PENDIENTE_SUPERIOR` (con alerta `CITA_PLAZO_EXCESIVO` y correo al superior). Solo el **Jefe de Sede / Director o Presidente** puede autorizar esa fecha o corregirla dentro del Backoffice antes de notificar al ciudadano.
- **Sincronización 100% con bases de datos de entes federados:** cada vez que un funcionario aprueba al 100% un documento (`APROBADO`), el backend lo sella en Bóveda Once-Only y dispara un evento **Transactional Outbox** (`DOCUMENTO_EVALUADO_100`) hacia `gov-interop-ms`, registrándolo en `db_entes_federados` (tabla de recepciones + tabla maestra del ente: `saime.ciudadanos`, `saren.registros`, `seniat.contribuyentes`, `intt.conductores`, etc.).

---

## 4. Comandos Operativos del Desarrollador

```bash
# Levantar todos los servicios
docker compose up -d

# Reconstruir backend y frontend tras cambios de código
docker compose build api-node-1 api-node-2 frontend && docker compose up -d api-node-1 api-node-2 frontend

# Ejecutar migraciones y seeders (idempotentes)
docker compose exec -T api-node-1 python manage.py migrate
docker compose exec -T api-node-1 python manage.py seed_data

# Ejecutar suite completa de pruebas (29 tests)
docker compose exec -T api-node-1 pytest -v tests/test_tramitesve_master_suite.py

# Consultar bandeja de correos interceptados (Mailpit)
# Abrir en navegador: http://localhost:8025

# Ver estado de salud de los contenedores
docker compose ps
```
