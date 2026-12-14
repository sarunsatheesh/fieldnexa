from datetime import datetime

import pytest
from fastapi import HTTPException

from app.routers import updates
from app.utils.timezone import IST


@pytest.mark.parametrize("outcome", ["confirmed", "available", "callback", "no_answer", "reschedule"])
def test_only_confirmed_call_updates_schedule(monkeypatch, outcome):
    monkeypatch.setattr(updates, "now_ist", lambda: IST.localize(datetime(2026, 12, 9, 9)))
    data = updates.CustomerCallCreate(outcome=outcome, date="2026-12-09", time="16:30", notes="Customer requested")
    action, fields = updates.customer_call_details(data, {"branch_name": "Warehouse"})
    assert action["at"] == "2026-12-09T16:30:00+05:30"
    assert action["branch_name"] == "Warehouse"
    assert ("scheduled_date" in fields) is (outcome == "confirmed")


@pytest.mark.parametrize("data", [
    {"outcome": "callback"},
    {"outcome": "no_answer", "time": "09:00"},
    {"outcome": "reschedule", "notes": " "},
    {"outcome": "confirmed", "date": "2026-12-08", "time": "09:00"},
])
def test_invalid_call_followups_are_rejected(monkeypatch, data):
    monkeypatch.setattr(updates, "now_ist", lambda: IST.localize(datetime(2026, 12, 9, 9)))
    with pytest.raises(HTTPException):
        updates.customer_call_details(updates.CustomerCallCreate(**data), {})
