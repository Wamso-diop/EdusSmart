import pytest

from app.core.config import Settings


def test_security_headers_on_api(client):
    h = client.get("/health").headers
    csp = h["content-security-policy"]
    assert "default-src 'self'" in csp
    assert "frame-src https://8x8.vc" in csp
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
