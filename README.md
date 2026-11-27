# repositorio_tramites

## Participantes

- Gabriel González

## Descripción del proyecto

**TrámitesVE** es una **Ventanilla Única Digital de Interoperabilidad Estatal** diseñada para modernizar, simplificar y blindar la gestión de trámites públicos en Venezuela bajo el principio internacional de **Cero Duplicidad (*Once-Only*)**, seguridad criptográfica verificable y gobernanza anticorrupción.

Hoy, un ciudadano venezolano pierde horas y días repitiendo los mismos documentos entre organismos desconectados (SAIME, SENIAT, SAREN, INTT, MPPE, SUNAVI, SAPI, RNC), enfrentando requisitos ambiguos, colas saturadas y procesos opacos. **TrámitesVE** resuelve este problema de raíz con una arquitectura *stateless* de alta disponibilidad que:

- **Elimina la duplicidad documental (*Once-Only*):** antes de pedirle un archivo al ciudadano, consulta de forma federada y firmada con **HMAC-SHA256** al organismo emisor correspondiente y reutiliza automáticamente los recaudos vigentes resguardados en su **Bóveda Jurídica Digital**.
- **Traduce la ley venezolana en reglas ejecutables en tiempo real:** valida capacidad legal por edad, aplica prioridad automática al **Adulto Mayor** (`F ≥ 55`, `M ≥ 60`), bloquea trámites sin prerrequisitos previos mediante un **Grafo Acíclico Dirigido (DAG)** y calcula aranceles dinámicos en bolívares anclados a la tasa oficial **BCV** (con exoneraciones de ley como PyMEs bajo Providencia SAREN 002 Art. 6).
- **Garantiza integridad, trazabilidad y control anticorrupción de extremo a extremo:** cada documento se valida por *Magic Bytes* y se sella con **BLAKE2b-256 + HMAC-SHA3-256**; cada expediente emite un **Código QR ISO/IEC 18004 real** verificable en menos de **50 ms** desde **Redis Edge** y un comprobante PDF oficial; toda acción crítica queda registrada en **7 tablas históricas *append-only*** auditables por una Inspectoría independiente de solo lectura.
- **Sobrevive a fallos de conectividad estatal:** implementa **Transactional Outbox (`SELECT FOR UPDATE SKIP LOCKED`)** con reintento idempotente, balanceo **Nginx `least_conn`** con failover pasivo entre réplicas API y **Bounded Least-Busy** con límite de carga humana (*WIP Limit*), contrapresión (*Backpressure*) y drenaje prioritario (*Pull*).

---

## Alcance

### 1. Cobertura Institucional y Gobernanza Dinámica
- **8 entes públicos federados operativos:** **SAIME**, **SENIAT**, **SAREN**, **INTT**, **SUNAVI / Catastro**, **SAPI**, **RNC** y **MPPE / CDCE** (13 trámites precargados con reglas condicionales, recaudos y aranceles).
- **Escalabilidad institucional en vivo (`/master`):** el rol **Ministro Master** puede registrar nuevas instituciones, publicar nuevos trámites, versionar fichas y enlazar prerrequisitos en el grafo DAG con protección matemática **DFS 3-colores** contra ciclos circulares.

### 2. Motor Normativo Venezolano (2026)
- **Identidad y verificación local sin APIs externas:** pipeline multipase local (**Pillow EXIF + OpenCV + Tesseract**) para validar la fotografía de la cédula venezolana en registro, con extracción silenciosa de fecha de nacimiento y respaldo SAIME.
- **Capacidad jurídica y prioridad legal:** rangos `0–8`, `9–15` (bloqueo de trámites de adulto), `16–17` (Licencia Juvenil INTT con autorización notariada), `18+` y **Prioridad Adulto Mayor** (`F ≥ 55`, `M ≥ 60`).
- **Reglas sectoriales reales:**
  - **SAIME:** cédula gratuita para venezolanos, pasaporte ordinario (`$108 / $162 / $216`) y habilitado 48h (`$290 / $310 / $350`, retiro exclusivo Centro Simón Bolívar), vigencia diferenciada (`5` años `< 12` años / `10` años `≥ 12` años) y bloqueo ante pasaporte extraviado sin anular.
  - **SENIAT:** validación matemática **Módulo 11** del RIF, bloqueo `409` con redirección si el ciudadano ya posee RIF y conmutación automática a Recuperación/Actualización.
  - **SAREN:** protocolización de título universitario, partida de nacimiento certificada y constitución de empresa con **exoneración legal para PyMEs (`$0.00`, Providencia 002 Art. 6)** frente a C.A. ordinaria (`$120.00`).
  - **MPPE / CDCE:** diagnóstico de recuperación escolar por **Código DEA** diferenciando planteles activos vs. cerrados (enrutamiento gratuito a Zona Educativa CDCE).
