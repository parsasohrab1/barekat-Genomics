"""Hosted demo exposes only authenticated, read-only synthetic metadata."""
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from barekat_genomics.core.config import get_settings
from barekat_genomics.core.database import get_db
from barekat_genomics.hosted_seed import seed
from barekat_genomics.models import Patient


def test_seed_and_read_only_api(db_engine, monkeypatch):
    monkeypatch.setattr(get_settings(), "auth_enabled", True)
    from barekat_genomics import hosted_demo

    sessions = sessionmaker(bind=db_engine, autoflush=False)
    email, password = "demo-admin@mygen.local", "test-demo-password-123"
    with sessions() as db:
        seed(db, email, password)
        seed(db, email, password)
        assert db.query(Patient).count() == 3

    def override_db():
        with sessions() as db:
            yield db

    hosted_demo.api.dependency_overrides[get_db] = override_db
    try:
        with TestClient(hosted_demo.app) as client:
            assert client.get("/api/v1/patients/").status_code == 401
            login = client.post("/api/v1/auth/login", data={"username": email, "password": password})
            assert login.status_code == 200
            headers = {"Authorization": "Bearer " + login.json()["access_token"]}
            assert len(client.get("/api/v1/patients/", headers=headers).json()) == 3
            reports = client.get("/api/v1/reports/", headers=headers)
            assert reports.status_code == 200 and len(reports.json()) == 2
            assert client.post("/api/v1/patients/", headers=headers, json={}).status_code == 403
            assert client.post("/api/v1/pipeline/run", headers=headers, json={}).status_code == 403
            assert client.get("/api/v1/organizations/", headers=headers).status_code == 403
    finally:
        hosted_demo.api.dependency_overrides.clear()


def test_seed_refuses_existing_data(db_session):
    import pytest
    with pytest.raises(ValueError, match="non-demo"):
        seed(db_session, "demo-admin@mygen.local", "test-demo-password-123")
