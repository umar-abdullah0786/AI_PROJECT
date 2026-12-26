import os
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db.session import session_factory
from app.models import ModelVersion
from sqlalchemy import select

@pytest.mark.skipif(os.getenv("RUN_MYSQL_INTEGRATION") != "1", reason="Requires migrated and seeded MySQL/MariaDB")
def test_real_mysql():
    assert TestClient(app).get("/api/v1/status").status_code == 200
    with session_factory()() as db:
        rows = db.scalars(select(ModelVersion)).all()
        assert len(rows) == 1
        assert rows[0].model_name == "Logistic Regression" and not rows[0].active

    response=TestClient(app).post("/api/v1/auth/login",json={"email":"patient@medisense.test","password":"DemoPass123!"})
    assert response.status_code==200,response.text
    token=response.json()["access_token"]
    result=TestClient(app).get("/api/v1/patients/me/vitals",headers={"Authorization":"Bearer "+token})
    assert result.status_code==200 and isinstance(result.json(),list)
