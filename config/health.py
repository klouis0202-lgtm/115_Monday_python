from uuid import uuid4

from django.core.cache import cache
from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.views.decorators.http import require_safe
from redis.exceptions import RedisError


@require_safe
def readiness(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            database_ok = cursor.fetchone() == (1,)
        cache_key = f"classroom-health:{uuid4()}"
        cache.set(cache_key, "ok", timeout=10)
        cache_ok = cache.get(cache_key) == "ok"
    except (DatabaseError, RedisError):
        database_ok = cache_ok = False
    ready = database_ok and cache_ok
    return JsonResponse(
        {"status": "ok" if ready else "unavailable"},
        status=200 if ready else 503,
        headers={"Cache-Control": "no-store"},
    )
