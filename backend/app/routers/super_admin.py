from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import List, Optional
import io
import csv
from datetime import datetime, timedelta

from ..auth.utils import require_super_admin, create_access_token
from ..database import get_db
from ..models.company import CompanyLimitsUpdate
from ..utils.timezone import today_ist_str, now_ist_str
from ..utils.audit_logger import log_audit

router = APIRouter(prefix="/super-admin", tags=["Super Admin"])

class StatusUpdate(BaseModel):
    is_active: bool

class ExtendTrialRequest(BaseModel):
    days: int

@router.get("/dashboard")
async def get_super_admin_dashboard(current_user: dict = Depends(require_super_admin)):
    db = get_db()
    companies = await db.companies.find({}).to_list(1000)
    
    total_companies = len(companies)
    active_companies = 0
    trial_companies = 0
    expired_companies = 0
    suspended_companies = 0
    
    # Active trials, expiring today, expiring in 7 days, expired trials
    active_trials = 0
    expired_trials = 0
    expiring_today = 0
    expiring_7_days = 0
    
    today_str = today_ist_str()
    today_dt = datetime.strptime(today_str, "%Y-%m-%d")
    seven_days_later = (today_dt + timedelta(days=7)).strftime("%Y-%m-%d")
    
    for company in companies:
        if not company.get("is_active", True):
            suspended_companies += 1
        else:
            active_companies += 1
            
        plan = company.get("subscription_plan", "trial")
        if plan == "trial":
            trial_companies += 1
            end_date_str = company.get("trial_end_date", "")
            if end_date_str < today_str:
                expired_companies += 1
                expired_trials += 1
            else:
                if company.get("is_active", True):
                    active_trials += 1
                if end_date_str == today_str:
                    expiring_today += 1
                if today_str <= end_date_str <= seven_days_later:
                    expiring_7_days += 1

    total_technicians = await db.users.count_documents({"role": "technician"})
    total_users = await db.users.count_documents({})

    paying_companies = sum(1 for c in companies if c.get("subscription_plan", "trial") != "trial" and c.get("is_active", True))

    return {
        "total_companies": total_companies,
        "active_companies": active_companies,
        "trial_companies": trial_companies,
        "expired_companies": expired_companies,
        "suspended_companies": suspended_companies,
        "paying_companies": paying_companies,
        "active_trials": active_trials,
        "expired_trials": expired_trials,
        "expiring_today": expiring_today,
        "expiring_7_days": expiring_7_days,
        "total_technicians": total_technicians,
        "total_users": total_users,
        "monthly_revenue": 0,
        "annual_revenue": 0,
        "renewal_due": 0
    }

@router.get("/companies")
async def list_companies(
    search: Optional[str] = Query(None),
    plan: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    current_user: dict = Depends(require_super_admin)
):
    db = get_db()
    query = {}
    today = today_ist_str()

    # Search filter
    if search:
        query["$or"] = [
            {"company_name": {"$regex": search, "$options": "i"}},
            {"company_code": {"$regex": search, "$options": "i"}},
            {"email": {"$regex": search, "$options": "i"}}
        ]

    # Plan filter
    if plan:
        query["subscription_plan"] = plan.lower()

    # Status filter
    if status:
        status = status.lower()
        if status == "active":
            query["is_active"] = True
        elif status == "suspended":
            query["is_active"] = False
        elif status == "trial":
            query["subscription_plan"] = "trial"
            query["trial_end_date"] = {"$gte": today}
            query["is_active"] = True
        elif status == "expired":
            query["subscription_plan"] = "trial"
            query["trial_end_date"] = {"$lt": today}
        elif status == "expired_today":
            query["subscription_plan"] = "trial"
            query["trial_end_date"] = today
        elif status == "expired_7_days":
            seven_days_later = (datetime.strptime(today, "%Y-%m-%d") + timedelta(days=7)).strftime("%Y-%m-%d")
            query["subscription_plan"] = "trial"
            query["trial_end_date"] = {"$gte": today, "$lte": seven_days_later}

    companies = await db.companies.find(query).to_list(1000)

    # Dynamic metrics aggregation for listing
    extended_companies = []
    for c in companies:
        c.pop("_id", None)
        c_id = c["company_id"]
        
        # Technician Counts
        active_techs = await db.users.count_documents({"company_id": c_id, "role": "technician", "status": "active"})
        
        # Jobs Created
        jobs_created = await db.jobs.count_documents({"company_id": c_id})
        
        c["active_technicians"] = active_techs
        c["jobs_created"] = jobs_created
        c["last_login"] = c.get("last_login")
        c["last_activity"] = c.get("last_activity")
        
        extended_companies.append(c)

    return extended_companies

