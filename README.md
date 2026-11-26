# TrámitesVE · Plataforma de Gestión Digital de Trámites Públicos

**Hackathon Venezuela Innova 2026 — MinCyT**

Plataforma web y API REST en Tercera Forma Normal (3FN) para que ciudadanos y organizaciones conozcan exactamente por dónde pasa su documentación, carguen recaudos de forma segura al ente correspondiente (**SAIME**, **SAREN** y **SENIAT**), sean atendidos por funcionarios de cada institución y sigan cada estado de su trámite hasta su entrega final con comprobante QR verificable.

---

## Arquitectura de Esquemas PostgreSQL (3FN + UUIDv4)

Todas las tablas del dominio están separadas en **5 esquemas PostgreSQL** claramente diferenciados (manteniendo `public` únicamente para tablas internas de Django):

| Esquema | Responsabilidad | Tablas |
| --- | --- | --- |
| `seguridad` | Auditoría inmutable de acciones, accesos y descargas | `audit_log` |
| `identidad` | Identidad unificada de ciudadanos, organizaciones, ubicación, roles y funcionarios | `tipos_documento_identidad`, `estados`, `municipios`, `parroquias`, `direcciones`, `perfiles`, `roles_funcionario`, `asignaciones_funcionario` |
| `institucional` | Red estatal, competencias legales y sedes físicas | `tipos_entidad`, `instituciones`, `sedes` |
| `catalogo` | Catálogo versionado de trámites, recaudos, reglas condicionales y tasas | `categorias_tramite`, `tipos_recaudo`, `requisitos`, `tipo_tramites`, `reglas_condicionales`, `opciones_regla`, `tramite_requisitos`, `conceptos_pago` |
| `expedientes` | Motor de expedientes, máquina de estados, documentos seguros, tracking y citas | `estados_solicitud`, `estados_documento`, `solicitudes_tramite`, `documentos_solicitud`, `historial_estados_solicitud`, `citas_taquilla` |

---

## Seguridad Documental y de Aplicación

- **Autenticación JWT** (`rest_framework_simplejwt`) con claims institucionales y **Rate Limiting** (`throttles`) por tipo de operación.
- **Sin exposición pública de `/media/`:** ningún recaudo privado es accesible por URL pública.
- **Validación estricta de archivos:** verificación de *magic bytes* binarios (`.pdf`, `.jpg`, `.jpeg`, `.png`), límite de tamaño configurable, sanitización contra *path traversal* y bloqueo de PDFs con payloads activos (`/JavaScript`, `/JS`, `/Launch`, `/EmbeddedFile`).
- **Descarga autenticada con verificación SHA-256 en tiempo real:** `GET /api/v1/tramites/documentos/<uuid>/descargar/` autoriza únicamente al titular o a un funcionario activo del ente correspondiente, recalcula el SHA-256 antes de entregar el archivo y registra cada acceso en `seguridad.audit_log`.

---

## Despliegue Local Paso a Paso

### 1. Crear esquemas en PostgreSQL
```bash
psql -U <tu_usuario_postgres> -d <tu_base_de_datos> -f backend/sql/create_schemas.sql
```
*(Las migraciones de `core` también verifican y crean estos 5 esquemas automáticamente en PostgreSQL si aún no existen.)*

### 2. Ejecutar migraciones, semilla y levantar Backend (Django)
```bash
cd backend
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_data
.venv/bin/python manage.py runserver 0.0.0.0:8000
```

### 3. Levantar Frontend (Next.js)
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
- **Base de Datos:** PostgreSQL (PostgreSQL License).
- **Frontend:** Next.js 16.4.6 (MIT), React 19.3.0 (MIT), TypeScript 5 (Apache-2.0), Tailwind CSS 4.3.3 (MIT).
- **Iconos y Tipografías de Libre Uso:** Lucide React (`lucide-react`, ISC License), Plus Jakarta Sans, Inter y JetBrains Mono (Google Fonts — SIL Open Font License).
