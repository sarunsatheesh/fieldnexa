from fastapi import APIRouter, HTTPException, Depends, Query, UploadFile, File
from typing import List, Optional
from ..models.attendance import (
    CheckInCreate,
    CheckOutCreate,
    AttendanceResponse,
    DailyAllowanceCreate,
    DailyAllowancePayment,
    DailyAllowanceResponse,
)
from ..auth.utils import require_admin, require_admin_or_manager, require_any, get_current_user
from ..database import get_db
from ..utils.attendance_writes import insert_daily_attendance
from pymongo.errors import DuplicateKeyError, OperationFailure
from ..utils.id_generator import generate_attendance_id, generate_allowance_id
from ..utils.timezone import now_ist_str, today_ist_str
from ..utils.cloudinary_helper import upload_image_bytes, read_image_upload

router = APIRouter(prefix="/attendance", tags=["Attendance"])


def _require_staff_access(current_user: dict, staff_id: str):
    if current_user.get("role") in ("admin", "manager"):
        return
    if current_user.get("role") != "technician" or not current_user.get("staff_id") or current_user["staff_id"] != staff_id:
        raise HTTPException(status_code=403, detail="Access denied")


def _calc_payment_status(amount: float, paid_amount: float) -> tuple[str, float, float]:
    amount = round(float(amount or 0), 2)
    paid_amount = round(float(paid_amount or 0), 2)
    balance = round(max(amount - paid_amount, 0), 2)
    extra = round(max(paid_amount - amount, 0), 2)
    if paid_amount <= 0:
        return "unpaid", balance, extra
    if paid_amount < amount:
        return "partial", balance, extra
    if paid_amount == amount:
        return "paid", balance, extra
    return "overpaid", balance, extra


def _fmt_allowance(a: dict) -> dict:
    status, balance, extra = _calc_payment_status(a.get("amount", 0), a.get("paid_amount", 0))
    return {
        "allowance_id": a["allowance_id"],
        "staff_id": a["staff_id"],
        "staff_name": a.get("staff_name"),
        "date": a["date"],
        "expense_type": a["expense_type"],
        "amount": float(a.get("amount", 0)),
        "bill_url": a.get("bill_url"),
        "remark": a.get("remark"),
        "paid_amount": float(a.get("paid_amount", 0)),
        "balance_amount": balance,
        "extra_paid_amount": extra,
        "payment_status": status,
        "payment_remark": a.get("payment_remark"),
        "payment_made_date": a.get("payment_made_date"),
        "paid_at": a.get("paid_at"),
        "paid_by": a.get("paid_by"),
        "created_at": a.get("created_at"),
    }


def _fmt(a: dict, staff_name: str = None) -> dict:
    return {
        "attendance_id": a["attendance_id"],
        "staff_id": a["staff_id"],
        "staff_name": staff_name or a.get("staff_name"),
        "date": a["date"],
        "checkin_time": a.get("checkin_time"),
        "checkout_time": a.get("checkout_time"),
        "checkin_latitude": a.get("checkin_latitude"),
        "checkin_longitude": a.get("checkin_longitude"),
        "checkout_latitude": a.get("checkout_latitude"),
        "checkout_longitude": a.get("checkout_longitude"),
        "checkin_photo_url": a.get("checkin_photo_url"),
        "checkout_photo_url": a.get("checkout_photo_url"),
        "remarks": a.get("remarks"),
        "checkout_remarks": a.get("checkout_remarks"),
        "is_checked_out": a.get("is_checked_out", False),
    }


