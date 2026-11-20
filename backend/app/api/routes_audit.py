from fastapi import APIRouter
from app.security.audit_logger import audit_logger

router = APIRouter(prefix="/audit", tags=["Audit Log"])

@router.get("/logs")
def get_audit_logs():
    return audit_logger.get_logs()

@router.get("/verify")
def verify_audit_integrity():
    return audit_logger.verify_integrity()