- **Bloqueo lógico real de prerrequisitos (DAG):** impide iniciar trámites sin documentos base previos (`Cédula → RIF / Partida de Nacimiento → Notas Certificadas`; `RIF → Constitución de Empresa → RNC`).

### 3. Experiencia Ciudadana, Pagos BCV/SUDEBAN y Comprobante QR Real
- **Asistente guiado de 4 pasos y `/mi-panel`:** autoevaluación previa, validación directa con el ente, carga de recaudos + Pago Móvil antes del comprobante QR, visor modal in-app de PDF/imágenes y línea de tiempo en vivo.
- **Pago Móvil interbancario (27 bancos SUDEBAN):** arancel congelado por 24 horas a tasa oficial BCV (`410 Gone` al expirar), botón único para copiar datos destino, validación de prefijo móvil venezolano y rango de fechas, carga de captura, unicidad `UNIQUE(banco, referencia, fecha)` (`409` ante duplicados), verificación por funcionario y bloqueo `423 Locked` al 3.er intento fallido con alerta a Inspectoría.
- **Código QR ISO/IEC 18004 real y PDF oficial:** generado con `qrcode` (ECC-M, zona muda de 4 módulos, alto contraste) y origen dinámico para escaneo inmediato desde cualquier cámara móvil; verificación polimórfica en `< 50 ms` desde **Redis Edge** (datos enmascarados para terceros anónimos, completos en taquilla para funcionarios y titular en PDF) con invalidación automática al cambiar estado.
- **Notificaciones de ciclo de vida:** correos automáticos en formato institucional cuando el trámite entra en proceso y cuando la cita/entrega está lista (con día, fecha, hora y lugar).

### 4. Backoffice Multi-Institucional, Seguridad y Auditoría Anticorrupción
- **Matriz RBAC `N:M` (8 rangos y 7 permisos atómicos):** `CIUDADANO`, `REPRESENTANTE_ORG`, `FUNCIONARIO_N1`, `FUNCIONARIO_N2`, `JEFE_SEDE_DIRECTOR`, `PRESIDENTE_INSTITUCION`, `INSPECTOR_INVESTIGACIONES` y `MINISTRO_MASTER`, con soporte de **Dual Context JWT** (`active_scope`).
- **Asignación justa sin sobrecarga (*Bounded Least-Busy*):** tope configurable `MAX_EXPEDIENTES_ABIERTOS_POR_FUNCIONARIO` (35 por defecto), cola de desborde institucional (*Backpressure*) y drenaje automático (*Pull* con `SKIP LOCKED`) priorizando Adultos Mayores y FIFO al cerrarse un expediente.
- **Controles anticorrupción activos:**
  - **Aislamiento multi-institucional estricto:** intentos cross-ente bloqueados con `403` + `AlertaAnticorrupcion` (`ACCESO_CROSS_ENTE`) + blindaje anti-fuga de correos en `NotificationDispatcher`.
  - **Control jerárquico de citas `> 1 año`:** si un funcionario subordinado propone una fecha a más de 365 días, exige justificación, retiene en `PENDIENTE_SUPERIOR`, registra alerta `CITA_PLAZO_EXCESIVO` y exige aprobación o corrección por el **Jefe de Sede / Director o Presidente** dentro del Backoffice.
  - **Autogestión presidencial auditada:** prohibida por vía ordinaria (`403`); solo ejecutable por `PRESIDENTE_INSTITUCION` con OTP de 6 dígitos al correo institucional + justificación escrita, disparando alertas inmediatas a Inspectoría y Ministro Master.
  - **Registro automático en entes federados:** al evaluar y aprobar un documento al 100%, se sella como inmutable en `ActivoJuridicoBoveda` y se registra en la tabla maestra del organismo dentro de `db_entes_federados` vía Outbox.
