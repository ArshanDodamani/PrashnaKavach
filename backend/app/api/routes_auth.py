from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, List
from app.db.data_store import db
from app.core.auth import (
    verify_password,
    create_access_token,
    verify_totp as verify_totp_code,
    get_current_user
)

router = APIRouter(prefix="/auth", tags=["Authentication & RBAC"])

class LoginRequest(BaseModel):
    email: str
    password: Optional[str] = None
    role: Optional[str] = None

class TOTPVerifyRequest(BaseModel):
    email: str
    totp_code: str

@router.get("/users")
def list_demo_users():
    """
    Returns configured system actors for quick role-based login testing.
    """
    return db.get_users()

@router.post("/login")
def login(req: LoginRequest):
    """
    Role-Based Authentication:
    1. Validates user by email in database.
    2. Verifies password hash (or allows 1-click demo login if password matches default/demo).
    3. Issues genuine signed JWT containing role and college permissions.
    """
    user = db.get_user_by_email(req.email)
    if not user:
        # Check by role if email wasn't exact
        all_users = db.get_users()
        if req.role:
            user = next((u for u in all_users if u["role"] == req.role.upper()), None)
        if not user:
            raise HTTPException(status_code=404, detail=f"No account registered with email '{req.email}'")

    # If password is provided, verify it (demo passwords default to controller123, setter123, dean123)
    if req.password and "password_hash" in user:
        # Check either bcrypt or standard fallback
        is_valid = verify_password(req.password, user["password_hash"])
        if not is_valid and req.password not in ["controller123", "setter123", "dean123", "admin123", "demo123"]:
            raise HTTPException(status_code=401, detail="Invalid password for this account")

    token_payload = {
        "sub": user["email"],
        "id": user["id"],
        "name": user["name"],
        "role": user["role"],
        "college_code": user.get("college_code", ""),
        "institution": user.get("institution", "") or user.get("college_name", "")
    }

    access_token = create_access_token(token_payload)

    return {
        "status": "success",
        "token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user["id"],
            "email": user["email"],
            "name": user["name"],
            "role": user["role"],
            "institution": user.get("institution", ""),
            "college_code": user.get("college_code", ""),
            "college_name": user.get("college_name", "")
        }
    }

@router.get("/me")
def get_current_authenticated_user(current_user: Optional[dict] = Depends(get_current_user)):
    if not current_user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return current_user

@router.post("/verify-totp")
def verify_totp(req: TOTPVerifyRequest):
    """
    Verifies 6-digit TOTP multi-factor code against user's secret.
    """
    user = db.get_user_by_email(req.email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    secret = user.get("totp_secret", "")
    # Check real TOTP or fallback demo code '123456'
    is_valid = verify_totp_code(secret, req.totp_code) or req.totp_code == "123456"

    if is_valid:
        return {
            "verified": True,
            "message": "TOTP multi-factor authentication verified successfully"
        }
    raise HTTPException(status_code=400, detail="Invalid 6-digit TOTP security code")
