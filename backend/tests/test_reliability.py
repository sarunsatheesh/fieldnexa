import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from pymongo.errors import ConnectionFailure, DuplicateKeyError

from app import main
from app.utils import job_reminders as reminders


def test_readiness_recovers_without_restart(monkeypatch):
    # No lifespan: never open an application database or run real reminders.
    db = MagicMock()
    db.command = AsyncMock(side_effect=[ConnectionFailure("private"), asyncio.TimeoutError(), {"ok": 1}])
    monkeypatch.setattr(main, "get_db", lambda: db)
    monkeypatch.setattr(main, "get_db_mode", lambda: "mongo")
    client = TestClient(main.app)
    assert client.get("/live").status_code == 200
    for path in ["/health", "/ready"]:
        response = client.get(path)
        assert response.status_code == 503 and response.json() == {"status": "not_ready"}
        assert response.headers["x-request-id"]
    assert client.get("/ready").status_code == 200
    monkeypatch.setattr(main, "get_db_mode", lambda: "mock")
    assert client.get("/health").status_code == 503


def test_worker_collision():
    db = MagicMock()
    db.reminder_workers.update_one = AsyncMock(side_effect=[
        SimpleNamespace(modified_count=0, upserted_id="jobs"), DuplicateKeyError("claimed"),
        SimpleNamespace(modified_count=1)])
    assert asyncio.run(reminders._claim_minute(db, "jobs"))
    assert not asyncio.run(reminders._claim_minute(db, "jobs"))
    assert asyncio.run(reminders._claim_minute(db, "jobs"))


def test_attendance_race(monkeypatch):
    db = MagicMock()
    db.reminder_log.find_one = AsyncMock(return_value=None)
    db.reminder_log.insert_one = AsyncMock(side_effect=[None, DuplicateKeyError("claimed")])
    monkeypatch.setattr(reminders, "now_ist", lambda: reminders.datetime(2026, 12, 13, 10, 2))
    monkeypatch.setattr(reminders, "_active_staff_users_needing_attendance",
                        AsyncMock(return_value=[{"user_id": "test"}]))
    notify = AsyncMock()
    monkeypatch.setattr(reminders, "notify_users", notify)
    for _ in range(2):
        asyncio.run(reminders.send_attendance_login_reminder(db))
    notify.assert_awaited_once()
    assert db.reminder_log.insert_one.call_args.args[0]["_id"] == "attendance_login_reminder:2026-12-13"


def test_shutdown_after_startup_error(monkeypatch):
    close = AsyncMock()
    monkeypatch.setattr(main, "connect_db", AsyncMock())
    monkeypatch.setattr(main, "close_db", close)
    monkeypatch.setattr(main, "configure_cloudinary", MagicMock(side_effect=RuntimeError("test")))
    with pytest.raises(RuntimeError, match="test"):
        with TestClient(main.app):
            pass
    close.assert_awaited_once()
