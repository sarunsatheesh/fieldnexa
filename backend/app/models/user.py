from pydantic import BaseModel, Field, EmailStr
from typing import Optional
from enum import Enum


class UserRole(str, Enum):
    super_admin = "super_admin"
    admin = "admin"
    technician = "technician"
    manager = "manager"
    sales = "sales"


class PlatformType(str, Enum):
    web = "web"
    mobile = "mobile"
    any = "any"


class UserStatus(str, Enum):
    active = "active"
    inactive = "inactive"


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=8, max_length=128)
    role: UserRole
    full_name: Optional[str] = None
    phone: Optional[str] = None
    staff_id: Optional[str] = None  # Link to staff record
    company_id: Optional[str] = None


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    role: Optional[UserRole] = None
    status: Optional[UserStatus] = None
    staff_id: Optional[str] = None


class UserResponse(BaseModel):
    user_id: str
    username: str
    role: UserRole
    status: UserStatus
    full_name: Optional[str] = None
    phone: Optional[str] = None
    staff_id: Optional[str] = None
    profile_photo_url: Optional[str] = None
    company_id: Optional[str] = None
    created_at: str
    is_impersonating: Optional[bool] = False


class LoginRequest(BaseModel):
    username: str
    password: str
    platform: PlatformType = PlatformType.any


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class SetupRequest(BaseModel):
    username: str = Field(..., min_length=3)
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str
    phone: Optional[str] = None
