import socket
from django.conf import settings
from django.core.cache import cache
from django.db import connection
from django.http import JsonResponse
from django.utils import timezone


def health_check(request):
    """Endpoint stateless de salud para Nginx load-balancer y validación de failover."""
    db_ok = True
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        db_ok = False

    cache_ok = True
    try:
        cache.set("health:ping", "ok", timeout=5)
        cache_ok = cache.get("health:ping") == "ok"
    except Exception:
        cache_ok = False

    status_code = 200 if (db_ok and cache_ok) else 503
    node_id = getattr(settings, "NODE_NAME", socket.gethostname())
    resp = JsonResponse(
        {
            "status": "ok" if status_code == 200 else "degraded",
            "node": node_id,
            "hostname": socket.gethostname(),
            "database": "ok" if db_ok else "error",
            "cache": "ok" if cache_ok else "error",
            "timestamp": timezone.now().isoformat(),
        },
        status=status_code,
    )
    resp["X-App-Node"] = node_id
    return resp
