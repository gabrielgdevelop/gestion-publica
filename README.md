# TrámitesVE · Plataforma de Gestión Digital de Trámites Públicos

**Hackathon Venezuela Innova 2026 — MinCyT**

Plataforma web modular y API REST en Tercera Forma Normal (3FN) para que ciudadanos y organizaciones consulten requisitos exactos en segundos, carguen sus recaudos con seguridad criptográfica ante **SAIME**, **SAREN** y **SENIAT**, sean atendidos por funcionarios de cada institución y sigan cada etapa de su expediente hasta su retiro presencial con comprobante QR.

---

## Arquitectura del Sistema

### Capas y Modularidad (SRP)
- **Backend (`backend/apps/`):** arquitectura en capas por dominio (`models/`, `selectors/`, `services/`, `serializers/`, `views/`, `management/seeders/`), con módulos independientes (`core`, `users`, `instituciones`, `tramites`, `interoperabilidad`).
- **Frontend (`frontend/src/`):** Next.js 16 (App Router + Turbopack + Cache Components) organizado por módulos de negocio (`auth`, `catalogo`, `guia`, `motor-reglas`, `interoperabilidad`, `prevalidacion`, `backoffice`) con hooks de estado separados de los componentes de interfaz.
- **Infraestructura Stateless + BD Externa:** Docker Compose conteneriza por defecto únicamente la capa aplicativa (`backend`, `frontend`) y `redis` (caché efímera, rate-limiting distribuido y revocación de sesiones), manteniendo **PostgreSQL fuera de los contenedores** para permitir balanceo de carga, control por `iptables`/`pg_hba.conf`, réplicas y respaldos dedicados. *(Opcionalmente incluye perfiles `local-db` y `dev-mail` para entornos efímeros).*

---

## Arquitectura de Esquemas PostgreSQL (3FN · 6 Esquemas · UUIDv4)

Todas las tablas del dominio están separadas en **6 esquemas PostgreSQL** claramente diferenciados (con índices compuestos preparados para alta escala y manteniendo `public` solo para tablas internas de Django):

| Esquema | Responsabilidad | Tablas |
| --- | --- | --- |
| `seguridad` | Auditoría inmutable de acciones, accesos, descargas y alertas | `audit_log` |
| `identidad` | Identidad unificada de ciudadanos, organizaciones, ubicación opcional, roles y funcionarios | `tipos_documento_identidad`, `estados`, `municipios`, `parroquias`, `direcciones`, `perfiles`, `roles_funcionario`, `asignaciones_funcionario` |
| `institucional` | Red estatal, competencias legales y sedes físicas | `tipos_entidad`, `instituciones`, `sedes` |
| `catalogo` | Catálogo versionado de trámites, recaudos, campos dinámicos, reglas condicionales y aranceles | `categorias_tramite`, `tipos_recaudo`, `campos_recaudo`, `requisitos`, `tipo_tramites`, `reglas_condicionales`, `opciones_regla`, `tramite_requisitos`, `conceptos_pago` |
| `expedientes` | Motor de expedientes, máquina de estados, documentos firmados, valores dinámicos, seguimiento y citas | `estados_solicitud`, `estados_documento`, `solicitudes_tramite`, `documentos_solicitud`, `valores_campo_documento`, `historial_estados_solicitud`, `citas_taquilla` |
| `verificaciones` | Registro jurídico de verificaciones (cruces entre entes, auditoría documental, QR en taquilla e integridad criptográfica) | `verificaciones_registro` |

---

## Seguridad, Sesiones y Caché Redis

