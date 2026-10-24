from datetime import timedelta
from fastapi import APIRouter, HTTPException, Depends, Query, Request
from fastapi.responses import StreamingResponse
from io import BytesIO
from html import escape
from typing import List, Optional
from ..models.billing import BillingCreate, BillingResponse
from ..auth.utils import create_access_token, decode_token, require_admin, require_admin_or_manager, require_any
from ..database import get_db
from ..utils.id_generator import generate_billing_id
from ..utils.timezone import today_ist_str
from ..utils.amc import complete_visit, sync_bill, price_bill

router = APIRouter(prefix="/billing", tags=["Billing"])


def _number_words(value: int) -> str:
    ones = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
    tens = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]

    def under_thousand(number: int) -> str:
        parts = []
        if number >= 100:
            parts.append(f"{ones[number // 100]} hundred")
            number %= 100
        if number >= 20:
            parts.append(tens[number // 10])
            number %= 10
        if number:
            parts.append(ones[number])
        return " ".join(parts)

    number = max(0, int(round(value)))
    if number == 0:
        return "zero"
    parts = []
    for divisor, label in [(10000000, "crore"), (100000, "lakh"), (1000, "thousand")]:
        if number >= divisor:
            parts.append(f"{under_thousand(number // divisor)} {label}")
            number %= divisor
    if number:
        parts.append(under_thousand(number))
    return " ".join(parts)


def calc_profit(invoice: float, collected: float, expense: float, material: float):
    # Collected amount is the paid portion of the invoice, not extra income.
    total_income = float(invoice or 0)
    profit = total_income - float(expense or 0) - float(material or 0)
    pct = (profit / total_income * 100) if total_income > 0 else 0.0
    return round(profit, 2), round(pct, 2)


async def _compute_material_amount(db, job_id: str, usage_docs=None) -> float:
    if usage_docs is None:
        usage_docs = await db.job_inventory_usage.find({"job_id": job_id}).to_list(None)
    if not usage_docs:
        return 0.0

    total = 0.0
    for usage in usage_docs:
        qty = float(usage.get("quantity_used", 0) or 0)
        if qty <= 0:
            continue
        unit_amount = usage.get("unit_selling_price")
        if unit_amount is None:
            inv_item = await db.inventory.find_one({"barcode": usage.get("barcode")})
            unit_amount = float((inv_item or {}).get("selling_price", 0) or 0)
        else:
            unit_amount = float(unit_amount or 0)
        total += qty * unit_amount
    return round(total, 2)


async def reconcile_materials(db, billing: dict) -> dict:
    # Preserve the service charge while incorporating subsequently verified items.
    usage = await db.job_inventory_usage.find({"job_id": billing["job_id"]}).to_list(None)
    if not usage:
        return billing
    material = await _compute_material_amount(db, billing["job_id"], usage)
    service = billing.get("service_amount")
    if service is None or (not service and billing.get("invoice_amount", 0) > billing.get("material_amount", 0)):
        service = max(0, float(billing.get("invoice_amount", 0) or 0) - float(billing.get("material_amount", 0) or 0))
    corrected = {**billing, "material_amount": material, "service_amount": float(service),
                 "invoice_amount": round(material + float(service), 2)}
    if billing.get("amc_benefits"):
        corrected["material_gross_amount"] = material
        corrected = price_bill(corrected, billing["amc_benefits"])
    return corrected


def _fmt(b: dict) -> dict:
    profit, profit_percentage = calc_profit(
        b.get("invoice_amount", 0),
        b.get("collected_amount", 0),
        b.get("expense", 0),
        b.get("material_amount", 0),
    )
    return {
        "billing_id": b["billing_id"],
        "job_id": b["job_id"],
        "customer_name": b.get("customer_name"),
        "complete_date": b["complete_date"],
        "work_type": b.get("work_type"),
        "invoice_amount": b["invoice_amount"],
        "expense": b["expense"],
        "material_amount": b["material_amount"],
        "profit": profit,
        "profit_percentage": profit_percentage,
        "collected_amount": b.get("collected_amount"),
        "payment_mode": b.get("payment_mode"),
        "payment_id": b.get("payment_id"),
        "service_amount": b.get("service_amount", max(0, float(b.get("invoice_amount", 0) or 0) - float(b.get("material_amount", 0) or 0))),
        "amc_service_waiver": b.get("amc_service_waiver", 0),
        "amc_product_discount": b.get("amc_product_discount", 0),
        "amc_benefits": b.get("amc_benefits"),
    }


@router.get("/", response_model=List[BillingResponse])
async def list_billing(
    month: Optional[str] = Query(None, description="YYYY-MM"),
    date_from: Optional[str] = Query(None, description="YYYY-MM-DD"),
    date_to: Optional[str] = Query(None, description="YYYY-MM-DD"),
    technician_name: Optional[str] = Query(None),
    _=Depends(require_admin_or_manager)
):
    db = get_db()
    query = {}
    if date_from or date_to:
        query["complete_date"] = {}
        if date_from:
            query["complete_date"]["$gte"] = date_from
        if date_to:
            query["complete_date"]["$lte"] = date_to
    elif month:
        query["complete_date"] = {"$regex": f"^{month}"}
    if technician_name:
        staff = await db.staff.find({}).to_list(None)
        ids = [s.get("staff_id") for s in staff if technician_name.strip().lower() in [(s.get("name") or s.get("full_name") or "").strip().lower(), (s.get("staff_id") or "").lower()]]
        jobs = await db.jobs.find({"assigned_staff_id": {"$in": ids}}).to_list(None)
        query["job_id"] = {"$in": [j["job_id"] for j in jobs]}
    billing = await db.billing.find(query).sort("complete_date", -1).to_list(None)
    return [_fmt(await reconcile_materials(db, b)) for b in billing]


@router.post("/", response_model=BillingResponse)
async def create_billing(data: BillingCreate, _=Depends(require_admin)):
    db = get_db()
    job = await db.jobs.find_one({"job_id": data.job_id})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    existing = await db.billing.find_one({"job_id": data.job_id})
    if existing:
        raise HTTPException(status_code=400, detail="Billing already exists for this job")

    material_amount = float(data.material_amount or 0.0)
    if material_amount <= 0:
        material_amount = await _compute_material_amount(db, data.job_id)

    invoice_amount = float(data.invoice_amount or 0.0)
    if data.service_amount > 0 or invoice_amount <= 0:
        invoice_amount = round(material_amount + float(data.service_amount or 0.0), 2)

    profit, profit_pct = calc_profit(invoice_amount, data.collected_amount or 0.0, data.expense, material_amount)

    billing_doc = {
        "billing_id": generate_billing_id(),
        "job_id": data.job_id,
        "customer_name": job.get("customer_name"),
        "complete_date": today_ist_str(),
        "work_type": job.get("work_type"),
        "invoice_amount": invoice_amount,
        "service_amount": max(0, invoice_amount - material_amount),
        "expense": data.expense,
        "material_amount": material_amount,
        "profit": profit,
        "profit_percentage": profit_pct,
        "collected_amount": data.collected_amount,
        "payment_mode": data.payment_mode,
        "payment_id": data.payment_id,
    }
    job = await complete_visit(db, job)
    if job.get("amc_benefits"):
        billing_doc = price_bill(billing_doc, job["amc_benefits"])
    await db.billing.insert_one(billing_doc)
    # Mark job as complete
    await db.jobs.update_one({"job_id": data.job_id}, {"$set": {"status": "complete"}})
    return _fmt(billing_doc)


def _ensure_invoice_access(job: dict, current_user: dict):
    from ..utils.job_access import is_assigned_to_job
    if current_user.get("role") == "technician" and not is_assigned_to_job(job, current_user.get("staff_id")):
        raise HTTPException(status_code=403, detail="This job is not assigned to you")


@router.get("/job/{job_id}/invoice-link")
async def job_invoice_link(job_id: str, request: Request, current_user: dict = Depends(require_any)):
    db = get_db()
    job = await db.jobs.find_one({"job_id": job_id})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    _ensure_invoice_access(job, current_user)
    if not await db.billing.find_one({"job_id": job_id}):
        raise HTTPException(status_code=404, detail="Complete billing before generating the invoice")

    token = create_access_token(
        {"token_use": "invoice", "invoice_job_id": job_id, "company_id": job.get("company_id")},
        expires_delta=timedelta(hours=24),
    )
    public_url = str(request.url_for("public_job_invoice_pdf", job_id=job_id))
    return {"url": f"{public_url}?token={token}", "expires_in_hours": 24}


@router.get("/job/{job_id}/invoice-public.pdf", name="public_job_invoice_pdf")
async def public_job_invoice_pdf(job_id: str, token: str = Query(...)):
    payload = decode_token(token)
    if payload.get("token_use") != "invoice" or payload.get("invoice_job_id") != job_id:
        raise HTTPException(status_code=403, detail="Invalid invoice link")
    from ..tenant import set_company_id
    if payload.get("company_id"):
        set_company_id(payload["company_id"])
    return await job_invoice_pdf(job_id, {"role": "admin"})


@router.get("/job/{job_id}/invoice.pdf")
async def job_invoice_pdf(job_id: str, current_user: dict = Depends(require_any)):
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak

    db = get_db()
    job = await db.jobs.find_one({"job_id": job_id})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    _ensure_invoice_access(job, current_user)
    billing = await db.billing.find_one({"job_id": job_id})
    if not billing:
        raise HTTPException(status_code=404, detail="Create the billing record before generating the invoice")

    billing = await reconcile_materials(db, billing)

    usage = await db.job_inventory_usage.find({"job_id": job_id}).to_list(None)
    line_items = []
    for item in usage:
        qty = float(item.get("quantity_used", 0) or 0)
        price = item.get("unit_selling_price")
        if price is None:
            inventory_item = await db.inventory.find_one({"barcode": item.get("barcode")})
            price = float((inventory_item or {}).get("selling_price", 0) or 0)
        line_items.append({
            "description": item.get("item_name") or item.get("barcode") or "Material",
            "qty": qty,
            "price": float(price or 0),
        })
    service_amount = float(billing.get("service_amount", 0) or 0)
    if not line_items and billing.get("amc_benefits") and billing.get("material_amount"):
        line_items.append({"description": "Replacement products", "qty": 1, "price": billing["material_amount"]})
    if service_amount <= 0 and not billing.get("amc_benefits"):
        service_amount = max(0, float(billing.get("invoice_amount", 0) or 0) - sum(i["qty"] * i["price"] for i in line_items))
    if service_amount > 0 or not line_items:
        line_items.append({"description": f"{job.get('work_type') or 'Service'} service charge", "qty": 1, "price": service_amount})

    from ..utils.business_pdf import render_document
    from ..tenant import get_company_id
    company = await db.companies.find_one({'company_id': get_company_id() or job.get('company_id')}, {'_id': 0}) or {'company_name': 'FieldNexa'}
    row = {**billing, 'customer_name': job.get('customer_name'), 'phone_number': job.get('phone_number'),
           'address': job.get('location'), 'items': [{'name': item['description'], 'quantity': item['qty'],
           'unit_price': item['price'], 'amount': item['qty'] * item['price']} for item in line_items]}
    return StreamingResponse(BytesIO(render_document(row, company, 'Invoice')), media_type='application/pdf',
        headers={'Content-Disposition': f'attachment; filename="{job_id}-invoice.pdf"', 'Cache-Control': 'no-store'})


@router.get("/{billing_id}", response_model=BillingResponse)
async def get_billing(billing_id: str, _=Depends(require_admin_or_manager)):
    db = get_db()
    b = await db.billing.find_one({"billing_id": billing_id})
    if not b:
        raise HTTPException(status_code=404, detail="Billing record not found")
    return _fmt(await reconcile_materials(db, b))


@router.put("/{billing_id}", response_model=BillingResponse)
async def update_billing(billing_id: str, data: BillingCreate, _=Depends(require_admin)):
    db = get_db()
    existing = await db.billing.find_one({"billing_id": billing_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Billing record not found")
    if existing["job_id"] != data.job_id:
        raise HTTPException(status_code=400, detail="Billing job cannot be changed")
    profit, profit_pct = calc_profit(data.invoice_amount, data.collected_amount or 0.0, data.expense, data.material_amount)
    update_data = {
        "invoice_amount": data.invoice_amount,
        "service_amount": max(0, data.invoice_amount - data.material_amount),
        "expense": data.expense,
        "material_amount": data.material_amount,
        "profit": profit,
        "profit_percentage": profit_pct,
        "collected_amount": data.collected_amount,
        "payment_mode": data.payment_mode,
        "payment_id": data.payment_id,
    }
    if existing.get("amc_benefits"):
        update_data["service_amount"] = data.service_amount if "service_amount" in data.model_fields_set else existing.get("service_gross_amount", 0)
        update_data = price_bill(update_data, existing["amc_benefits"])
        update_data["profit"], update_data["profit_percentage"] = calc_profit(update_data["invoice_amount"], data.collected_amount, data.expense, data.material_amount)
    result = await db.billing.find_one_and_update(
        {"billing_id": billing_id},
        {"$set": update_data},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Billing record not found")
    return _fmt(result)


@router.get("/summary/monthly")
async def monthly_summary(_=Depends(require_admin_or_manager)):
    db = get_db()
    pipeline = [
        {"$group": {
            "_id": {"$substr": ["$complete_date", 0, 7]},
            "total_jobs": {"$sum": 1},
            "total_revenue": {"$sum": "$invoice_amount"},
            "total_expense": {"$sum": "$expense"},
            "total_material": {"$sum": "$material_amount"},
            "total_profit": {"$sum": "$profit"},
            "total_collected": {"$sum": "$collected_amount"},
        }},
        {"$sort": {"_id": -1}},
        {"$limit": 12}
    ]
    result = await db.billing.aggregate(pipeline).to_list(12)
    return [{"month": r["_id"], **{k: v for k, v in r.items() if k != "_id"}} for r in result]