- **Seguridad en profundidad:** cookies JWT `HttpOnly` + revocación inmediata por `jti` en Redis, cálculo arancelario 100% del lado servidor (anti-*price tampering*), protección anti-IDOR, *rate limiting* (`429`), validación de *Magic Bytes* y bloqueo de PDFs con `/JavaScript` o `/Launch`, sanitización anti-*Path Traversal* (Unix/Windows), anti-replay HMAC (`300 s`) y recuperación de cuenta sin exponer cédula.

### 5. Base de Datos (MER v3.1 en 3FN/BCNF) y Documentación Técnica
- **2 bases de datos aisladas en PostgreSQL 16:**
  - `db_tramitesve`: **74 tablas** en **8 esquemas**, **124 FKs**, **65 `UNIQUE`**, **566 `CHECK`**, valores de identidad/RIF canónicos e inmutables, pivotes `N:M` para RIF (`identidad.registros_fiscales` + `identidad.perfil_registros_fiscales`) y direcciones (`identidad.perfil_direcciones`), y **7 tablas históricas *append-only***.
  - `db_entes_federados`: **16 tablas** en **8 esquemas independientes** accedidos exclusivamente por `gov-interop-ms`.
- **Suite QA verificada:** **37 pruebas automatizadas (`T-01` a `T-37`)** cubriendo E2E, caja blanca, caja negra, seguridad defensiva, caos Outbox, decodificación real de QR con OpenCV y cumplimiento normativo.
- **Documentación técnica incluida en el repositorio:**
  - [MER_BASE_DE_DATOS.md](./MER_BASE_DE_DATOS.md) — Modelo Entidad-Relación v3.1 completo en Mermaid.
  - [DOCUMENTACION_TECNICA_Y_FLUJOS.md](./DOCUMENTACION_TECNICA_Y_FLUJOS.md) — Arquitectura stateless, flujos core y seguridad.
  - [PRUEBAS_AUTOMATIZADAS.md](./PRUEBAS_AUTOMATIZADAS.md) — Guía de ejecución y matriz de las 37 pruebas (`T-01` a `T-37`).

---

## Requerimientos del sistema

### Para despliegue recomendado (Docker Compose — 100% autocontenido)
- **Sistema Operativo:** Linux (Ubuntu / Debian / Canaima GNU/Linux), macOS o Windows con WSL2.
- **Docker Engine:** `>= 24.0`
- **Docker Compose:** `v2` (`docker compose`)
- **Hardware mínimo recomendado:** CPU 2+ núcleos, **4 GB de RAM** (8 GB ideal para compilación simultánea de Next.js + OpenCV/Tesseract), **4 GB de espacio libre en disco**.
- **Puertos locales disponibles:**
  - `3000` — Portal Web Frontend (Next.js)
  - `8080` — Balanceador Nginx (`nginx-lb` → `api-node-1` y `api-node-2`)
  - `8090` — Microservicio Federado de Entes (`gov-interop-ms`)
  - `5433` — PostgreSQL 16 (`db_tramitesve` y `db_entes_federados`)
  - `6379` — Redis 7 Edge
  - `8025` / `1025` — Mailpit (bandeja web y servidor SMTP local)

### Para desarrollo local fuera de contenedores (opcional)
- **Backend:** Python `3.12+`, PostgreSQL `16`, Redis `7`, `tesseract-ocr` + paquete de idioma `tesseract-ocr-spa` y librerías nativas de OpenCV (`libgl1`, `libglib2.0-0`).
- **Frontend:** Node.js `20 LTS` y **`pnpm`** (`corepack enable`).

---

## Paso a paso de instalación / despliegue

### 1. Clonar el repositorio y ubicarse en la rama `desarrollo`
```bash
git clone <URL_DEL_REPOSITORIO>
cd repositorio_tramites
git checkout desarrollo
```

