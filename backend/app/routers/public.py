import re
from ..tenant import set_company_id, _current_company_id
from ..utils.rate_limit import enforce_rate_limit
from fastapi import Request, APIRouter, HTTPException, UploadFile, File, Query
from typing import Optional
from pydantic import BaseModel, Field
from ..database import get_db
from ..utils.id_generator import generate_job_id, make_customer_key, generate_customer_id
from ..utils.id_generator import get_sequence_for_today
from ..utils.timezone import now_ist_str, today_ist_str
from ..utils.notifications import notify_roles
from ..utils.cloudinary_helper import upload_image_bytes
from ..utils.upload_validation import read_valid_image
from ..utils.field_crypto import decrypt_fields, encrypt_fields, hash_lookup

router = APIRouter(prefix="/public", tags=["Public Portal"])

CUSTOMER_ENCRYPTED_FIELDS = {
    "customer_name", "phone_number", "alternative_phone_number",
    "location", "map_location", "customer_key",
}
STAFF_ENCRYPTED_FIELDS = {"name", "phone_number", "email_id", "address"}


class PublicComplaintCreate(BaseModel):
    phone_number: str = Field(..., description="Customer 10-digit phone number")
    customer_name: str = Field(..., description="Customer full name")
    company_code: Optional[str] = None
    location: Optional[str] = None
    map_location: Optional[str] = None
    site_type: Optional[str] = "Residence"
    work_type: Optional[str] = "complaint"
    complaint: str = Field(..., description="Detailed description of problem or service request")
    priority: Optional[str] = "medium"
    photo_url: Optional[str] = None


class CustomerLookupRequest(BaseModel):
    phone_number: str
    company_code: Optional[str] = None


async def resolve_public_company(db, company_code: Optional[str] = None):
    query = {"is_active": True}
    if company_code:
        query["company_code"] = company_code.strip().lower()
    elif len(await db.companies.find(query).limit(2).to_list(2)) > 1:
        raise HTTPException(400, "Enter your service provider’s company code")
    company = await db.companies.find_one(query)
    if not company:
        raise HTTPException(status_code=404, detail="Company is not available for public requests")
    return company


@router.post("/lookup-customer")
async def lookup_customer(request: Request, data: CustomerLookupRequest):
    await enforce_rate_limit(get_db(), request, "public-lookup", 20, 900)
    phone = (data.phone_number or "").strip()
    if not phone:
        raise HTTPException(status_code=400, detail="Phone number is required")

    db = get_db()
    company = await resolve_public_company(db, data.company_code)
    company_id = company["company_id"]
    customer = await db.customers.find_one({"phone_lookup_hash": hash_lookup(phone), "company_id": company_id})
    if not customer:
        customer = await db.customers.find_one({"phone_number": phone, "company_id": company_id})
    if not customer:
        # Search by key
        key = make_customer_key(phone, "")
        customer = await db.customers.find_one({"customer_key": {"$regex": f"^{key[:10]}"}, "company_id": company_id})

    if not customer:
        return {"found": False}
    customer = decrypt_fields(customer, CUSTOMER_ENCRYPTED_FIELDS)

    # Mask name for privacy
    raw_name = customer.get("customer_name") or ""
    parts = raw_name.split()
    masked_name = parts[0] if parts else raw_name
    if len(parts) > 1:
        masked_name += " " + parts[1][0] + "."

    return {
        "found": True,
        "customer_id": customer.get("customer_id"),
        "customer_name": raw_name,
        "masked_name": masked_name,
        "location": customer.get("location"),
        "map_location": customer.get("map_location"),
        "site_type": customer.get("site_type"),
    }


@router.post("/complaints")
async def register_public_complaint(request: Request, data: PublicComplaintCreate):
    await enforce_rate_limit(get_db(), request, "public-complaint", 15, 900)
    phone = (data.phone_number or "").strip()
    name = (data.customer_name or "").strip()
    complaint_text = (data.complaint or "").strip()

    if not phone or len(phone) < 7:
        raise HTTPException(status_code=400, detail="Valid phone number is required")
    if not name:
        raise HTTPException(status_code=400, detail="Customer name is required")
    if not complaint_text:
        raise HTTPException(status_code=400, detail="Complaint details are required")

    db = get_db()
    company = await resolve_public_company(db, data.company_code)
    company_id = company["company_id"]
    context = set_company_id(company_id)
    try:
        return await _register_for_company(db, company_id, data, name, phone, complaint_text)
    finally:
        _current_company_id.reset(context)