@router.post("/checkin", response_model=AttendanceResponse)
async def check_in(data: CheckInCreate, current_user: dict = Depends(get_current_user)):
    _require_staff_access(current_user, data.staff_id)
    db = get_db()
    today = today_ist_str()

    # Check if already checked in today
    existing = await db.attendance.find_one({"staff_id": data.staff_id, "date": today})
    if existing:
        raise HTTPException(status_code=400, detail="Already checked in today")

    staff = await db.staff.find_one({"staff_id": data.staff_id})
    if not staff:
        raise HTTPException(404, "Staff not found")
    staff_name = staff["name"]

    att_doc = {
        "attendance_id": generate_attendance_id(),
        "staff_id": data.staff_id,
        "staff_name": staff_name,
        "date": today,
        "checkin_time": now_ist_str(),
        "checkout_time": None,
        "checkin_latitude": data.latitude,
        "checkin_longitude": data.longitude,
        "checkout_latitude": None,
        "checkout_longitude": None,
        "checkin_photo_url": data.photo_url,
        "checkout_photo_url": None,
        "remarks": data.remarks,
        "checkout_remarks": None,
        "is_checked_out": False,
    }
    if not await insert_daily_attendance(db, att_doc):
        raise HTTPException(409, "Already checked in today")
    return _fmt(att_doc, staff_name)


@router.post("/checkout", response_model=AttendanceResponse)
async def check_out(data: CheckOutCreate, current_user: dict = Depends(get_current_user)):
    db = get_db()
    att = await db.attendance.find_one({"attendance_id": data.attendance_id})
    if not att:
        raise HTTPException(status_code=404, detail="Attendance record not found")
    _require_staff_access(current_user, att["staff_id"])
    if att.get("is_checked_out"):
        raise HTTPException(status_code=400, detail="Already checked out")

    update = {
        "checkout_time": now_ist_str(),
        "checkout_latitude": data.latitude,
        "checkout_longitude": data.longitude,
        "checkout_photo_url": data.photo_url,
        "checkout_remarks": data.remarks,
        "is_checked_out": True,
    }
    result = await db.attendance.find_one_and_update(
        {"attendance_id": data.attendance_id, "is_checked_out": {"$ne": True}},
        {"$set": update},
        return_document=True
    )
    if not result:
        raise HTTPException(409, "Already checked out")
    return _fmt(result)


@router.get("/today/{staff_id}")
async def get_today_attendance(staff_id: str, current_user: dict = Depends(require_any)):
    _require_staff_access(current_user, staff_id)
    db = get_db()
    today = today_ist_str()
    att = await db.attendance.find_one({"staff_id": staff_id, "date": today})
    if not att:
        return None
    return _fmt(att)


@router.get("/", response_model=List[AttendanceResponse])
async def list_attendance(
    staff_id: Optional[str] = Query(None),
    date: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    _=Depends(require_admin_or_manager)
):
    db = get_db()
    query = {}
    if staff_id:
        query["staff_id"] = staff_id
    if date:
        query["date"] = date
    elif date_from or date_to:
        date_filter = {}
        if date_from:
            date_filter["$gte"] = date_from
        if date_to:
            date_filter["$lte"] = date_to
        query["date"] = date_filter

    records = await db.attendance.find(query).sort("date", -1).skip(skip).limit(limit).to_list(limit)
    return [_fmt(r) for r in records]


@router.post("/allowances", response_model=DailyAllowanceResponse)
async def create_allowance(data: DailyAllowanceCreate, current_user: dict = Depends(get_current_user)):
    db = get_db()
    _require_staff_access(current_user, data.staff_id)

    if data.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than zero")
    if data.expense_type.value == "other" and not (data.remark or "").strip():
        raise HTTPException(status_code=400, detail="Remark is required for Other Expense")

    staff = await db.staff.find_one({"staff_id": data.staff_id})
    if not staff:
        raise HTTPException(404, "Staff not found")
    staff_name = staff["name"]
    status, balance, extra = _calc_payment_status(data.amount, 0)
    doc = {
        "allowance_id": generate_allowance_id(),
        "staff_id": data.staff_id,
        "staff_name": staff_name,
        "date": data.date or today_ist_str(),
        "expense_type": data.expense_type.value,
        "amount": round(float(data.amount), 2),
        "bill_url": data.bill_url,
        "remark": data.remark,
        "paid_amount": 0.0,
        "balance_amount": balance,
        "extra_paid_amount": extra,
        "payment_status": status,
        "payment_remark": None,
        "payment_made_date": None,
        "paid_at": None,
        "paid_by": None,
        "created_at": now_ist_str(),
    }
    await db.attendance_allowances.insert_one(doc)
    return _fmt_allowance(doc)


