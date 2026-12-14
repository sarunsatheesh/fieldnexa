import asyncio
import logging
from pymongo.errors import DuplicateKeyError
from datetime import datetime, timedelta

from .notifications import notify_users
from .timezone import IST, now_ist, now_ist_str

logger = logging.getLogger("uvicorn.error")


def _parse_job_datetime(job: dict):
    scheduled_date = (job.get("scheduled_date") or "").strip()
    preferred_time = (job.get("preferred_time") or "").strip()
    if not scheduled_date or not preferred_time:
        return None

    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %I:%M %p"):
        try:
            return IST.localize(datetime.strptime(f"{scheduled_date} {preferred_time}", fmt))
        except ValueError:
            continue
    return None


async def send_due_job_reminders(db):
    now = now_ist()
    date_floor = (now - timedelta(days=1)).strftime("%Y-%m-%d")
    date_ceiling = (now + timedelta(days=1)).strftime("%Y-%m-%d")
    jobs = await db.jobs.find({
        "assigned_staff_id": {"$ne": None},
        "status": {"$in": ["pending", "in_progress"]},
        "scheduled_date": {"$gte": date_floor, "$lte": date_ceiling},
        "preferred_time": {"$nin": [None, ""]},
        "reminder_15_sent_at": {"$exists": False},
    }).to_list(1000)

    for job in jobs:
        job_at = _parse_job_datetime(job)
        if not job_at:
            continue

        reminder_at = job_at - timedelta(minutes=15)
        if not (reminder_at <= now < job_at):
            continue

        result = await db.jobs.update_one(
            {"job_id": job["job_id"], "reminder_15_sent_at": {"$exists": False}},
            {"$set": {"reminder_15_sent_at": now_ist_str()}},
        )
        if result.modified_count != 1:
            continue

        tech_user = await db.users.find_one({
            "staff_id": job.get("assigned_staff_id"),
            "role": "technician",
            "status": "active",
        })
        if not tech_user or not tech_user.get("user_id"):
            continue

        await notify_users(
            db,
            [tech_user["user_id"]],
            "Job Reminder",
            f"{job['job_id']} starts in 15 minutes - {job.get('customer_name', '')}",
            {"job_id": job["job_id"], "type": "job_reminder_15"},
        )


async def send_due_customer_callbacks(db):
    due = await db.jobs.find({"customer_callback.at": {"$lte": now_ist_str()},
                             "customer_callback.sent_at": {"$exists": False}}).limit(100).to_list(100)
    for job in due:
        callback = job["customer_callback"]
        user = await db.users.find_one({"staff_id": callback["staff_id"], "role": "technician", "status": "active"}) if callback.get("staff_id") else None
        if not user:
            continue
        result = await db.jobs.update_one({"job_id": job["job_id"], "customer_callback.update_id": callback["update_id"],
                                          "customer_callback.sent_at": {"$exists": False}},
                                         {"$set": {"customer_callback.sent_at": now_ist_str()}})
        if result.modified_count:
            await notify_users(db, [user["user_id"]], "Customer Callback Due",
                               f"Call {job.get('customer_name') or 'customer'} for {job['job_id']}",
                               {"job_id": job["job_id"], "type": "customer_callback"})


