import asyncio
import csv
import io
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.auth import utils
from app.routers import auth, billing, public
from app.routers.export import _write_csv
from app.utils import cloudinary_helper as photos


def test_browser_and_mobile_sessions(monkeypatch):
    app = FastAPI()
    app.include_router(auth.router)
    db = MagicMock()
    db.users.find_one = AsyncMock(return_value=dict(
        user_id="test", username="staff", status="active", role="super_admin",
        created_at="2026-01-01", password_hash="test-only"))
    db.users.update_one = AsyncMock()
    db.push_tokens.update_many = AsyncMock()
    for module in (auth, utils):
        monkeypatch.setattr(module, "get_db", lambda: db)
    monkeypatch.setattr(auth, "enforce_rate_limit", AsyncMock())
    monkeypatch.setattr(auth, "verify_password", lambda *_: True)
    client = TestClient(app, base_url="https://testserver")
    data = {"username": "staff", "password": "test-only", "platform": "web"}
    res = client.post("/auth/login", json=data, headers={"X-Web-Session": "cookie"})
    assert res.status_code == 200 and "access_token" not in res.json()
    assert all(flag in res.headers["set-cookie"].lower() for flag in ("httponly", "secure", "samesite=lax"))
    assert client.get("/auth/me").status_code == 200
    assert client.post("/auth/logout").status_code == 403
    assert client.post("/auth/logout", headers={"X-CSRF-Token": "wrong"}).status_code == 403
    assert client.post("/auth/logout", headers={"X-CSRF-Token": res.json()["csrf"]}).status_code == 200
    assert client.get("/auth/me").status_code == 401
    token = utils.create_access_token({"sub": "test", "token_use": "access", "token_version": 0})
    assert client.post("/auth/logout", headers={"Authorization": f"Bearer {token}"}).status_code == 200


def test_tracking(monkeypatch):
    db = MagicMock()
    db.jobs.find_one = AsyncMock(return_value=dict(job_id="J", phone_number="1234567890",
        location="private", complaint="private", customer_name="private", assigned_staff_name="private"))
    monkeypatch.setattr(public, "get_db", lambda: db)
    monkeypatch.setattr(public, "enforce_rate_limit", AsyncMock())
    app = FastAPI()
    app.include_router(public.router)
    client = TestClient(app)
    assert client.post("/public/track/J", json={"phone_number": "4567890"}).status_code == 404
    result = client.post("/public/track/J", json={"phone_number": "1234567890"})
    assert result.status_code == 200 and "private" not in result.text and "1234567890" not in result.text


def test_csv_and_rounding():
    stream = io.StringIO()
    _write_csv(stream, [{"name": "=1"}, {"other": "+2"}])
    assert list(csv.reader(stream.getvalue().splitlines())) == [["name", "other"], ["'=1", ""], ["", "'+2"]]
    assert billing.calc_profit(3, 0, 0.325, 0)[0] == 2.68


def test_no_inline_upload(monkeypatch):
    monkeypatch.setattr(photos.settings, "CLOUDINARY_CLOUD_NAME", None)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(photos.upload_image_bytes(b"\xff\xd8\xffimage"))
    assert exc.value.status_code == 503
