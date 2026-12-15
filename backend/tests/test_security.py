import pytest

from app.core.config import Settings


def test_security_headers_on_api(client):
    h = client.get("/health").headers
    csp = h["content-security-policy"]
    assert "default-src 'self'" in csp
    assert "frame-src https://meet.jit.si" in csp
    assert "frame-ancestors 'none'" in csp
    assert "unsafe-inline" not in csp and "unsafe-eval" not in csp
    assert h["strict-transport-security"].startswith("max-age=31536000")
    assert h["x-content-type-options"] == "nosniff"
    assert h["referrer-policy"] == "strict-origin-when-cross-origin"
    assert h["x-frame-options"] == "DENY"
    assert "x-request-id" in h


def test_headers_also_on_404(client):
    r = client.get("/nexiste-pas")
    assert r.status_code == 404
    assert "content-security-policy" in r.headers


def test_cors_allows_frontend_origin_only(client):
    pre = {"Access-Control-Request-Method": "GET"}
    ok = client.options("/health", headers={"Origin": "http://front.test", **pre})
    assert ok.headers.get("access-control-allow-origin") == "http://front.test"
    assert ok.headers.get("access-control-allow-credentials") == "true"
    bad = client.options("/health", headers={"Origin": "http://evil.test", **pre})
    assert "access-control-allow-origin" not in bad.headers


def test_prod_requires_jwt_secret():
    with pytest.raises(ValueError, match="JWT_SECRET"):
        Settings(env="prod", jwt_secret="court", _env_file=None)
    Settings(env="prod", jwt_secret="x" * 32, _env_file=None)


def test_prod_hides_docs(settings, monkeypatch):
    from fastapi.testclient import TestClient

    from app.core import config
    from app.main import create_app

    monkeypatch.setenv("ENV", "prod")
    monkeypatch.setenv("JWT_SECRET", "x" * 32)
    config.get_settings.cache_clear()
    c = TestClient(create_app())
    assert c.get("/docs").status_code == 404
    assert c.get("/openapi.json").status_code == 404


def test_access_log_is_json_without_query_string(client):
    import io
    import json
    import logging

    from app.core.logging import JsonFormatter

    buf = io.StringIO()
    h = logging.StreamHandler(buf)
    h.setFormatter(JsonFormatter())
    logging.getLogger("edusmart.access").addHandler(h)
    try:
        client.get("/health?matricule=19G00001")
    finally:
        logging.getLogger("edusmart.access").removeHandler(h)
    line = buf.getvalue().strip().splitlines()[-1]
    rec = json.loads(line)
    assert rec["path"] == "/health" and rec["status"] == 200 and rec["method"] == "GET"
    assert "19G00001" not in line


def test_json_formatter_includes_exception():
    import json
    import logging

    from app.core.logging import JsonFormatter

    try:
        raise ValueError("boum")
    except ValueError:
        import sys

        rec = logging.LogRecord("x", logging.ERROR, "", 0, "échec", None, sys.exc_info())
    out = json.loads(JsonFormatter().format(rec))
    assert out["msg"] == "échec" and "boum" in out["exc"]


def test_settings_validation(monkeypatch):
    with pytest.raises(ValueError):
        Settings(env="production", _env_file=None)  # faute de frappe refusée
    with pytest.raises(ValueError, match="FRONTEND_ORIGIN"):
        Settings(env="dev", frontend_origin="*", _env_file=None)
    with pytest.raises(ValueError):
        Settings(backup_hour=24, _env_file=None)
    a, b = Settings(env="dev", _env_file=None), Settings(env="dev", _env_file=None)
    assert len(a.jwt_secret) >= 32 and a.jwt_secret != b.jwt_secret  # jamais de clé vide
    # Sans ENV, c'est la production : JWT_SECRET exigé (sûr par défaut).
    monkeypatch.delenv("ENV", raising=False)
    with pytest.raises(ValueError, match="JWT_SECRET"):
        Settings(_env_file=None)


def test_unhandled_error_is_500_with_headers_and_logged(settings):
    import io
    import json
    import logging

    from fastapi.testclient import TestClient

    from app.core.logging import JsonFormatter
    from app.main import create_app

    app = create_app()

    @app.get("/boum/{matricule}")
    def boum(matricule: str):
        raise RuntimeError("panne")

    buf = io.StringIO()
    h = logging.StreamHandler(buf)
    h.setFormatter(JsonFormatter())
    logging.getLogger("edusmart.access").addHandler(h)
    try:
        r = TestClient(app, raise_server_exceptions=False).get("/boum/19G00001")
    finally:
        logging.getLogger("edusmart.access").removeHandler(h)
    assert r.status_code == 500
    assert r.json() == {"detail": "Erreur interne du serveur"}
    assert "content-security-policy" in r.headers
    rec = json.loads(buf.getvalue().strip().splitlines()[-1])
    assert rec["status"] == 500
    assert rec["path"] == "/boum/{matricule}"  # modèle de route : pas de matricule dans les logs
    assert "19G00001" not in buf.getvalue()


def test_swagger_without_csp_in_dev_only(client):
    assert "content-security-policy" not in client.get("/docs").headers
    assert "content-security-policy" in client.get("/health").headers


def test_prod_has_no_cors(settings, monkeypatch):
    from fastapi.testclient import TestClient

    from app.core import config
    from app.main import create_app

    monkeypatch.setenv("ENV", "prod")
    monkeypatch.setenv("JWT_SECRET", "x" * 32)
    config.get_settings.cache_clear()
    r = TestClient(create_app()).get("/health", headers={"Origin": "http://front.test"})
    assert "access-control-allow-origin" not in r.headers


def test_uvicorn_logs_go_through_json_root():
    import logging

    from app.core.logging import JsonFormatter, setup_logging

    logging.getLogger("uvicorn.error").addHandler(logging.NullHandler())
    setup_logging()
    lg = logging.getLogger("uvicorn.error")
    assert lg.handlers == [] and lg.propagate
    assert isinstance(logging.getLogger().handlers[0].formatter, JsonFormatter)


def test_adresse_postgres_normalisee():
    # Supabase et Render donnent « postgres(ql)://… » : le pilote psycopg est ajouté.
    for brute in ("postgres://u:p@h:5432/db", "postgresql://u:p@h:5432/db"):
        s = Settings(env="dev", database_url=brute, _env_file=None)
        assert s.database_url == "postgresql+psycopg://u:p@h:5432/db" and not s.est_sqlite
    assert Settings(env="dev", _env_file=None).est_sqlite
