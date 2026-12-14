import csv
import io
import json
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from ..auth.utils import require_admin
from ..database import get_db

router = APIRouter(prefix="/export", tags=["Export"])


def _write_csv(output, rows):
    columns = list(dict.fromkeys(key for row in rows for key in row))
    writer = csv.DictWriter(output, fieldnames=columns)
    writer.writerow(_csv_row({key: key for key in columns}))
    writer.writerows(_csv_row(row) for row in rows)


def _csv_row(row: dict) -> dict:
    clean = {}
    for key, value in row.items():
        if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
            value = "'" + value
        clean[key] = value
    return clean


@router.get("/jobs.csv")
async def export_jobs_csv(_=Depends(require_admin)):
    db = get_db()
    jobs = await db.jobs.find({}, {"_id": 0}).to_list(10000)

    output = io.StringIO()
    if jobs:
        _write_csv(output, jobs)

    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode()),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=jobs.csv"}
    )


@router.get("/customers.csv")
async def export_customers_csv(_=Depends(require_admin)):
    db = get_db()
    customers = await db.customers.find({}, {"_id": 0}).to_list(10000)

    output = io.StringIO()
    if customers:
        _write_csv(output, customers)

    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode()),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=customers.csv"}
    )


@router.get("/billing.csv")
async def export_billing_csv(_=Depends(require_admin)):
    db = get_db()
    billing = await db.billing.find({}, {"_id": 0}).to_list(10000)

    output = io.StringIO()
    if billing:
        _write_csv(output, billing)

    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode()),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=billing.csv"}
    )


@router.get("/attendance.csv")
async def export_attendance_csv(_=Depends(require_admin)):
    db = get_db()
    records = await db.attendance.find({}, {"_id": 0}).to_list(10000)

    output = io.StringIO()
    if records:
        _write_csv(output, records)

    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode()),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=attendance.csv"}
    )


@router.get("/all.json")
async def export_all_json(_=Depends(require_admin)):
    db = get_db()
    data = {
        "jobs": await db.jobs.find({}, {"_id": 0}).to_list(10000),
        "customers": await db.customers.find({}, {"_id": 0}).to_list(10000),
        "billing": await db.billing.find({}, {"_id": 0}).to_list(10000),
        "staff": await db.staff.find({}, {"_id": 0}).to_list(1000),
        "attendance": await db.attendance.find({}, {"_id": 0}).to_list(10000),
    }
    json_bytes = json.dumps(data, indent=2, default=str).encode()
    return StreamingResponse(
        io.BytesIO(json_bytes),
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=fieldnexa_export.json"}
    )
