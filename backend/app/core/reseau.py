from fastapi import Request


def ip_client(request: Request) -> str:
    """Adresse du client.

    Une seule couche de confiance : en production, uvicorn (--proxy-headers
    --forwarded-allow-ips=127.0.0.1, deploy/edusmart-backend.service) remplace déjà l'adresse par
    celle que transmet nginx, qui l'écrase lui-même (frontend/nginx.conf). Rien n'est relu ici.
    """
    return request.client.host if request.client else "inconnue"
