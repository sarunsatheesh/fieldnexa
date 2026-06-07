from pydantic import BaseModel, Field, EmailStr
from typing import Optional

class Company(BaseModel):
    company_id: str
    company_name: str
    company_code: str
    logo: Optional[str] = None
    email: EmailStr
    phone: str
    address: Optional[str] = None
    gst_number: Optional[str] = None
    subscription_plan: str = "trial"  # "trial", "growth", "enterprise"
    max_technicians: int = 2
    trial_start_date: str
    trial_end_date: str
    is_active: bool = True
    created_at: str

class CompanyCreate(BaseModel):
    company_name: str = Field(..., min_length=2, max_length=100)
    company_code: str = Field(..., min_length=2, max_length=50)
    email: EmailStr
    phone: str
    address: Optional[str] = None
    gst_number: Optional[str] = None
    admin_password: str = Field(..., min_length=6)
    admin_full_name: str

class CompanyUpdate(BaseModel):
    company_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    gst_number: Optional[str] = None
    logo: Optional[str] = None

class CompanyLimitsUpdate(BaseModel):
    subscription_plan: Optional[str] = None
    max_technicians: Optional[int] = None
    trial_end_date: Optional[str] = None
    is_active: Optional[bool] = None
