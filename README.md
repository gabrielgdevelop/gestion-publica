# Gestor Digital de Trámites Públicos

Plataforma web para la solicitud, seguimiento en tiempo real y verificación pública (QR) de trámites ciudadanos, construida bajo una arquitectura por capas desacoplada y estándares de seguridad OWASP.

## Arquitectura del Proyecto
* **`/backend`**: API REST en Django + Django REST Framework (Capas: `models`, `selectors`, `services`, `serializers`, `views`).
* **`/frontend`**: Aplicación web en Next.js (App Router) + TypeScript + Tailwind CSS.

---

## Dependencias y Paquetes

### Backend (`/backend/requirements.txt`)
Instalación: `pip install -r requirements.txt`

| Paquete | Propósito / Justificación |
| :--- | :--- |
| `django` | Framework principal del backend y ORM. |
| `djangorestframework` | Construcción de la API REST, serializers y throttling (rate limiting). |
| `djangorestframework-simplejwt` | Autenticación stateless mediante JSON Web Tokens (Access + Refresh). |
| `django-cors-headers` | Control estricto de CORS restringido al dominio del frontend. |
| `psycopg2-binary` | Adaptador de conexión con PostgreSQL. |
| `python-dotenv` | Carga segura de variables de entorno desde `.env`. |
| `python-magic` *(próximo)* | Validación de firma real (magic bytes) en archivos subidos para bloquear malware. |
| `qrcode[pil]` / `reportlab` *(próximo)* | Generación de certificados PDF con código QR verificable. |

### Frontend (`/frontend/package.json`)
Instalación: `npm install`

| Paquete | Propósito / Justificación |
| :--- | :--- |
| `next` | Framework React con App Router y optimización de fuentes/rutas. |
| `react` / `react-dom` | Librería base de interfaz de usuario. |
| `tailwindcss` | Estilos utilitarios para el sistema de diseño institucional. |
| `typescript` | Tipado estático sincronizado con los contratos de la API. |
| `lucide-react` | Set de íconos vectoriales minimalistas y consistentes para la UI. |

---

## Levantar en Local

### 1. Backend
```bash
cd backend
source .venv/bin/activate
python manage.py migrate
python manage.py runserver