@router.get("/allowances", response_model=List[DailyAllowanceResponse])
async def list_allowances(
    staff_id: Optional[str] = Query(None),
    date: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    expense_type: Optional[str] = Query(None),
    payment_status: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(200, ge=1, le=1000),
    current_user: dict = Depends(get_current_user),
):
    db = get_db()
    query = {}
    if current_user["role"] not in ("admin", "manager"):
        _require_staff_access(current_user, staff_id or current_user.get("staff_id"))
        query["staff_id"] = current_user["staff_id"]
    elif staff_id:
        query["staff_id"] = staff_id
    if date:
        query["date"] = date
    elif date_from or date_to:
        date_filter = {}
        if date_from:
            date_filter["$gte"] = date_from
        if date_to:
            date_filter["$lte"] = date_to
        query["date"] = date_filter
    if payment_status:
        query["payment_status"] = payment_status
    if expense_type:
        query["expense_type"] = expense_type

    rows = await db.attendance_allowances.find(query).sort("date", -1).skip(skip).limit(limit).to_list(limit)
    return [_fmt_allowance(row) for row in rows]


@router.patch("/allowances/pay", response_model=List[DailyAllowanceResponse])
async def pay_allowances(data: DailyAllowancePayment, current_user: dict = Depends(require_admin_or_manager)):
    from ..database import get_db_mode

    if get_db_mode() != "mongo":
        raise HTTPException(503, "Payments require transactional MongoDB")
    if data.paid_amount != round(data.paid_amount, 2):
        raise HTTPException(400, "Enter a payment in whole paise")
    db = get_db()
    request = {**data.model_dump(), "allowance_ids": sorted(set(data.allowance_ids)),
               "actor": current_user["user_id"]}

    def replay(record):
        if record["request"] != request:
            raise HTTPException(409, "Payment reference already used for a different request")
        return record["result"]

    async def apply(session):
        existing = await db.allowance_payments.find_one({"_id": data.payment_id}, session=session)
        if existing:
            return replay(existing)
        ids = request["allowance_ids"]
        rows = await db.attendance_allowances.find(
            {"allowance_id": {"$in": ids}}, session=session
        ).sort([("date", 1), ("allowance_id", 1)]).to_list(len(ids))
        if sorted(row["allowance_id"] for row in rows) != ids:
            raise HTTPException(404, "One or more expenses were not found")
        payable = [(row, round(_fmt_allowance(row)["balance_amount"] * 100)) for row in rows]
        payable = [(row, due) for row, due in payable if due > 0]
        if not payable or sum(due for _, due in payable) != round(data.expected_balance * 100):
            raise HTTPException(409, "Expense balance changed. Refresh and review before paying.")
        remaining = round(data.paid_amount * 100)
        updated, allocations = [], []
        timestamp = now_ist_str()
        for index, (row, due) in enumerate(payable):
            if not remaining:
                break
            # The web form explicitly confirms any excess against the last claim.
            applied = remaining if index == len(payable) - 1 else min(remaining, due)
            remaining -= applied
            paid = (round(float(row.get("paid_amount", 0)) * 100) + applied) / 100
            status, balance, extra = _calc_payment_status(row["amount"], paid)
            result = await db.attendance_allowances.find_one_and_update(
                {"_id": row["_id"]},
                {"$set": {
                    "paid_amount": paid, "balance_amount": balance, "extra_paid_amount": extra,
                    "payment_status": status, "payment_remark": data.payment_remark,
                    "payment_made_date": today_ist_str(), "paid_at": timestamp,
                    "paid_by": current_user.get("full_name") or current_user.get("username"),
                }}, return_document=True, session=session,
            )
            if not result:
                raise HTTPException(409, "Expense changed. Refresh before paying.")
            updated.append(_fmt_allowance(result))
            allocations.append({"allowance_id": row["allowance_id"], "paise": applied})
        await db.allowance_payments.insert_one({
            "_id": data.payment_id, "request": request, "allocations": allocations,
            "paid_at": timestamp, "result": updated,
        }, session=session)
        return updated

    try:
        async with await db.client.start_session() as session:
            return await session.with_transaction(apply)
    except DuplicateKeyError:
        existing = await db.allowance_payments.find_one({"_id": data.payment_id})
        if existing:
            return replay(existing)
        raise
    except OperationFailure as exc:
        if exc.code == 20:
            raise HTTPException(503, "Payments require a MongoDB replica set or sharded cluster") from exc
        raise


