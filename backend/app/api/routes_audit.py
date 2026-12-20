from fastapi import APIRouter, Depends
from app.core.auth import require_role
from app.security.audit_logger import audit_logger

router = APIRouter(prefix="/audit", tags=["Audit Log"])

@router.get("/logs")
def get_audit_logs(user: dict = Depends(require_role("CONTROLLER", "DEAN"))):
    _ = user
    return audit_logger.get_logs()

@router.get("/verify")
def verify_audit_integrity(user: dict = Depends(require_role("CONTROLLER", "DEAN"))):
    _ = user
    return audit_logger.verify_integrity()