@router.get("/companies/{company_id}")
async def get_company_details(company_id: str, current_user: dict = Depends(require_super_admin)):
    db = get_db()
    company = await db.companies.find_one({"company_id": company_id})
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    
    company.pop("_id", None)

    # Find Admin Info
    admin_user = await db.users.find_one({"company_id": company_id, "role": "admin"})
    admin_info = None
    if admin_user:
        admin_info = {
            "name": admin_user.get("full_name") or admin_user.get("username"),
            "email": admin_user.get("username"),
            "phone": admin_user.get("phone") or "N/A"
        }

    # Sum Expenses:
    # 1. Job-level expenses
    total_update_expenses = 0.0
    updates_list = await db.daily_updates.find({"company_id": company_id}).to_list(1000)
    for u in updates_list:
        total_update_expenses += float(u.get("expense", 0) or 0)
        
    # 2. Allowance/Travel expenses
    total_allowance_expenses = 0.0
    allowances_list = await db.attendance_allowances.find({"company_id": company_id}).to_list(1000)
    for a in allowances_list:
        total_allowance_expenses += float(a.get("amount", 0) or 0)

    total_expenses = total_update_expenses + total_allowance_expenses

    # Usage Statistics
    usage = {
        "total_technicians": await db.users.count_documents({"company_id": company_id, "role": "technician"}),
        "active_technicians": await db.users.count_documents({"company_id": company_id, "role": "technician", "status": "active"}),
        "total_customers": await db.customers.count_documents({"company_id": company_id}),
        "total_jobs": await db.jobs.count_documents({"company_id": company_id}),
        "total_attendance_records": await db.attendance.count_documents({"company_id": company_id}),
        "total_expenses": total_expenses
    }

    # Last Activity Details
    last_job = await db.jobs.find({"company_id": company_id}).sort("job_id", -1).limit(1).to_list(1)
    last_job_date = last_job[0].get("service_request_date") if last_job else None

    last_att = await db.attendance.find({"company_id": company_id}).sort("checkin_time", -1).limit(1).to_list(1)
    last_att_time = last_att[0].get("checkin_time") if last_att else None

    activity = {
        "last_login": company.get("last_login"),
        "last_activity": company.get("last_activity"),
        "last_job_created": last_job_date,
        "last_attendance_submitted": last_att_time
    }

    return {
        "company": company,
        "admin": admin_info,
        "usage": usage,
        "activity": activity
    }

@router.post("/companies/{company_id}/status")
async def update_company_status(
    company_id: str,
    payload: StatusUpdate,
    current_user: dict = Depends(require_super_admin)
):
    db = get_db()
    company = await db.companies.find_one({"company_id": company_id})
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    result = await db.companies.find_one_and_update(
        {"company_id": company_id},
        {"$set": {"is_active": payload.is_active}},
        return_document=True
    )
    
    # Audit log
    action = "company_activated" if payload.is_active else "company_suspended"
    await log_audit(db, action, company_id, company.get("company_name"), current_user["username"])

    result.pop("_id", None)
    return result

@router.post("/companies/{company_id}/limits")
async def update_company_limits(
    company_id: str,
    data: CompanyLimitsUpdate,
    current_user: dict = Depends(require_super_admin)
):
    db = get_db()
    company = await db.companies.find_one({"company_id": company_id})
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    update_data = {k: v for k, v in data.model_dump().items() if v is not None}
    if not update_data:
        raise HTTPException(status_code=400, detail="No limits update fields provided")
        
    result = await db.companies.find_one_and_update(
        {"company_id": company_id},
        {"$set": update_data},
        return_document=True
    )

    # Logging audit entries based on changed fields
    username = current_user["username"]
    company_name = company.get("company_name")

    if data.subscription_plan is not None and data.subscription_plan != company.get("subscription_plan"):
        await log_audit(db, "plan_changed", company_id, company_name, username)
        
    if data.max_technicians is not None and data.max_technicians != company.get("max_technicians"):
        await log_audit(db, "technician_limit_changed", company_id, company_name, username)

    if data.trial_end_date is not None and data.trial_end_date != company.get("trial_end_date"):
        await log_audit(db, "trial_extended", company_id, company_name, username)

    result.pop("_id", None)
    return result

@router.post("/companies/{company_id}/extend-trial")
async def extend_company_trial(
    company_id: str,
    payload: ExtendTrialRequest,
    current_user: dict = Depends(require_super_admin)
):
    db = get_db()
    company = await db.companies.find_one({"company_id": company_id})
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    current_end_str = company.get("trial_end_date")
    today_str = today_ist_str()

    try:
        current_end = datetime.strptime(current_end_str, "%Y-%m-%d")
    except Exception:
        current_end = datetime.strptime(today_str, "%Y-%m-%d")

    # Extend from the current end date, or from today if it is already expired
    base_date = max(current_end, datetime.strptime(today_str, "%Y-%m-%d"))
    new_end = base_date + timedelta(days=payload.days)
    new_end_str = new_end.strftime("%Y-%m-%d")

    result = await db.companies.find_one_and_update(
        {"company_id": company_id},
        {"$set": {"trial_end_date": new_end_str}},
        return_document=True
    )

    # Log action
    await log_audit(db, "trial_extended", company_id, company.get("company_name"), current_user["username"])

    result.pop("_id", None)
    return result

