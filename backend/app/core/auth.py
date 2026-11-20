"""
Real authentication module:
- bcrypt password hashing
- PyJWT token generation & validation
- pyotp TOTP (RFC 6238) verification
- FastAPI dependency injection for protected routes
"""

import time
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt
import pyotp
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.config import settings

security_scheme = HTTPBearer(auto_error=False)

# ---------------------------------------------------------------------------
# Password hashing (bcrypt)
# ---------------------------------------------------------------------------

def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()

def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())

# ---------------------------------------------------------------------------
# JWT tokens
# ---------------------------------------------------------------------------

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire, "iat": datetime.now(timezone.utc)})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def decode_access_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

# ---------------------------------------------------------------------------
# TOTP (RFC 6238 — Google Authenticator compatible)
# ---------------------------------------------------------------------------

def generate_totp_secret() -> str:
    """Generate a new base32 TOTP secret for a user."""
    return pyotp.random_base32()

def get_totp_uri(secret: str, email: str) -> str:
    """Generate a provisioning URI for QR code scanning."""
    return pyotp.totp.TOTP(secret).provisioning_uri(name=email, issuer_name="PrashnaKavach")

def verify_totp(secret: str, code: str) -> bool:
    """Verify a 6-digit TOTP code against the user's secret. Accepts ±1 time window."""
    totp = pyotp.TOTP(secret)
    return totp.verify(code, valid_window=1)

def get_current_totp(secret: str) -> str:
    """Get the current valid TOTP code (for demo/testing display)."""
    return pyotp.TOTP(secret).now()

# ---------------------------------------------------------------------------
# FastAPI dependency — extract & validate the current user from Bearer token
# ---------------------------------------------------------------------------

def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme)) -> dict:
    """
    Dependency that extracts the JWT from the Authorization header,
    decodes it, and returns the user payload.
    Returns None for unauthenticated requests (public endpoints).
    """
    if credentials is None:
        return None
    payload = decode_access_token(credentials.credentials)
    return payload

def require_role(*roles: str):
    """
    Factory that returns a dependency requiring the user to have one of the
    specified roles (CONTROLLER, SETTER, DEAN).
    """
    def _check(user: dict = Depends(get_current_user)):
        if user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
        if user.get("role") not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Requires role: {', '.join(roles)}")
        return user
    return _check
