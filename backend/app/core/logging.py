import json
import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware

access_log = logging.getLogger("edusmart.access")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        data = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        data.update(getattr(record, "extra_fields", {}))
        if record.exc_info:
            data["exc"] = self.formatException(record.exc_info)
        return json.dumps(data, ensure_ascii=False)


def setup_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(logging.INFO)
    for name in ("uvicorn", "uvicorn.error"):  # uvicorn passe aussi par le format JSON
        logging.getLogger(name).handlers = []
        logging.getLogger(name).propagate = True
    logging.getLogger("uvicorn.access").disabled = True  # remplacé par AccessLogMiddleware


class AccessLogMiddleware(BaseHTTPMiddleware):
    """Méthode, modèle de route, statut, durée. Ni corps, ni query, ni IP : rien de personnel."""

    async def dispatch(self, request, call_next):
        request_id = uuid.uuid4().hex[:12]
        start = time.perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
        finally:
            # Modèle de route (/etudiants/{matricule}) et non le chemin réel : pas de donnée perso.
            route = request.scope.get("route")
            access_log.info(
                "request",
                extra={
                    "extra_fields": {
                        "request_id": request_id,
                        "method": request.method,
                        "path": getattr(route, "path", None) or "(hors route)",
                        "status": status,
                        "ms": round((time.perf_counter() - start) * 1000, 1),
                    }
                },
            )
        response.headers["X-Request-ID"] = request_id
        return response