@router.post("/companies/{company_id}/impersonate")
async def impersonate_company(
    company_id: str,
    current_user: dict = Depends(require_super_admin)
):
    db = get_db()
    company = await db.companies.find_one({"company_id": company_id})
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    # Generate access token with impersonation claim
    token = create_access_token({
        "sub": current_user["username"],
        "impersonate_company_id": company_id
    })

    # Log action
    await log_audit(db, "admin_login_as_company", company_id, company.get("company_name"), current_user["username"])

    return {
        "access_token": token,
        "token_type": "bearer"
    }

@router.get("/audit-logs")
async def get_audit_logs(
    search: Optional[str] = Query(None),
    current_user: dict = Depends(require_super_admin)
):
    db = get_db()
    query = {}
    if search:
        query["$or"] = [
            {"action": {"$regex": search, "$options": "i"}},
            {"company_name": {"$regex": search, "$options": "i"}},
            {"username": {"$regex": search, "$options": "i"}}
        ]
        
    logs = await db.audit_logs.find(query).sort("timestamp", -1).to_list(1000)
    for log in logs:
        log.pop("_id", None)
    return logs

# CSV Export endpoints
@router.get("/export/companies")
async def export_companies(token: str = Query(...)):
    # Authenticate via query token manually since downloads bypass Authorization headers in raw anchor tags
    from ..auth.utils import decode_token
    payload = decode_token(token)
    username = payload.get("sub")
    db = get_db()
    user = await db.users.find_one({"username": username})
    if not user or user.get("role") != "super_admin":
        raise HTTPException(status_code=403, detail="Forbidden")

    companies = await db.companies.find({}).to_list(1000)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Company Name", "Company Code", "Email", "Phone", "Plan", 
        "Max Techs", "Trial Start Date", "Trial End Date", "Status", "Created At"
    ])
    
    for c in companies:
        writer.writerow([
            c.get("company_name"), c.get("company_code"), c.get("email"), c.get("phone"),
            c.get("subscription_plan"), c.get("max_technicians"), c.get("trial_start_date"),
            c.get("trial_end_date"), "Active" if c.get("is_active", True) else "Suspended",
            c.get("created_at")
        ])

    return StreamingResponse(
        io.BytesIO(output.getvalue().encode()),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=companies_report.csv"}
    )

@router.get("/export/trials")
async def export_trials(token: str = Query(...)):
    from ..auth.utils import decode_token
    payload = decode_token(token)
    username = payload.get("sub")
    db = get_db()
    user = await db.users.find_one({"username": username})
    if not user or user.get("role") != "super_admin":
        raise HTTPException(status_code=403, detail="Forbidden")

    companies = await db.companies.find({"subscription_plan": "trial"}).to_list(1000)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Company Name", "Company Code", "Email", "Phone", "Trial Start Date", 
        "Trial End Date", "Days Remaining", "Status"
    ])

    today = datetime.strptime(today_ist_str(), "%Y-%m-%d")
    for c in companies:
        end_date_str = c.get("trial_end_date", "")
        try:
            end_date = datetime.strptime(end_date_str, "%Y-%m-%d")
            days_left = (end_date - today).days
        except Exception:
            days_left = 0

        writer.writerow([
            c.get("company_name"), c.get("company_code"), c.get("email"), c.get("phone"),
            c.get("trial_start_date"), end_date_str, max(0, days_left),
            "Active" if c.get("is_active", True) else "Suspended"
        ])

    return StreamingResponse(
        io.BytesIO(output.getvalue().encode()),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=trials_report.csv"}
    )

@router.get("/export/usage")
async def export_usage(token: str = Query(...)):
    from ..auth.utils import decode_token
    payload = decode_token(token)
    username = payload.get("sub")
    db = get_db()
    user = await db.users.find_one({"username": username})
    if not user or user.get("role") != "super_admin":
        raise HTTPException(status_code=403, detail="Forbidden")

    companies = await db.companies.find({}).to_list(1000)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Company Name", "Company Code", "Total Technicians", "Active Technicians",
        "Total Customers", "Total Jobs", "Total Attendance Records"
    ])

    for c in companies:
        c_id = c["company_id"]
        total_techs = await db.users.count_documents({"company_id": c_id, "role": "technician"})
        active_techs = await db.users.count_documents({"company_id": c_id, "role": "technician", "status": "active"})
        total_customers = await db.customers.count_documents({"company_id": c_id})
        total_jobs = await db.jobs.count_documents({"company_id": c_id})
        total_attendance = await db.attendance.count_documents({"company_id": c_id})

        writer.writerow([
            c.get("company_name"), c.get("company_code"), total_techs, active_techs,
            total_customers, total_jobs, total_attendance
        ])

    return StreamingResponse(
        io.BytesIO(output.getvalue().encode()),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=usage_report.csv"}
    )