### Autenticación sin `localStorage` (Cookies `HttpOnly` + Redis)
- **Cookies `HttpOnly` + `SameSite=Lax`:** Django emite y valida los JWT (`tramitesve_access` y `tramitesve_refresh`) exclusivamente en cookies `HttpOnly` (`CookieJWTAuthentication`). El frontend **no utiliza `localStorage` ni `sessionStorage`**; hidrata la sesión en memoria desde `GET /api/v1/auth/me/` con `credentials: "include"`.
- **Revocación instantánea en Redis:** al ejecutar `POST /api/v1/auth/logout/`, los `jti` de acceso y refresco quedan revocados al instante en Redis hasta su expiración natural.
- **Verificación por correo HTML (OTP):** el registro valida identidad y correo electrónico mediante código OTP de 6 dígitos enviado en plantilla HTML institucional (SMTP real o Mailpit) con expiración de 10 minutos en Redis. El código nunca se expone en respuestas HTTP.
- **Caché distribuida y throttling en Redis:** catálogo público, categorías y fichas de trámites se sirven desde Redis con invalidación O(1) automática cuando un funcionario versiona un trámite; el rate-limiting (`anon`, `user`, `auth_burst`, `interoperabilidad`, `upload_docs`) se comparte entre múltiples réplicas del backend.

### Seguridad Documental y Criptografía
- **BLAKE2b-256 + Sello Autenticado HMAC-SHA3-256:** cada recaudo subido genera una huella de 256 bits (`BLAKE2b-256`) firmada con `HMAC-SHA3-256` usando `DOCUMENT_HMAC_KEY` en el servidor.
- **Sin exposición pública de `/media/`:** ningún recaudo privado es accesible por URL pública.
- **Validación binaria y anti-XSS:** verificación de *magic bytes* (`.pdf`, `.jpg`, `.jpeg`, `.png`), sanitización contra *path traversal* y bloqueo de PDFs con payloads activos (`/JavaScript`, `/JS`, `/Launch`, `/EmbeddedFile`).
- **Descarga autenticada verificada:** `GET /api/v1/tramites/documentos/<uuid>/descargar/` autoriza únicamente al titular o a un funcionario activo del ente correspondiente, recalcula la integridad criptográfica antes de entregar el archivo y registra la auditoría.

---

## Experiencia de Usuario y Módulos

- **Inicio con buscador directo (`/`):** sistema visual de 3 colores (60% lienzo blanco, 30% marino profundo, 10% azul luminoso de enfoque) con píldora única que enruta directo al módulo interno del trámite al presionar `Enter` (soporta intención natural como *"extravío"*, *"renovar cédula"*, *"RIF"*, *"pasaporte"*), más modo integrado *Ver mi trámite*.
- **Guía paso a paso (`/como-funciona`):** módulo independiente con recorrido animado y explicación de los 6 estados del expediente.
- **Asistente de trámite (`/tramites/[slug]`):** flujo en 3 bloques sin saltos de scroll (*Define tu caso* → *Qué documentos necesitarás* → *Resumen de cobro y total estimado*), validación directa con entes y carga de carpeta digital con QR.
- **Espacio personal (`/mi-panel`):** diseño con barra lateral izquierda separando **Mis trámites**, **Información personal** (datos de identidad, teléfono y ubicación opcional) y **Seguridad** (cambio de correo, cambio de contraseña y cierre de sesión).
- **Backoffice Multi-Institucional (`/backoffice`):** bandeja aislada por institución (`SAIME`, `SAREN`, `SENIAT`, `MINCYT`), revisión documental, transiciones de taquilla y versionado de fichas.
- **Verificación pública QR (`/verificar/[uuid]`):** consulta inmediata de autenticidad y estatus en taquilla.

---

## Despliegue con Docker (Recomendado)

### 1. Configurar variables de entorno
```bash
cp .env.example .env
```
Edita `.env` con las credenciales de tu servidor **PostgreSQL externo**, tus claves criptográficas (`SECRET_KEY` y `DOCUMENT_HMAC_KEY`) y tu servidor SMTP (por ejemplo Gmail con Contraseña de Aplicación).

Si tu PostgreSQL corre localmente en el mismo host Linux, asegúrate de permitir conexiones desde la subred bridge de Docker (`listen_addresses = '*'` en `postgresql.conf` y `host all all 172.16.0.0/12 scram-sha-256` en `pg_hba.conf`) y usa `DB_HOST=host.docker.internal`.

### 2. Crear los 6 esquemas en tu PostgreSQL externo
```bash
psql -h localhost -U <DB_USER> -d <DB_NAME> -f backend/sql/create_schemas.sql
```

