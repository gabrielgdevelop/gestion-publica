# repositorio_tramites

## Participantes

- Gabriel González

## Descripción del proyecto

Si tuvieras que registrar un automóvil, ¿a dónde iría? Posiblemente conozca la respuesta porque posee uno y fue al INTT o ha escuchado del mismo. Pero, si le preguntara algo más detallado: ¿cuáles cree que son los documentos que le faltan por registrar? Empezaría a contar 2, quizás 3, pero llegaría hasta ahí.

En **TrámitesVE** *(muy original, por cierto)* nos enfocamos en que usted haga cualquier trámite en unos simples clics; no solo eso, te muestra qué documentos te falta registrar por tu edad y por lo que se espera que tengas registrado.

Todos los trámites se gestionan acá y, una vez aprobado por un funcionario, pasa automáticamente al ente correspondiente y no te preocuparás por más nada.

---

## Alcance

La idea detrás de TrámitesVE es sencilla de explicar y exigente de construir: que el ciudadano no tenga que adivinar leyes, perseguir oficinas ni repetir papeles, mientras por debajo corre una arquitectura estatal seria, auditable y a prueba de fallos.

### 1. Un solo lugar para 8 entes (y los que vengan mañana)
- ¿Para qué abrir ocho portales distintos si tu vida legal es una sola? TrámitesVE unifica **SAIME**, **SENIAT**, **SAREN**, **INTT**, **SUNAVI / Catastro**, **SAPI**, **RNC** y **MPPE / CDCE** con 13 trámites reales precargados.
- **Historial Jurídico por edad:** el sistema cruza tu edad legal en Venezuela (`0–8`, `9–15`, `16–17`, `18+` y **Prioridad Adulto Mayor** `F ≥ 55` / `M ≥ 60`) y te dice exactamente qué documentos esenciales te corresponden y cuáles te faltan, sin llenarte la pantalla de trámites opcionales que ni siquiera has pedido.
- **Orden lógico imposible de saltarse (DAG):** si necesitas cédula para sacar RIF, o partida de nacimiento para pedir notas certificadas, un **Grafo Acíclico Dirigido (DAG)** te guía y bloquea pasos fuera de orden (`409`). Además, desde `/master`, el **Ministro Master** puede crear nuevas instituciones, publicar trámites y conectar prerrequisitos en vivo con validación matemática **DFS 3-colores** para impedir dependencias circulares.

### 2. Sube un documento una vez, úsalo siempre... y entérate 30 días antes de que venza
- **Bóveda Digital (*Once-Only*):** cada recaudo que un funcionario aprueba queda validado por *Magic Bytes*, sellado con **BLAKE2b-256 + HMAC-SHA3-256** e inmutable en tu bóveda. Si otro ente te lo pide mañana, el sistema lo adjunta solo.
- **Aviso automático con 30 días de anticipación:** nadie revisa la fecha de vencimiento de sus papeles todos los días. TrámitesVE vigila tu bóveda en segundo plano y al iniciar sesión: si un documento está a **30 días o menos de vencer** (o ya venció), bloquea su reutilización expirada, te alerta en `/mi-panel` con botón directo **Renovar ahora** y te envía exactamente **un correo de aviso** (sin spam, protegido con `SELECT FOR UPDATE SKIP LOCKED` e idempotencia). Al aprobarse tu renovación, el ciclo de vigencia se reinicia automáticamente.

