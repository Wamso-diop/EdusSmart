import logging

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

log = logging.getLogger("edusmart.errors")


def build_csp(jitsi_domain: str) -> str:
    j = f"https://{jitsi_domain}"
    return "; ".join(
        [
            "default-src 'self'",
            f"script-src 'self' {j}",
            f"frame-src {j}",
            f"connect-src 'self' wss://{jitsi_domain}",
            "img-src 'self' data:",
            "style-src 'self'",
            "object-src 'none'",
            "base-uri 'self'",
            "frame-ancestors 'none'",
            "form-action 'self'",
        ]
    )


def security_headers(jitsi_domain: str) -> dict[str, str]:
    return {
        "Content-Security-Policy": build_csp(jitsi_domain),
        "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Permissions-Policy": (
            f'camera=(self "https://{jitsi_domain}"), '
            f'microphone=(self "https://{jitsi_domain}"), '
            f'display-capture=(self "https://{jitsi_domain}"), geolocation=()'
        ),
        "X-Frame-Options": "DENY",
    }


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Couche la plus externe : pose les en-têtes même sur une erreur 500 non gérée."""

    def __init__(self, app, jitsi_domain: str, swagger_ok: bool = False):
        super().__init__(app)
        self.headers = security_headers(jitsi_domain)
        self.swagger_ok = swagger_ok  # hors prod, /docs (Swagger via CDN) doit s'afficher

    async def dispatch(self, request, call_next):
        try:
            response = await call_next(request)
        except Exception:
            log.exception("erreur non gérée")
            response = JSONResponse({"detail": "Erreur interne du serveur"}, status_code=500)
        response.headers.update(self.headers)
        if self.swagger_ok and (
            request.url.path == "/docs" or request.url.path.startswith("/docs/")
        ):
            del response.headers["Content-Security-Policy"]
        return response
