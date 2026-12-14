from pathlib import Path

import pytest
from app.config import settings
settings.MONGODB_URL = "mock"
settings.ENVIRONMENT = "test"

from fastapi.testclient import TestClient
from app.main import app


MOCK_DB_PATH = Path(__file__).resolve().parents[1] / "fieldnexa_mock_db.json"


@pytest.fixture(autouse=True)
def isolated_storage(tmp_path, monkeypatch):
    # Keep regression tests completely separate from persisted local data.
    from app import mock_database
    monkeypatch.setattr(mock_database, 'MOCK_DB_PATH', tmp_path / 'test_db.json')


@pytest.fixture()
def client(isolated_storage):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def admin_token(client):
    res = client.post(
        "/auth/login",
        json={"username": "sahil", "password": "password123", "platform": "web"},
    )
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


@pytest.fixture()
def tech_token(client):
    res = client.post(
        "/auth/login",
        json={"username": "sarun", "password": "password123", "platform": "mobile"},
    )
    assert res.status_code == 200, res.text
    return res.json()["access_token"]