### 3. La ley venezolana convertida en código (y sin cobrar un bolívar de más)
- **Identidad verificada sin APIs de terceros:** al registrarte, un pipeline local (**Pillow EXIF + OpenCV + Tesseract**) valida tu cédula venezolana aunque la foto venga girada, y cruza la identidad con el registro estatal.
- **Reglas reales de 2026 aplicadas al instante:**
  - **SAIME:** cédula gratuita para venezolanos, pasaporte ordinario (`$108 / $162 / $216`) y habilitado 48h (`$290 / $310 / $350`, retiro exclusivo en Centro Simón Bolívar), vigencia diferenciada (`5` años `< 12` / `10` años `≥ 12`) y bloqueo si tienes un pasaporte extraviado sin anular.
  - **SENIAT:** algoritmo oficial **Módulo 11** para RIF, bloqueo `409` con redirección inteligente si ya tienes RIF y conmutación a Recuperación/Actualización.
  - **SAREN:** protocolización de título, partida certificada y constitución de empresa con **exoneración legal a PyMEs (`$0.00`, Providencia 002 Art. 6)** frente a C.A. ordinaria (`$120.00`).
  - **MPPE / CDCE:** diagnóstico por **Código DEA** que detecta si tu plantel cerró y te enruta sin costo a la Zona Educativa (CDCE).
- **Pago Móvil interbancario (27 bancos SUDEBAN) blindado:** el servidor calcula el arancel (cero manipulación de precios desde el navegador), congela la tasa **BCV** por 24 horas (`410 Gone` al expirar), valida prefijos telefónicos venezolanos y fechas, bloquea referencias repetidas con `UNIQUE(banco, referencia, fecha)` (`409`), exige verificación del funcionario y bloquea con `423 Locked` + alerta a Inspectoría al 3.er intento fallido.

### 4. Comprobante QR real en taquilla y envío garantizado al ente
- **Código QR ISO/IEC 18004 real + PDF oficial:** nada de adornos; el QR generado en servidor (ECC-M, alto contraste, origen dinámico) se escanea al instante con cualquier teléfono y consulta **Redis Edge en `< 50 ms`** con respuesta polimórfica (datos protegidos para terceros, expediente completo en taquilla para el funcionario) e invalidación inmediata en cada cambio de estado.
- **¿Qué pasa si el sistema del ente está caído cuando te aprueban?** No pierdes tu trámite. Todo registro aprobado viaja mediante **Transactional Outbox (`SELECT FOR UPDATE SKIP LOCKED`)** firmado con **HMAC-SHA256** hacia `gov-interop-ms`: si el ente falla, el evento queda en cola y se reintenta de forma idempotente hasta quedar asentado en el organismo correspondiente.
- **Correos claros de principio a fin:** recibes aviso cuando tus recaudos entran en revisión y cuando tu cita o retiro está listo (con día, fecha, hora y dirección exacta de la sede).

### 5. Backoffice justo, rápido y anticorrupción
- **RBAC `N:M` real (8 roles, 7 permisos atómicos) + Dual Context JWT:** separa limpiamente ciudadanos, funcionarios N1/N2, Jefes de Sede, Presidentes, Inspectores (solo lectura) y Ministro Master.
- **Sin cuellos de botella humanos (*Bounded Least-Busy*):** ningún funcionario se satura infinitamente; cada uno tiene un tope de expedientes abiertos (`MAX_EXPEDIENTES_ABIERTOS_POR_FUNCIONARIO = 35`), el excedente espera ordenado en cola institucional (*Backpressure*) y, al cerrarse un caso, el sistema hace *Pull* automático dando prioridad primero al **Adulto Mayor**.
- **Anticorrupción en serio:**
  - Un funcionario de un ente jamás puede ver, tocar ni recibir correos de otro ente (`403` + `AlertaAnticorrupcion`).
  - Si un subordinado intenta patear una cita a **más de 1 año**, el sistema exige justificación, retiene en `PENDIENTE_SUPERIOR`, levanta alerta y obliga al Jefe de Sede o Presidente a aprobarla o corregirla.
  - Nadie puede auto-aprobarse por vía ordinaria (`403`). Solo un Presidente puede ejecutar autogestión auditada con OTP institucional + justificación escrita, notificando al instante a Inspectoría y Ministro Master.
  - Todo cambio crítico queda congelado en **7 tablas históricas *append-only*** (imposibles de editar o borrar) y cookies JWT `HttpOnly` con revocación en Redis, bloqueo de PDFs con `/JavaScript`, anti-*Path Traversal*, anti-IDOR y *rate limiting* (`429`).

