from fastapi import APIRouter, HTTPException, Depends, Request
import os
from ..utils.rate_limit import enforce_rate_limit
from ..auth.utils import csrf_for
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from slowapi import Limiter
from slowapi.util import get_remote_address
from ..config import settings
from ..models.user import LoginRequest, TokenResponse, SetupRequest, UserResponse, UserRole, UserStatus
from ..models.company import CompanyCreate
from ..auth.utils import hash_password, verify_password, create_access_token, get_current_user
from ..database import get_db
from ..utils.id_generator import generate_attendance_id, generate_user_id
from ..utils.timezone import now_ist_str, today_ist_str

router = APIRouter(prefix="/auth", tags=["Authentication"])
limiter = Limiter(
    key_func=get_remote_address,
    enabled=(settings.ENVIRONMENT != "test" and "PYTEST_CURRENT_TEST" not in os.environ)
)

AUTO_ATTENDANCE_ROLES = {"admin", "manager", "sales"}
AUTO_CHECKOUT_ROLES = {"admin", "manager", "sales", "technician"}


def _attendance_staff_id(user: dict) -> str:
    return user.get("staff_id") or user["user_id"]


def _attendance_staff_name(user: dict) -> str:
    return user.get("full_name") or user.get("username") or "Unknown"


async def _user_response(db, user: dict) -> dict:
    photo_url = None
    if user.get("staff_id"):
        staff = await db.staff.find_one({"staff_id": user.get("staff_id")})
        photo_url = staff.get("photo_url") if staff else None
    return {
        "user_id": user["user_id"],
        "username": user["username"],
        "role": user["role"],
        "status": user["status"],
        "full_name": user.get("full_name"),
        "phone": user.get("phone"),
        "staff_id": user.get("staff_id"),
        "profile_photo_url": photo_url,
        "company_id": user.get("company_id"),
        "created_at": user["created_at"],
        "is_impersonating": user.get("is_impersonating", False),
    }


async def _auto_check_in(db, user: dict):
    if user.get("role") not in AUTO_ATTENDANCE_ROLES:
        return
    today = today_ist_str()
    staff_id = _attendance_staff_id(user)
    existing = await db.attendance.find_one({"staff_id": staff_id, "date": today})
    if existing:
        return
    await db.attendance.insert_one({
        "attendance_id": generate_attendance_id(),
        "staff_id": staff_id,
        "staff_name": _attendance_staff_name(user),
        "date": today,
        "checkin_time": now_ist_str(),
        "checkout_time": None,
        "checkin_latitude": None,
        "checkin_longitude": None,
        "checkout_latitude": None,
        "checkout_longitude": None,
        "checkin_photo_url": None,
        "checkout_photo_url": None,
        "remarks": "Auto login attendance",
        "checkout_remarks": None,
        "is_checked_out": False,
        "user_id": user.get("user_id"),
        "source": "web_login",
    })


async def _auto_check_out(db, user: dict):
    if user.get("role") not in AUTO_CHECKOUT_ROLES:
        return
    today = today_ist_str()
    staff_id = _attendance_staff_id(user)
    await db.attendance.find_one_and_update(
        {"staff_id": staff_id, "date": today, "is_checked_out": False},
        {"$set": {
            "checkout_time": now_ist_str(),
            "checkout_latitude": None,
            "checkout_longitude": None,
            "checkout_photo_url": None,
            "checkout_remarks": "Auto logout attendance",
            "is_checked_out": True,
        }},
        return_document=True,
    )


@router.get("/setup-status")
async def setup_status():
    """Check if the app has been set up (first super_admin exists)."""
    db = get_db()
    admin_count = await db.users.count_documents({"role": "super_admin"})
    return {"is_setup": admin_count > 0}


@router.post("/setup")
async def first_time_setup(data: SetupRequest):
    """Create the first super_admin account. Only works if no super_admin exists yet."""
    db = get_db()
    admin_count = await db.users.count_documents({"role": "super_admin"})
    if admin_count > 0:
        raise HTTPException(status_code=400, detail="App is already set up")

    existing = await db.users.find_one({"username": data.username})
    if existing:
        raise HTTPException(status_code=400, detail="Username already taken")

    user_doc = {
        "user_id": generate_user_id(),
        "username": data.username,
        "password_hash": hash_password(data.password),
        "role": "super_admin",
        "status": "active",
        "full_name": data.full_name,
        "phone": data.phone,
        "staff_id": None,
        "company_id": None,
        "created_at": now_ist_str(),
    }
    await db.users.insert_one(user_doc)

    token = create_access_token({"sub": data.username, "token_version": user_doc.get('token_version', 0)})
    user_payload = await _user_response(db, user_doc)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user_payload,
    }