async def _register_for_company(db, company_id, data, name, phone, complaint_text):
    customer_key = make_customer_key(phone, name)
    customer = await db.customers.find_one({"phone_lookup_hash": hash_lookup(phone), "company_id": company_id})
    if not customer:
        customer = await db.customers.find_one({"phone_number": phone, "company_id": company_id})

    if customer:
        customer = decrypt_fields(customer, CUSTOMER_ENCRYPTED_FIELDS)
        customer_id = customer["customer_id"]
        customer_updates = {"latest_request_date": today_ist_str()}
        if data.location:
            customer_updates["location"] = data.location
        if data.map_location:
            customer_updates["map_location"] = data.map_location
        if data.site_type:
            customer_updates["site_type"] = data.site_type
        customer_updates = encrypt_fields(customer_updates, CUSTOMER_ENCRYPTED_FIELDS)
        await db.customers.update_one(
            {"customer_id": customer_id},
            {"$set": customer_updates, "$inc": {"total_jobs": 1}}
        )
    else:
        customer_id = generate_customer_id()
        customer_doc = {
            "customer_id": customer_id,
            "customer_name": name,
            "phone_number": phone,
            "location": data.location,
            "map_location": data.map_location,
            "site_type": data.site_type or "Residence",
            "first_request_date": today_ist_str(),
            "latest_request_date": today_ist_str(),
            "total_jobs": 1,
            "customer_key": customer_key,
            "phone_lookup_hash": hash_lookup(phone),
            "customer_key_lookup_hash": hash_lookup(customer_key),
            "company_id": company_id,
        }
        await db.customers.insert_one(encrypt_fields(customer_doc, CUSTOMER_ENCRYPTED_FIELDS))

    # Generate sequential Job ID for today
    seq = await get_sequence_for_today(db)
    job_id = generate_job_id(seq)

    job_doc = {
        "job_id": job_id,
        "customer_id": customer_id,
        "customer_name": name,
        "phone_number": phone,
        "location": data.location,
        "map_location": data.map_location,
        "site_type": data.site_type or "Residence",
        "work_type": data.work_type or "complaint",
        "complaint": complaint_text,
        "priority": data.priority or "medium",
        "assigned_staff_id": None,
        "assigned_staff_name": None,
        "additional_staff_ids": [],
        "additional_staff_names": [],
        "scheduled_date": today_ist_str(),
        "service_request_date": today_ist_str(),
        "customer_key": customer_key,
        "status": "pending",
        "stage": "pending",
        "created_at": now_ist_str(),
        "updated_at": now_ist_str(),
        "is_public_submission": True,
        "photo_url": data.photo_url,
        "company_id": company_id,
    }

    await db.jobs.insert_one(job_doc)

    # Notify admins of new public service complaint
    await notify_roles(
        db,
        ["admin", "manager"],
        title=f"New Public Complaint #{job_id}",
        message=f"Customer {name} ({phone}) submitted a complaint: {complaint_text[:60]}",
        meta={"job_id": job_id, "type": "public_complaint"}
    )

    return {
        "success": True,
        "job_id": job_id,
        "customer_id": customer_id,
        "customer_name": name,
        "phone_number": phone,
        "status": "pending",
        "message": "Your complaint has been successfully registered. Our team will contact you shortly.",
        "created_at": job_doc["created_at"],
    }


@router.post("/complaints/photo")
async def upload_complaint_photo(request: Request, file: UploadFile = File(...)):
    await enforce_rate_limit(get_db(), request, "public-photo", 15, 900)
    contents = await read_valid_image(file)
    url = await upload_image_bytes(contents, folder="fieldnexa/public_complaints")
    return {"photo_url": url}


class TrackingRequest(BaseModel):
    phone_number: str = Field(min_length=7, max_length=32)


@router.post("/track/{job_id}")
async def track_public_job(request: Request, job_id: str, data: TrackingRequest):
    await enforce_rate_limit(get_db(), request, "track", 60, 900)
    job_id_clean = (job_id or "").strip().upper()
    phone_number = data.phone_number
    await enforce_rate_limit(get_db(), request, "track-ticket", 10, 900, job_id_clean)
    db = get_db()
    job = await db.jobs.find_one({"job_id": job_id_clean})

    phone = re.sub(r"\D", "", phone_number)
    if not job or len(phone) < 7 or phone != re.sub(r"\D", "", str(job.get("phone_number") or "")):
        raise HTTPException(status_code=404, detail="Ticket or mobile number did not match")

    return {
        "job_id": job["job_id"],
        "work_type": job.get("work_type"),
        "status": job.get("status", "pending"),
        "is_assigned": bool(job.get("assigned_staff_id") or job.get("additional_staff_ids")),
        "created_at": job.get("created_at"),
        "completed_at": job.get("completed_at"),
    }


class CustomerFeedbackCreate(BaseModel):
    token: str = Field(..., min_length=16)
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = Field(None, max_length=1000)


@router.get("/feedback/{job_id}")
async def get_customer_feedback_form(job_id: str, token: str = Query(..., min_length=16)):
    db = get_db()
    job = await db.jobs.find_one({"job_id": job_id, "customer_feedback_token": token})
    if not job:
        raise HTTPException(status_code=404, detail="This feedback link is invalid or has expired")
    if job.get("status") != "complete":
        raise HTTPException(status_code=400, detail="Feedback is available once the service is complete")
    return {
        "job_id": job["job_id"],
        "customer_name": job.get("customer_name"),
        "work_type": job.get("work_type"),
        "technician_name": job.get("assigned_staff_name"),
        "rating": job.get("customer_rating"),
        "comment": job.get("customer_feedback"),
    }


@router.post("/feedback/{job_id}")
async def submit_customer_feedback(job_id: str, data: CustomerFeedbackCreate):
    db = get_db()
    job = await db.jobs.find_one({"job_id": job_id, "customer_feedback_token": data.token})
    if not job:
        raise HTTPException(status_code=404, detail="This feedback link is invalid or has expired")
    if job.get("status") != "complete":
        raise HTTPException(status_code=400, detail="Feedback is available once the service is complete")
    if job.get("customer_rating") is not None:
        raise HTTPException(status_code=409, detail="Feedback has already been submitted for this job")

    result = await db.jobs.update_one({"job_id": job_id, "customer_feedback_token": data.token,
                                       "customer_rating": None, "status": "complete"}, {"$set": {
        "customer_rating": data.rating,
        "customer_feedback": (data.comment or "").strip() or None,
        "customer_feedback_at": now_ist_str(),
    }})
    if not result.modified_count:
        raise HTTPException(status_code=409, detail="Feedback has already been submitted for this job")
    return {"success": True, "message": "Thank you for your feedback."}