### 6. Base de datos 3FN/BCNF y documentación técnica incluida
- **`db_tramitesve` (PostgreSQL 16):** **74 tablas de negocio** en **8 esquemas**, **124 FKs**, **65 `UNIQUE`**, **566 `CHECK`**, identidad/RIF canónicos e inmutables y pivotes `N:M` para RIF y direcciones *(aislada de la BD de simulacro `db_entes_federados` de 16 tablas)*.
- **38 pruebas automatizadas (`T-01` a `T-38`):** cubren E2E, caja blanca, caja negra, seguridad defensiva, caos Outbox, lectura real de QR con OpenCV, alertas de vencimiento a 30 días y marco legal venezolano.
- **Documentación lista en el repositorio:**
  - [MER_COMPLETO_DB_TRAMITESVE.md](./MER_COMPLETO_DB_TRAMITESVE.md) — **MER completo unificado** de las 74 tablas + 124 FKs de `db_tramitesve` (excluyendo la BD de entes).
  - [MER_BASE_DE_DATOS.md](./MER_BASE_DE_DATOS.md) — MER detallado por dominio y decisiones de normalización 3FN/BCNF.
  - [DOCUMENTACION_TECNICA_Y_FLUJOS.md](./DOCUMENTACION_TECNICA_Y_FLUJOS.md) — Arquitectura *stateless*, flujos internos y blindaje de seguridad.
  - [PRUEBAS_AUTOMATIZADAS.md](./PRUEBAS_AUTOMATIZADAS.md) — Guía de ejecución y matriz de las 38 pruebas (`T-01` a `T-38`).

---

## Requerimientos del sistema

No necesitas instalar media docena de bases de datos ni pelearte con dependencias de OCR en tu máquina: todo el ecosistema corre listo dentro de Docker Compose.

### Opción recomendada (Docker Compose — 100% autocontenido)
- **Sistema Operativo:** Linux (Ubuntu / Debian / Canaima GNU/Linux), macOS o Windows con WSL2.
- **Docker Engine:** `>= 24.0` y **Docker Compose v2** (`docker compose`).
- **Equipo mínimo:** CPU de 2+ núcleos, **4 GB de RAM** (8 GB cómodos al compilar Next.js + OpenCV/Tesseract) y **4 GB libres en disco**.
- **Puertos locales libres:**
  - `3000` — Portal Ciudadano y Backoffice (Next.js)
  - `8080` — Balanceador Nginx (`nginx-lb` → `api-node-1` y `api-node-2` con `least_conn`)
  - `8090` — Microservicio Federado de Entes (`gov-interop-ms`)
  - `5433` — PostgreSQL 16 (`db_tramitesve` y `db_entes_federados`)
  - `6379` — Redis 7 Edge (QR `< 50 ms`, OTP, *throttling* y revocación JWT)
  - `8025` / `1025` — Mailpit (bandeja web local para ver correos, avisos de vencimiento y OTPs)

### Opción manual sin contenedores (solo si desarrollas fuera de Docker)
- **Backend:** Python `3.12+`, PostgreSQL `16`, Redis `7`, `tesseract-ocr` + `tesseract-ocr-spa` y librerías OpenCV (`libgl1`, `libglib2.0-0`).
- **Frontend:** Node.js `20 LTS` y **`pnpm`** (`corepack enable`).

---

## Paso a paso de instalación / despliegue

En menos de 5 minutos tienes toda la plataforma arriba, con datos realistas sembrados y lista para probar.

### 1. Clona el repositorio y pásate a la rama `desarrollo`
```bash
git clone <URL_DEL_REPOSITORIO>
cd repositorio_tramites
git checkout desarrollo
```