### 2. Configurar variables de entorno
Crea el archivo `.env` a partir de la plantilla base:
```bash
cp .env.example .env
```
*(Por defecto funciona de inmediato sin servicios externos: usa PostgreSQL 16 en Docker, Redis 7 local y Mailpit en `http://127.0.0.1:8025` para visualizar todos los correos y códigos OTP. Si deseas correo SMTP real, configura `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `EMAIL_HOST_USER` y `EMAIL_HOST_PASSWORD` en `.env`.)*

### 3. Construir y levantar toda la plataforma (8 servicios)
```bash
docker compose up --build -d
```
En el primer arranque, `api-node-1` ejecuta automáticamente las migraciones de PostgreSQL (`migrate`) y la carga idempotente del catálogo nacional, los 27 bancos SUDEBAN, la tasa BCV, el grafo DAG inicial y las cuentas de demostración (`seed_data`).

### 4. Verificar que todos los contenedores estén saludables
```bash
docker compose ps
```
Los 8 servicios deben aparecer en estado `Up` / `healthy`:
- `pg-db`, `redis-edge`, `mailpit`, `gov-interop-ms`, `api-node-1`, `api-node-2`, `nginx-lb` y `frontend`.

### 5. Accesos a la aplicación
- **Portal Ciudadano y Backoffice:** http://localhost:3000
- **API Balanceada (Nginx `least_conn`):** http://localhost:8080/api/v1/
- **Salud Microservicio Federado:** http://127.0.0.1:8090/health
- **Bandeja de Correos y OTPs (Mailpit):** http://127.0.0.1:8025
- **Conexión directa a PostgreSQL (pgAdmin / DBeaver):** Host `127.0.0.1`, Puerto `5433`, Usuario `postgres`, Contraseña `hackathon`, Bases de datos `db_tramitesve` y `db_entes_federados`.

### 6. Ejecutar la verificación de calidad (37 pruebas automatizadas + TypeScript)
```bash
# Suite maestra completa (37 pruebas: E2E, seguridad, QR ISO 18004, caos Outbox y normativa)
docker compose exec -T api-node-1 pytest -v tests/test_tramitesve_master_suite.py

# Verificación estricta de tipado TypeScript del frontend
cd frontend && pnpm exec tsc --noEmit
```

### 7. Cuentas de demostración precargadas (`seed_data`)
Contraseña común para todas las cuentas de prueba: **`Demo2026!`**

| Rol / Escenario | Correo electrónico | Uso principal |
| :--- | :--- | :--- |
| Ciudadano con RIF | `ciudadano.con.rif@tramites.gob.ve` | Trámites SAREN/SAIME, Pago Móvil, Bóveda, bloqueo RIF duplicado (`409`). |
| Ciudadano sin RIF | `ciudadano.sin.rif@tramites.gob.ve` | Inscripción de RIF por primera vez ante SENIAT. |
| Adulto Mayor (F 57 / M 65) | `mayor57@tramites.gob.ve` / `mayor65@tramites.gob.ve` | Prioridad automática en autoevaluación, cola y taquilla. |
| Menores (15 / 17 años) | `menor15@tramites.gob.ve` / `menor17@tramites.gob.ve` | Bloqueo por edad y Licencia Juvenil INTT con autorización notariada. |
| Funcionarios (8 entes) | `func.saime@tramites.gob.ve` … `func.mppe@tramites.gob.ve` | Revisión documental, conciliación Pago Móvil, asignación de citas. |
| Jefe de Sede SAREN | `jefe.saren@tramites.gob.ve` | Autorización/corrección de citas `> 1 año`, versionado y Outbox. |
| Presidente SAREN | `presidente.saren@tramites.gob.ve` | Autogestión ejecutiva auditada por OTP. |
| Inspector Anticorrupción | `inspector.saren@tramites.gob.ve` | Auditoría y alertas en solo lectura (`/investigaciones`). |
| Ministro Master | `ministro.master@tramites.gob.ve` | Creación en vivo de entes, trámites y prerrequisitos DAG (`/master`). |