@router.post("/register")
async def register_company(data: CompanyCreate):
    """Register a new company and its first admin user."""
    db = get_db()
    
    # 1. Check email and company code uniqueness
    existing_company = await db.companies.find_one({
        "$or": [
            {"email": data.email},
            {"company_code": data.company_code.lower()}
        ]
    })
    if existing_company:
        raise HTTPException(
            status_code=400,
            detail="Company code or email address is already registered."
        )

    # Enforce global username uniqueness for admin
    admin_username = data.email.lower()
    existing_user = await db.users.find_one({"username": admin_username})
    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="An account with this email address already exists."
        )

    from uuid import uuid4
    from datetime import datetime, timedelta
    company_id = str(uuid4())
    trial_start = today_ist_str()
    trial_end = (datetime.strptime(trial_start, "%Y-%m-%d") + timedelta(days=30)).strftime("%Y-%m-%d")

    company_doc = {
        "company_id": company_id,
        "company_name": data.company_name,
        "company_code": data.company_code.lower(),
        "logo": None,
        "email": data.email,
        "phone": data.phone,
        "address": data.address,
        "gst_number": data.gst_number,
        "subscription_plan": "trial",
        "max_technicians": 2, # default trial limit
        "trial_start_date": trial_start,
        "trial_end_date": trial_end,
        "is_active": True,
        "created_at": now_ist_str(),
        "last_login": now_ist_str(),
        "last_activity": now_ist_str()
    }
    
    await db.companies.insert_one(company_doc)
    from ..utils.audit_logger import log_audit
    await log_audit(db, "company_created", company_id, data.company_name, admin_username)

    # Set company context to insert admin user and seeds in the correct tenant context
    from ..tenant import set_company_id
    set_company_id(company_id)

    # Insert admin user
    user_doc = {
        "user_id": generate_user_id(),
        "username": admin_username,
        "password_hash": hash_password(data.admin_password),
        "role": "admin",
        "status": "active",
        "full_name": data.admin_full_name,
        "phone": data.phone,
        "staff_id": None,
        "company_id": company_id,
        "created_at": now_ist_str()
    }
    await db.users.insert_one(user_doc)

    # Seed default lookup lists for this tenant
    from ..models.lookup import DEFAULT_LOOKUPS
    for list_type, items in DEFAULT_LOOKUPS.items():
        await db.lookups.update_one(
            {"list_type": list_type},
            {"$set": {
                "list_type": list_type,
                "company_id": company_id,
                "items": [{"value": i["value"], "label": i["label"], "is_active": True} for i in items]
            }},
            upsert=True
        )

    await _auto_check_in(db, user_doc)
    
    token = create_access_token({"sub": admin_username})
    user_payload = await _user_response(db, user_doc)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user_payload
    }


@router.post("/login", response_model=TokenResponse)
@limiter.limit("5/minute")
async def login(request: Request, data: LoginRequest):
    db = get_db()
    if settings.ENVIRONMENT != "test":
        await enforce_rate_limit(db, request, "login-account", 10, 900, data.username.strip().casefold(), per_ip=False)
    user = await db.users.find_one({"username": data.username})
    if not user or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    if user.get("status") != "active":
        raise HTTPException(status_code=403, detail="Account is inactive")

    # Enforce platform restrictions
    if user["role"] == UserRole.technician:
        if data.platform != "mobile":
            raise HTTPException(
                status_code=403, 
                detail="Staff accounts can only log in via the mobile app"
            )
    elif user["role"] in [UserRole.admin, UserRole.manager, UserRole.sales]:
        if data.platform == "mobile":
            # For now, allow admins on mobile too, but if user meant ONLY mobile for staff 
            # and ONLY web for admin, we could block admin on mobile.
            # User said "staff login will be only on mobile app".
            pass
        elif data.platform == "web":
            pass

    if user.get("company_id"):
        await db.companies.update_one(
            {"company_id": user["company_id"]},
            {"$set": {"last_login": now_ist_str(), "last_activity": now_ist_str()}}
        )

    await _auto_check_in(db, user)
    token = create_access_token({"sub": data.username, "token_version": user.get('token_version', 0)})
    user_payload = await _user_response(db, user)
    if request.headers.get("X-Web-Session") == "cookie" and data.platform == "web":
        response = JSONResponse(jsonable_encoder({"user": user_payload, "csrf": csrf_for(token)}))
        response.set_cookie("fieldnexa_session", token, httponly=True, secure=True, samesite="lax",
                            max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60)
        return response
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user_payload,
    }


@router.get("/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    db = get_db()
    return await _user_response(db, current_user)


@router.post("/logout")
async def logout(current_user: dict = Depends(get_current_user)):
    db = get_db()
    await _auto_check_out(db, current_user)
    if not current_user.get("is_impersonating"):
        await db.users.update_one({"user_id": current_user["user_id"]}, {"$inc": {"token_version": 1}})
    response = JSONResponse({"message": "Logged out"})
    response.delete_cookie("fieldnexa_session")
    return response