### 2. Crea tu archivo de entorno `.env`
```bash
cp .env.example .env
```
*(Así como viene ya funciona al instante: usa PostgreSQL 16, Redis 7 y Mailpit en `http://127.0.0.1:8025` para que veas todos los correos y códigos OTP en vivo. Si quieres salir con SMTP real, solo rellena `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `EMAIL_HOST_USER` y `EMAIL_HOST_PASSWORD` en `.env`.)*

### 3. Construye y levanta los 8 servicios con un solo comando
```bash
docker compose up --build -d
```
En el arranque, `api-node-1` aplica automáticamente las migraciones de PostgreSQL (`migrate`), carga de forma idempotente el catálogo nacional, los 27 bancos SUDEBAN, la tasa BCV, el grafo DAG y las cuentas demo (`seed_data`), y activa el monitor automático de vencimientos a 30 días.

### 4. Confirma que los 8 contenedores estén arriba y sanos
```bash
docker compose ps
```
Debes ver `Up` / `healthy` en: `pg-db`, `redis-edge`, `mailpit`, `gov-interop-ms`, `api-node-1`, `api-node-2`, `nginx-lb` y `frontend`.

### 5. Entra y pruébalo
- **Portal Web y Backoffice:** http://localhost:3000
- **API Balanceada (Nginx):** http://localhost:8080/api/v1/
- **Salud Microservicio Federado:** http://127.0.0.1:8090/health
- **Bandeja de Correos y OTPs (Mailpit):** http://127.0.0.1:8025
- **PostgreSQL directo (DBeaver / pgAdmin):** Host `127.0.0.1`, Puerto `5433`, Usuario `postgres`, Contraseña `hackathon`, BD `db_tramitesve`.

### 6. Verifica que todo pasa (38 pruebas + TypeScript)
```bash
# Suite maestra completa (38 pruebas: E2E, seguridad, QR ISO 18004, vencimientos 30d, caos Outbox y leyes 2026)
docker compose exec -T api-node-1 pytest -v tests/test_tramitesve_master_suite.py

# Chequeo estricto de tipos del frontend
cd frontend && pnpm exec tsc --noEmit
```

### 7. Cuentas listas para probar (`seed_data`)
Contraseña común para todas las cuentas de demostración: **`Demo2026!`**

| Rol / Escenario | Correo electrónico | Qué puedes probar rápido |
| :--- | :--- | :--- |
| Ciudadano con RIF | `ciudadano.con.rif@tramites.gob.ve` | Trámites SAREN/SAIME, Pago Móvil, Bóveda, aviso 30 días, bloqueo RIF duplicado (`409`). |
| Ciudadano sin RIF | `ciudadano.sin.rif@tramites.gob.ve` | Inscripción de RIF por primera vez ante el SENIAT. |
| Adulto Mayor (F 57 / M 65) | `mayor57@tramites.gob.ve` / `mayor65@tramites.gob.ve` | Prioridad automática en autoevaluación, cola y taquilla. |
| Menores (15 / 17 años) | `menor15@tramites.gob.ve` / `menor17@tramites.gob.ve` | Bloqueo legal por edad y Licencia Juvenil INTT con autorización notariada. |
| Funcionarios (8 entes) | `func.saime@tramites.gob.ve` … `func.mppe@tramites.gob.ve` | Revisión documental, conciliación Pago Móvil, citas y registro automático al ente. |
| Jefe de Sede SAREN | `jefe.saren@tramites.gob.ve` | Aprobación/corrección de citas `> 1 año`, versionado y consola Outbox. |
| Presidente SAREN | `presidente.saren@tramites.gob.ve` | Autogestión ejecutiva auditada con OTP institucional. |
| Inspector Anticorrupción | `inspector.saren@tramites.gob.ve` | Alertas y auditoría en modo solo lectura (`/investigaciones`). |
| Ministro Master | `ministro.master@tramites.gob.ve` | Creación en vivo de nuevos entes, trámites y reglas DAG (`/master`). |
