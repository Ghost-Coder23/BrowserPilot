from django.http import JsonResponse
from django.db import connection
from django.db.utils import OperationalError


def health(request):
    try:
        connection.ensure_connection()
        database = "ok"
    except OperationalError:
        database = "unavailable"
    status = 200 if database == "ok" else 503
    return JsonResponse({"status": "ok" if status == 200 else "degraded", "database": database}, status=status)
