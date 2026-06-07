from pydantic import BaseModel, Field
from typing import Optional

class AuditLogCreate(BaseModel):
    action: str
    company_id: Optional[str] = None
    company_name: Optional[str] = None
    username: str

class AuditLog(BaseModel):
    log_id: str
    action: str
    company_id: Optional[str] = None
    company_name: Optional[str] = None
    username: str
    timestamp: str
