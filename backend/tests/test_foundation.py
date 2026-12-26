from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from sqlalchemy.exc import OperationalError
from app.main import app

client = TestClient(app)

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "service": "medisense-api", "version": "1.0.0"}

def test_ready():
    conn = MagicMock()
    conn.execute.return_value.scalar_one_or_none.return_value = "0002_platform"
    with patch("app.api.v1.status.get_engine") as engine:
        engine.return_value.connect.return_value.__enter__.return_value = conn
        r = client.get("/api/v1/status")
    assert r.status_code == 200 and r.json()["migration"] == "applied"

def test_db_failure_does_not_leak_details():
    with patch("app.api.v1.status.get_engine") as engine:
        engine.return_value.connect.side_effect = OperationalError("secret", {}, Exception())
        r = client.get("/api/v1/status")
    assert r.status_code == 503 and r.json()["database"] == "unavailable"
    assert "secret" not in r.text

def test_missing_migration():
    conn = MagicMock()
    conn.execute.return_value.scalar_one_or_none.return_value = None
    with patch("app.api.v1.status.get_engine") as engine:
        engine.return_value.connect.return_value.__enter__.return_value = conn
        r = client.get("/api/v1/status")
    assert r.status_code == 503
    assert r.json()["migration"] == "not_verified"

def test_clinical_access_requires_sign_in():
    assert client.get("/api/v1/patients/me").status_code == 401
    assert client.post("/api/v1/assessments", json={}).status_code == 401

def test_untrusted_origin():
    r = client.get("/health", headers={"Origin": "https://untrusted.example"})
    assert "access-control-allow-origin" not in r.headers
