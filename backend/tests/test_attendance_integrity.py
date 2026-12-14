import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from app import database
from app.routers import attendance as api


@pytest.fixture
def db(monkeypatch):
    db = MagicMock()
    monkeypatch.setattr(api, "get_db", lambda: db)
    monkeypatch.setattr(database, "get_db_mode", lambda: "mongo")
    session = MagicMock()
    session.__aenter__.return_value = session
    session.with_transaction.side_effect = lambda callback: callback(session)
    db.client.start_session = AsyncMock(return_value=session)
    db.allowance_payments.find_one = AsyncMock(return_value=None)
    db.allowance_payments.insert_one = AsyncMock()
    rows = [dict(_id=i, staff_id="S", allowance_id=str(i), date="2026-12-10",
                 expense_type="food", amount=100, paid_amount=0) for i in range(2)]
    db.attendance_allowances.find.return_value.sort.return_value.to_list = AsyncMock(return_value=rows)

    async def update(query, change, **kwargs):
        assert kwargs["session"] is session
        return {**rows[query["_id"]], **change["$set"]}

    db.attendance_allowances.find_one_and_update = AsyncMock(side_effect=update)
    return db


def pay(amount=40, balance=200):
    data = api.DailyAllowancePayment(payment_id="a"*32, allowance_ids=["0", "1"],
                                     paid_amount=amount, expected_balance=balance)
    return asyncio.run(api.pay_allowances(data, {"user_id": "A", "role": "admin"}))


def test_partial_payment_and_retry(db):
    result = pay()
    assert len(result) == 1 and result[0]["balance_amount"] == 60
    record = db.allowance_payments.insert_one.call_args.args[0]
    assert record["allocations"] == [{"allowance_id": "0", "paise": 4000}]
    db.allowance_payments.find_one.return_value = record
    assert pay() == result
    with pytest.raises(HTTPException) as exc:
        pay(50)
    assert exc.value.status_code == 409
    db.attendance_allowances.find_one_and_update.assert_awaited_once()


def test_batch(db):
    assert [r["paid_amount"] for r in pay(130.25)] == [100, 30.25]


def test_stale_balance(db):
    with pytest.raises(HTTPException) as exc:
        pay(balance=210)
    assert exc.value.status_code == 409
    db.attendance_allowances.find_one_and_update.assert_not_awaited()


@pytest.mark.parametrize("role,staff", [("sales", "S"), ("technician", None), ("technician", "OTHER")])
def test_staff_scope(db, role, staff):
    user = {"role": role, "staff_id": staff}
    with pytest.raises(HTTPException) as exc:
        asyncio.run(api.list_allowances(staff_id="S", current_user=user))
    assert exc.value.status_code == 403
    with pytest.raises(HTTPException) as exc:
        asyncio.run(api.create_allowance(SimpleNamespace(staff_id="S"), user))
    assert exc.value.status_code == 403


def test_missing_staff(db):
    db.staff.find_one = AsyncMock(return_value=None)
    db.attendance.find_one = AsyncMock(return_value=None)
    for action in [api.check_in(api.CheckInCreate(staff_id="X", latitude=1, longitude=2), {"role": "admin"}),
                   api.create_allowance(api.DailyAllowanceCreate(staff_id="X", expense_type="food", amount=1), {"role": "admin"})]:
        with pytest.raises(HTTPException) as exc:
            asyncio.run(action)
        assert exc.value.status_code == 404


def test_concurrent_attendance(db):
    db.attendance.insert_one = AsyncMock(side_effect=DuplicateKeyError("day already exists"))
    db.attendance.find_one = AsyncMock(return_value={"staff_id": "S"})
    assert not asyncio.run(api.insert_daily_attendance(db, {"staff_id": "S", "date": "2026-12-10"}))
    db.attendance.find_one_and_update = AsyncMock(return_value=None)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(api.check_out(api.CheckOutCreate(attendance_id="T", latitude=1, longitude=2), {"role": "admin"}))
    assert exc.value.status_code == 409
    assert db.attendance.find_one_and_update.call_args.args[0]["is_checked_out"] == {"$ne": True}