async def _claim_minute(db, group):
    # One persistent row per group. Competing upserts collide on MongoDB's unique _id.
    minute = int(now_ist().timestamp() // 60)
    try:
        result = await db.reminder_workers.update_one(
            {"_id": group, "minute": {"$lt": minute}},
            {"$set": {"minute": minute}}, upsert=True,
        )
        return bool(result.modified_count or result.upserted_id is not None)
    except DuplicateKeyError:
        return False


async def _reminder_loop(db, group, handlers, interval_seconds):
    while True:
        try:
            from ..tenant import set_company_id, _current_company_id
            if await _claim_minute(db, group):
                for company in await db.companies.find({'is_active': True}).to_list(None):
                    context = set_company_id(company['company_id'])
                    try:
                        for handler in handlers:
                            try:
                                await handler(db)
                            except Exception as exc:
                                logger.error("Reminder failed %s %s", handler.__name__, type(exc).__name__)
                    finally:
                        _current_company_id.reset(context)
        except Exception as exc:
            logger.error("event=reminder_claim_failed group=%s error=%s", group, type(exc).__name__)
        await asyncio.sleep(interval_seconds)


async def job_reminder_loop(db, interval_seconds: int = 60):
    await _reminder_loop(db, "jobs", (send_due_job_reminders, send_due_customer_callbacks,
                                      send_quotation_followups), interval_seconds)


async def send_quotation_followups(db):
    rows = await db.quotations.find({'followup_date': {'$lte': now_ist().strftime('%Y-%m-%d'), '$ne': None},
        'followup_done': False, 'followup_reminded': False}).to_list(None)
    for row in rows:
        owner = row.get('followup_owner')
        if not owner or not row.get('followup_date'):
            continue
        scope = {'followup_owner': owner, 'followup_date': row['followup_date'], 'followup_reminded': False}
        if row.get('customer_id'):
            scope['customer_id'] = row['customer_id']
        else:
            scope.update(customer_name=row['customer_name'], phone_number=row['phone_number'])
        result = await db.quotations.update_many(scope, {'$set': {'followup_reminded': True}})
        if result.modified_count:
            await notify_users(db, [owner], 'Customer follow-up',
                f"Follow up with {row['customer_name']} ({row['phone_number']}) about their quotation.",
                {'type': 'quotation_followup', 'quote_id': row['quote_id']})


def _normalize_role(role):
    return (role or "").strip().lower()


def _matches_role_group(user, role_group):
    if role_group == "admin_sales":
        return _normalize_role(user.get("role")) in {"admin", "sales"}
    if role_group == "others":
        return _normalize_role(user.get("role")) not in {"admin", "sales"}
    return True


async def _active_staff_users_needing_attendance(db, today: str, mode: str, role_group: str = "all"):
    users = await db.users.find({
        "status": "active",
        "staff_id": {"$nin": [None, ""]},
    }).to_list(2000)
    if not users:
        return []

    staff_ids = [u.get("staff_id") for u in users if u.get("staff_id")]
    active_staff = await db.staff.find({
        "staff_id": {"$in": staff_ids},
        "is_active": {"$ne": False},
    }).to_list(2000)
    active_staff_ids = {s.get("staff_id") for s in active_staff if s.get("staff_id")}

    rows = await db.attendance.find({"date": today, "staff_id": {"$in": list(active_staff_ids)}}).to_list(2000)
    attendance_by_staff = {row.get("staff_id"): row for row in rows}

    targets = []
    for user in users:
        if not _matches_role_group(user, role_group):
            continue
        staff_id = user.get("staff_id")
        if staff_id not in active_staff_ids:
            continue
        attendance = attendance_by_staff.get(staff_id)
        if mode == "login" and not attendance:
            targets.append(user)
        elif mode == "logout" and attendance and not attendance.get("is_checked_out"):
            targets.append(user)
    return targets


async def _send_attendance_reminder(
    db,
    reminder_type: str,
    hour: int,
    minute: int,
    title: str,
    message: str,
    mode: str,
    role_group: str = "all",
):
    now = now_ist()
    if not 0 <= (now.hour - hour) * 60 + now.minute - minute < 5:
        return

    today = now.strftime("%Y-%m-%d")
    already = await db.reminder_log.find_one({"type": reminder_type, "date": today})
    if already:
        return

    target_users = await _active_staff_users_needing_attendance(db, today, mode, role_group)
    try:
        await db.reminder_log.insert_one({
            "_id": f"{reminder_type}:{today}",
            "type": reminder_type,
            "date": today,
            "target_count": len(target_users),
            "created_at": now_ist_str(),
        })
    except DuplicateKeyError:
        return
    user_ids = [u.get("user_id") for u in target_users if u.get("user_id")]
    if not user_ids:
        return

    await notify_users(
        db,
        user_ids,
        title,
        message,
        {"type": reminder_type},
    )
    logger.info("event=attendance_reminder type=%s recipients=%d", reminder_type, len(user_ids))


async def send_attendance_login_reminder(db):
    """At 10:00 IST, remind active staff who have not checked in today."""
    await _send_attendance_reminder(
        db,
        "attendance_login_reminder",
        10,
        0,
        "Attendance Login Reminder",
        "Please check in for today.",
        "login",
    )


async def send_admin_sales_logout_reminder(db):
    """At 17:00 IST, remind admin and sales staff who checked in but have not checked out."""
    await _send_attendance_reminder(
        db,
        "attendance_logout_reminder_admin_sales",
        17,
        0,
        "Attendance Logout Reminder",
        "Please check out for today before closing your work.",
        "logout",
        "admin_sales",
    )


async def send_other_staff_logout_reminder(db):
    """At 20:00 IST, remind non-admin/sales staff who checked in but have not checked out."""
    await _send_attendance_reminder(
        db,
        "attendance_logout_reminder_others",
        20,
        0,
        "Attendance Logout Reminder",
        "Please check out for today before closing your work.",
        "logout",
        "others",
    )


async def logout_reminder_loop(db, interval_seconds: int = 60):
    await _reminder_loop(db, "attendance", (send_attendance_login_reminder,
        send_admin_sales_logout_reminder, send_other_staff_logout_reminder), interval_seconds)