### 3. Levantar capa aplicativa (`backend`, `frontend` y `redis`)
```bash
docker compose up --build
```
- **Frontend:** `http://localhost:3000`
- **Backend API:** `http://localhost:8000/api/v1/`

> **Perfiles opcionales (entornos sin PostgreSQL o SMTP externo):**
> ```bash
> docker compose --profile local-db --profile dev-mail up --build
> ```
> Levanta además PostgreSQL 16 en puerto `5433` y Mailpit en `http://localhost:8025`.

---

## Despliegue Manual Local (sin Docker)

```bash
# 1. Esquemas en PostgreSQL
psql -h localhost -U <DB_USER> -d <DB_NAME> -f backend/sql/create_schemas.sql

# 2. Backend Django
cd backend
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_data
.venv/bin/python manage.py runserver 0.0.0.0:8000

# 3. Frontend Next.js (en otra terminal)
cd frontend
pnpm install && pnpm dev
```

---

## Pruebas Automatizadas y CI/CD

- **Suites de pruebas Backend (`apps.users`, `apps.instituciones`, `apps.interoperabilidad`, `apps.tramites`):**
  ```bash
  cd backend
  .venv/bin/python manage.py test apps.users apps.instituciones apps.interoperabilidad apps.tramites
  ```
  Verifican registro OTP sin exposición HTTP, cookies `HttpOnly`, revocación en `logout`, edición de perfil/correo/contraseña, aislamiento por institución, seguridad documental (`magic bytes`, anti-XSS PDF, HMAC-SHA3-256) y máquina de estados completa.
- **Verificación Frontend:**
  ```bash
  cd frontend && npx tsc --noEmit && npm run build
  ```
- **Pipeline GitLab CI/CD:** configurado en [`.gitlab-ci.yml`](.gitlab-ci.yml) con etapas `lint`, `test` (servicio PostgreSQL 16) y `build` para backend y frontend.

---

## Cuentas de Prueba (`seed_data` · clave: `TramitesVE2026*`)

| Perfil | Correo | Contexto / Ente |
| --- | --- | --- |
| Ciudadano (`V-25481920`) | `ciudadano@tramites.ve` | Ciudadano (`/mi-panel`) |
| Organización (`J-401234567`) | `empresa@organizacion.ve` | Organización (`/mi-panel`) |
| Funcionario SAIME | `funcionario.saime@saime.gob.ve` | Backoffice (`SAIME` · Supervisor) |
| Funcionario SAREN | `funcionario.saren@saren.gob.ve` | Backoffice (`SAREN` · Supervisor) |
| Funcionario SENIAT | `funcionario.seniat@seniat.gob.ve` | Backoffice (`SENIAT` · Revisor Técnico) |
| Admin Global MINCYT | `admin@mincyt.gob.ve` | Backoffice Global (`MINCYT`) |

---

## Declaración de Recursos, Frameworks y Librerías de Código Abierto (Paso 4.4)

- **Backend:** Python 3.12, Django 6.1.3 (BSD-3-Clause), Django REST Framework 3.18.3 (BSD), djangorestframework-simplejwt 5.5.1 (MIT), django-cors-headers 4.9.0 (MIT), psycopg2-binary 2.9.13 (LGPL), redis-py 5.2.1 (MIT), python-dotenv 1.2.4 (BSD-3-Clause).
- **Base de Datos, Caché e Infraestructura:** PostgreSQL 16 (PostgreSQL License), Redis 7 (RSALv2/SSPLv1), Docker & Docker Compose (Apache-2.0), GitLab CI/CD.
- **Frontend:** Next.js 16.4.6 (MIT), React 19.3.0 (MIT), TypeScript 5 (Apache-2.0), Tailwind CSS 4.3.3 (MIT).
- **Iconos y Tipografías de Libre Uso:** Lucide React (`lucide-react`, ISC License), Plus Jakarta Sans, Inter y JetBrains Mono (Google Fonts — SIL Open Font License).
