# TrámitesVE · Plataforma de Gestión Digital de Trámites Públicos

**Hackathon Venezuela Innova 2026 — MinCyT**

Plataforma web y API REST en Tercera Forma Normal (3FN) para que ciudadanos y organizaciones conozcan exactamente por dónde pasa su documentación, carguen recaudos con seguridad criptográfica al ente correspondiente (**SAIME**, **SAREN** y **SENIAT**), sean atendidos por funcionarios de cada institución y sigan cada estado y verificación de su trámite hasta su entrega final con comprobante QR.

---

## Arquitectura de Esquemas PostgreSQL (3FN · 6 Esquemas · UUIDv4)

Todas las tablas del dominio están separadas en **6 esquemas PostgreSQL** claramente diferenciados (con índices compuestos preparados para alta escala y manteniendo `public` solo para tablas internas de Django):

| Esquema | Responsabilidad | Tablas |
| --- | --- | --- |
| `seguridad` | Auditoría inmutable de acciones, descargas y alertas | `audit_log` |
| `identidad` | Identidad unificada de ciudadanos, organizaciones, ubicación, roles y funcionarios | `tipos_documento_identidad`, `estados`, `municipios`, `parroquias`, `direcciones`, `perfiles`, `roles_funcionario`, `asignaciones_funcionario` |
| `institucional` | Red estatal, competencias legales y sedes físicas | `tipos_entidad`, `instituciones`, `sedes` |
| `catalogo` | Catálogo versionado de trámites, recaudos, campos dinámicos, reglas y tasas | `categorias_tramite`, `tipos_recaudo`, `campos_recaudo`, `requisitos`, `tipo_tramites`, `reglas_condicionales`, `opciones_regla`, `tramite_requisitos`, `conceptos_pago` |
| `expedientes` | Motor de expedientes, máquina de estados, documentos firmados, valores dinámicos, tracking y citas | `estados_solicitud`, `estados_documento`, `solicitudes_tramite`, `documentos_solicitud`, `valores_campo_documento`, `historial_estados_solicitud`, `citas_taquilla` |
| `verificaciones` | Registro jurídico de verificaciones (cruces entre entes, auditoría documental, QR en taquilla e integridad criptográfica) | `verificaciones_registro` |

---

## Seguridad Documental y Criptografía

- **BLAKE2b-256 + Sello Autenticado HMAC-SHA3-256:** cada recaudo subido genera una huella criptográfica rápida y compacta de 256 bits (`BLAKE2b-256`, resistente a *length-extension*) firmada con `HMAC-SHA3-256` usando la clave secreta del servidor (`DOCUMENT_HMAC_KEY`), imposibilitando falsificaciones incluso si se altera un archivo o hash.
- **Sin exposición pública de `/media/`:** ningún recaudo privado es accesible por URL pública.
- **Validación binaria y anti-XSS:** verificación de *magic bytes* (`.pdf`, `.jpg`, `.jpeg`, `.png`), sanitización contra *path traversal* y bloqueo de PDFs con payloads activos (`/JavaScript`, `/JS`, `/Launch`, `/EmbeddedFile`).
- **Descarga autenticada verificada:** `GET /api/v1/tramites/documentos/<uuid>/descargar/` autoriza únicamente al titular o a un funcionario activo del ente correspondiente, recalcula `BLAKE2b-256 + HMAC-SHA3-256` antes de entregar el archivo y deja registro en `seguridad.audit_log` y `verificaciones.verificaciones_registro`.

---

## Despliegue Rápido con Docker (Recomendado)

```bash
cp .env.example .env
docker compose up --build
```

Esto levanta automáticamente:
1. **PostgreSQL 16** (`localhost:5432`) creando los **6 esquemas** desde `backend/sql/create_schemas.sql`.
2. **Backend Django** (`http://localhost:8000`) aplicando `migrate` y `seed_data` automáticamente.
3. **Frontend Next.js 16** (`http://localhost:3000`).

---

## Despliegue Manual Local (sin Docker)

### 1. Crear los 6 esquemas en PostgreSQL
```bash
psql -h localhost -U <DB_USER> -d <DB_NAME> -f backend/sql/create_schemas.sql
```

### 2. Ejecutar migraciones, semilla y levantar Backend
```bash
cd backend
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_data
.venv/bin/python manage.py runserver 0.0.0.0:8000
```

### 3. Levantar Frontend
```bash
cd frontend
npm install
npm run dev
```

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

- **Backend:** Python 3, Django 6.1.3 (BSD-3-Clause), Django REST Framework 3.18.3 (BSD), djangorestframework-simplejwt 5.5.1 (MIT), django-cors-headers 4.9.0 (MIT), psycopg2-binary 2.9.13 (LGPL), python-dotenv 1.2.4 (BSD-3-Clause).
- **Base de Datos e Infraestructura:** PostgreSQL 16 (PostgreSQL License), Docker & Docker Compose (Apache-2.0).
- **Frontend:** Next.js 16.4.6 (MIT), React 19.3.0 (MIT), TypeScript 5 (Apache-2.0), Tailwind CSS 4.3.3 (MIT).
- **Iconos y Tipografías de Libre Uso:** Lucide React (`lucide-react`, ISC License), Plus Jakarta Sans, Inter y JetBrains Mono (Google Fonts — SIL Open Font License).