@router.delete("/allowances/{allowance_id}")
async def delete_allowance(allowance_id: str, current_user: dict = Depends(require_admin_or_manager)):
    db = get_db()
    row = await db.attendance_allowances.find_one({"allowance_id": allowance_id})
    if not row:
        raise HTTPException(status_code=404, detail="Expense not found")

    result = await db.attendance_allowances.delete_one({
        "allowance_id": allowance_id, "paid_amount": {"$in": [0, None]}
    })
    if result.deleted_count != 1:
        raise HTTPException(409, "Paid or changed expenses cannot be deleted")
    return {"message": "Expense deleted"}


@router.post("/allowances/{allowance_id}/bill")
async def upload_allowance_bill(
    allowance_id: str,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
):
    db = get_db()
    row = await db.attendance_allowances.find_one({"allowance_id": allowance_id})
    if not row:
        raise HTTPException(status_code=404, detail="Expense not found")
    if current_user["role"] != "technician":
        raise HTTPException(status_code=403, detail="Only technicians can upload allowance bills")
    if not current_user.get("staff_id") or row.get("staff_id") != current_user.get("staff_id"):
        raise HTTPException(status_code=403, detail="Access denied")

    image_bytes = await read_image_upload(file)
    url = await upload_image_bytes(image_bytes, folder="fieldnexa/allowances")
    await db.attendance_allowances.update_one(
        {"allowance_id": allowance_id},
        {"$set": {"bill_url": url}}
    )
    return {"bill_url": url}


@router.post("/checkin/photo")
async def upload_checkin_photo(
    attendance_id: str,
    file: UploadFile = File(...),
    current_user: dict = Depends(require_any)
):
    db = get_db()
    att = await db.attendance.find_one({"attendance_id": attendance_id})
    if not att:
        raise HTTPException(status_code=404, detail="Attendance record not found")
    _require_staff_access(current_user, att["staff_id"])
    image_bytes = await read_image_upload(file)
    url = await upload_image_bytes(image_bytes, folder="fieldnexa/attendance")
    await db.attendance.update_one(
        {"attendance_id": attendance_id},
        {"$set": {"checkin_photo_url": url}}
    )
    return {"photo_url": url}


@router.post("/checkout/photo")
async def upload_checkout_photo(
    attendance_id: str,
    file: UploadFile = File(...),
    current_user: dict = Depends(require_any)
):
    db = get_db()
    att = await db.attendance.find_one({"attendance_id": attendance_id})
    if not att:
        raise HTTPException(status_code=404, detail="Attendance record not found")
    _require_staff_access(current_user, att["staff_id"])
    image_bytes = await read_image_upload(file)
    url = await upload_image_bytes(image_bytes, folder="fieldnexa/attendance")
    saved = await db.attendance.update_one(
        {"attendance_id": attendance_id, "is_checked_out": True, "checkout_photo_url": {"$in": [None, ""]}},
        {"$set": {"checkout_photo_url": url}}
    )
    if not saved.matched_count:
        raise HTTPException(409, "Checkout required or photo already saved")
    return {"photo_url": url}
