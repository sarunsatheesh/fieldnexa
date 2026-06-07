from uuid import uuid4
from .timezone import now_ist_str
from typing import Optional

async def log_audit(db, action: str, company_id: Optional[str], company_name: Optional[str], username: str):
    audit_doc = {
        "log_id": str(uuid4()),
        "action": action,
        "company_id": company_id,
        "company_name": company_name,
        "username": username,
        "timestamp": now_ist_str()
    }
    await db.audit_logs.insert_one(audit_doc)
