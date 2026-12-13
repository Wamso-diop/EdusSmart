from starlette.middleware.base import BaseHTTPMiddleware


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
            f'microphone=(self "https://{jitsi_domain}"), geolocation=()'
        ),
        "X-Frame-Options": "DENY",
    }


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, jitsi_domain: str):
        super().__init__(app)
        self.headers = security_headers(jitsi_domain)

    async def dispatch(self, request, call_next):
        response = await call_next(request)
        response.headers.update(self.headers)
        return response
