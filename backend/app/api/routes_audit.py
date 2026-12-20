import json
from fastapi import APIRouter, Depends
from app.core.auth import require_role
from app.db.data_store import SessionLocal, AuditModel
from app.security.audit_logger import audit_logger

router = APIRouter(prefix="/audit", tags=["Audit Log"])


def _load_persisted_chain() -> tuple[list[dict], dict | None]:
    session = SessionLocal()
    try:
        rows = session.query(AuditModel).order_by(AuditModel.block_index.asc()).all()
        chain = []
        for row in rows:
            try:
                details = json.loads(row.details_json) if row.details_json else {}
            except Exception:
                return [], {
                    "valid": False,
                    "error": f"Malformed audit payload JSON at block {row.block_index}",
                    "tampered_index": row.block_index,
                }
            chain.append({
                "index": row.block_index,
                "timestamp": row.timestamp,
                "actor": row.actor,
                "role": row.role,
                "action": row.action,
                "details": details,
                "prev_hash": row.prev_hash,
                "hash": row.block_hash,
            })
        return chain, None
    finally:
        session.close()


@router.get("/logs")
def get_audit_logs(user: dict = Depends(require_role("CONTROLLER", "DEAN"))):
    _ = user
    chain, err = _load_persisted_chain()
    if err is None and chain:
        return chain
    return audit_logger.get_logs()


@router.get("/verify")
def verify_audit_integrity(user: dict = Depends(require_role("CONTROLLER", "DEAN"))):
    _ = user
    chain, err = _load_persisted_chain()
    if err is not None:
        return err
    return audit_logger.verify_integrity(chain_override=chain if chain else None)
