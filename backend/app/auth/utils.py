import hmac
from fastapi import Request
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
import bcrypt
from datetime import datetime, timedelta, timezone
from typing import Optional
import jwt
from jwt.exceptions import InvalidTokenError
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from ..config import settings
from ..database import get_db

from ..tenant import set_company_id

bearer_scheme = HTTPBearer(auto_error=False)
hasher = PasswordHasher()


def csrf_for(token):
    return hmac.digest(settings.SECRET_KEY.encode(), b"csrf:" + token.encode(), "sha256").hex()


def hash_password(password: str) -> str:
    return hasher.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    try:
        if hashed.startswith("$2"):
            return bcrypt.checkpw(plain.encode(), hashed.encode())
        return hasher.verify(hashed, plain)
    except (InvalidHashError, VerificationError, ValueError):
        return False


def create_access_token(data: dict, expires_delta=None) -> str:
    to_encode = data.copy()
    from datetime import datetime, timedelta, timezone
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(
        to_encode, 
        settings.SECRET_KEY, 
        algorithm=settings.ALGORITHM
    )


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(
            token, 
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
    except InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Invalid token"
        )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    request: Request = None,
):
    token = credentials.credentials if credentials else request.cookies.get("fieldnexa_session")
    if not token:
        raise HTTPException(401, "Sign in required")
    if not credentials and request.method not in ("GET", "HEAD", "OPTIONS"):
        if not hmac.compare_digest(request.headers.get("X-CSRF-Token", ""), csrf_for(token)):
            raise HTTPException(403, "Invalid session verification")
    payload = decode_token(token)
    if payload.get('token_use') not in (None, 'access'):
        raise HTTPException(status_code=401, detail='Invalid access token')
    username = payload.get("sub")
    if not username:
        raise HTTPException(status_code=401, detail="Invalid token payload")
    db = get_db()
    lookup_field = 'user_id' if payload.get('token_use') == 'access' else 'username'
    user = await db.users.find_one({lookup_field: username})
    if not user or user.get("status") != "active":
        raise HTTPException(status_code=401, detail="User not found or inactive")
    if payload.get('token_version', 0) != user.get('token_version', 0):
        raise HTTPException(status_code=401, detail='Session revoked. Please log in again.')
    
    company_id = user.get("company_id")
    is_impersonating = False
    
    # Check for impersonation claim
    impersonated_company_id = payload.get("impersonate_company_id")
    if user.get("role") == "super_admin" and impersonated_company_id:
        company_id = impersonated_company_id
        is_impersonating = True
        user["company_id"] = company_id
        user["role"] = "admin"  # Impersonating as company admin
        user["is_impersonating"] = True
        
    set_company_id(company_id)

    if company_id:
        from ..utils.timezone import now_ist_str
        await db.companies.update_one(
            {"company_id": company_id},
            {"$set": {"last_activity": now_ist_str()}}
        )

    # Check if company is active for non-super_admin users (unless impersonating, though active check is still useful)
    if (user.get("role") != "super_admin" or is_impersonating) and company_id:
        company = await db.companies.find_one({"company_id": company_id})
        if not company:
            raise HTTPException(status_code=403, detail="Company not found")
        if not company.get("is_active", True):
            raise HTTPException(status_code=403, detail="Company account is suspended or inactive")
            
    return user


def require_role(*roles: str):
    async def role_checker(current_user: dict = Depends(get_current_user)):
        if current_user.get("role") not in roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return current_user
    return role_checker


# Role shortcuts
require_super_admin = require_role("super_admin")
require_admin = require_role("admin")
require_admin_or_manager = require_role("admin", "manager")
require_any = require_role("super_admin", "admin", "manager", "technician")
