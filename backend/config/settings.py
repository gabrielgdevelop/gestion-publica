import os
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
# Carga .env de la raíz del repositorio y opcionalmente backend/.env (sin sobrescribir variables ya inyectadas por Docker)
load_dotenv(BASE_DIR.parent / ".env", override=False)
load_dotenv(BASE_DIR / ".env", override=False)

SECRET_KEY = os.getenv(
    "SECRET_KEY",
    "django-insecure-tramitesve-dev-only-change-in-prod",
)
DEBUG = os.getenv("DEBUG", "True").lower() == "true"

ALLOWED_HOSTS = [
    h.strip()
    for h in os.getenv(
        "ALLOWED_HOSTS",
        "localhost,127.0.0.1,nginx-lb,api-node-1,api-node-2,backend,testserver",
    ).split(",")
    if h.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "apps.core",
    "apps.users",
    "apps.instituciones",
    "apps.tramites",
    "apps.pagos",
    "apps.interoperabilidad",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

_IN_DOCKER = Path("/.dockerenv").exists()
_RAW_DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
if not _IN_DOCKER and _RAW_DB_HOST in ("host.docker.internal", "pg-db"):
    _RAW_DB_HOST = "127.0.0.1"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("DB_NAME", "db_tramitesve"),
        "USER": os.getenv("DB_USER", "postgres"),
        "PASSWORD": os.getenv("DB_PASSWORD", "hackathon"),
        "HOST": _RAW_DB_HOST,
        "PORT": os.getenv("DB_PORT", "5432"),
        "CONN_MAX_AGE": int(os.getenv("DB_CONN_MAX_AGE", "60")),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es-ve"
TIME_ZONE = "America/Caracas"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# Bóveda documental stateless (montada por bind mount en Docker /app/vault)
VAULT_ROOT = Path(os.getenv("VAULT_ROOT", str(BASE_DIR / "vault")))
MEDIA_URL = "/media/"
MEDIA_ROOT = VAULT_ROOT
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10 MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10 MB

# Claves criptográficas y federación HTTP (0 conexiones directas a db_entes_federados)
DOCUMENT_HMAC_KEY = os.getenv(
    "DOCUMENT_HMAC_KEY",
    "tramitesve-doc-hmac-dev-key-2026",
)
QR_HMAC_SECRET = os.getenv(
    "QR_HMAC_SECRET",
    "tramitesve-qr-hmac-dev-key-2026",
)
GOV_INTEROP_BASE_URL = os.getenv("GOV_INTEROP_BASE_URL", "http://gov-interop-ms:8090").rstrip("/")
GOV_INTEROP_HMAC_SECRET = os.getenv(
    "GOV_INTEROP_HMAC_SECRET",
    "tramitesve-interop-hmac-secret-2026",
)
GOV_INTEROP_TIMEOUT = float(os.getenv("GOV_INTEROP_TIMEOUT", "4.0"))
NODE_NAME = os.getenv("NODE_NAME", os.getenv("HOSTNAME", "api-local"))
# Límite WIP de carga abierta por funcionario (Bounded Least-Busy + Backpressure)
MAX_EXPEDIENTES_ABIERTOS_POR_FUNCIONARIO = int(
    os.getenv("MAX_EXPEDIENTES_ABIERTOS_POR_FUNCIONARIO", "35")
)

# Correo SMTP (por defecto Mailpit en contenedor; console si no se define EMAIL_HOST)
EMAIL_HOST = os.getenv("EMAIL_HOST", "").strip()
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "1025"))
EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "False").lower() == "true"
EMAIL_USE_SSL = os.getenv("EMAIL_USE_SSL", "False").lower() == "true"
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "").strip()
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "").strip()
EMAIL_TIMEOUT = int(os.getenv("EMAIL_TIMEOUT", "10"))
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "notificaciones@tramites.gob.ve")

if EMAIL_HOST:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Redis compartido para caché QR (<50ms), OTP, sesiones stateless y rate-limiting
REDIS_URL = os.getenv("REDIS_URL", "").strip()
if not _IN_DOCKER and "://redis-edge:" in REDIS_URL:
    REDIS_URL = REDIS_URL.replace("://redis-edge:", "://127.0.0.1:")
if REDIS_URL:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": REDIS_URL,
            "KEY_PREFIX": "tramitesve",
        }
    }
else:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "tramites-ve-cache",
        }
    }

CORS_ALLOW_CREDENTIALS = True
CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000,http://localhost:8080,http://127.0.0.1:8080",
    ).split(",")
    if origin.strip()
]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "apps.users.authentication.CookieJWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticatedOrReadOnly",
    ),
    "DEFAULT_THROTTLE_CLASSES": (
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "anon": "120/minute",
        "user": "240/minute",
        "auth_burst": "20/minute",
        "interoperabilidad": "40/minute",
        "upload_docs": "30/minute",
    },
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(hours=4),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=1),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
}

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
