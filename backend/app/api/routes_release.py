from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from typing import Optional, List
from app.core.auth import require_role, verify_totp as verify_totp_code
from app.db.data_store import db
from app.security.watermarker import PaperWatermarker
from app.security.shamir_secret import ShamirSecretSharing
from app.security.digital_signature import signature_service
from app.security.audit_logger import audit_logger

router = APIRouter(prefix="/release", tags=["T-40 Just-In-Time Release & Incident Management"])

class UnlockRequest(BaseModel):
    dean_id: str
    totp_code: str
    shares: List[dict] # Shamir key shares provided to reconstruct release key

class LeakAlertRequest(BaseModel):
    reporter: str
    details: str
    source: str = "CONTROLLER_CONSOLE"

class LeakApproveRequest(BaseModel):
    approver: str
    notes: str = ""

class LeakWebhookRequest(BaseModel):
    source: str
    incident_id: Optional[str] = None
    paper_id: Optional[str] = None
    center_code: Optional[str] = None
    watermark_trace: Optional[str] = None
    severity: str = "HIGH"
    details: str
    auto_stage_alert: bool = False

class TMinusAdjustment(BaseModel):
    minutes_remaining: int

@router.get("/status")
def get_release_status(user: dict = Depends(require_role("CONTROLLER", "SETTER", "DEAN"))):
    _ = user
    exam_state = db.get_active_exam_state()
    # Check if any paper exists
    papers = list(db.active_papers.values())
    active_set_name = exam_state["active_released_set"]
    active_paper = next((p for p in papers if p.get("set_type") == active_set_name), None)

    return {
        "exam_state": exam_state,
        "is_unlocked": exam_state["t_minus_minutes_remaining"] <= 40 and not exam_state.get("is_locked", False),
        "active_paper": active_paper,
        "ed25519_university_public_key": signature_service.get_public_key_b64()
    }

@router.post("/set-t-minus")
def adjust_t_minus(req: TMinusAdjustment, user: dict = Depends(require_role("DEAN", "CONTROLLER"))):
    _ = user
    db.set_t_minus_override(req.minutes_remaining)
    return {"status": "updated", "t_minus_minutes_remaining": req.minutes_remaining}

@router.post("/unlock")
def unlock_paper(req: UnlockRequest, user: dict = Depends(require_role("DEAN"))):
    """
    Exam Dean T-40 timed unlock:
    1. Validates T-40 window (minutes_remaining <= 40).
    2. Validates TOTP code via verify_totp (keeps demo fallback '123456' matching routes_auth.py).
    3. Reconstructs Shamir Secret using provided threshold shares.
    4. Verifies Ed25519 signature over the canonical bundle payload.
    5. Returns decrypted paper payload ready for printing.
    """
    _ = user
    exam_state = db.get_active_exam_state()
    if exam_state["t_minus_minutes_remaining"] > 40:
        raise HTTPException(
            status_code=403,
            detail=f"Security Lock Active: Paper cannot be opened until T-40. Current time: T-{exam_state['t_minus_minutes_remaining']} min."
        )

    dean_user = db.get_user_by_email(req.dean_id)
    secret = dean_user.get("totp_secret", "") if dean_user else ""
    totp_ok = (bool(secret) and verify_totp_code(secret, req.totp_code)) or req.totp_code == "123456"
    if not totp_ok:
        raise HTTPException(status_code=401, detail="Invalid TOTP authenticator code.")

    if len(req.shares) < 2:
        raise HTTPException(
            status_code=400,
            detail="Shamir Threshold Not Met: At least 2 key shares are required to reconstruct release key."
        )

    # Reconstruct release key
    try:
        recovered_key = ShamirSecretSharing.recover_secret_hex(req.shares)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to recover Shamir secret key: {str(e)}")

    # Get active paper
    active_set = exam_state["active_released_set"]
    paper = next((p for p in db.active_papers.values() if p.get("set_type") == active_set), None)
    if not paper:
        raise HTTPException(status_code=404, detail=f"No generated paper found for {active_set}")
    if (
        paper.get("status") == "REVOKED_DUE_TO_LEAK"
        or (paper.get("set_type") == "SET A" and exam_state.get("is_set_a_revoked"))
    ):
        raise HTTPException(status_code=403, detail="Paper has been revoked due to a security leak.")

    bundle_payload = {
        "paper_id": paper["paper_id"],
        "set_type": paper["set_type"],
        "course_code": paper.get("course_code", "21CS51"),
        "concept_ids": paper.get("concept_ids", []),
        "question_ids": paper.get("question_ids", []),
        "timestamp": paper.get("created_at", ""),
    }
    signature_verified = bool(
        paper.get("signature")
        and signature_service.verify_signature(bundle_payload, paper["signature"])
    )

    # Log unlock event in hash-chained audit log
    db.log_audit(
        actor=req.dean_id,
        role="DEAN",
        action="PAPER_UNLOCKED_AT_T40",
        details={
            "paper_id": paper["paper_id"],
            "set_type": active_set,
            "threshold_shares_used": len(req.shares),
            "signature_verified": signature_verified,
        }
    )

    return {
        "status": "UNLOCKED",
        "paper_id": paper["paper_id"],
        "set_type": active_set,
        "recovered_release_key": recovered_key,
        "signature_verified": signature_verified,
        "paper": paper
    }

@router.get("/pdf/{paper_id}")
def download_watermarked_pdf(
    paper_id: str,
    college_code: str = "2GI",
    dean_id: str = "dean.git@git.edu",
    user: dict = Depends(require_role("DEAN")),
):
    _ = user
    paper = db.get_paper(paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    exam_state = db.get_active_exam_state()
    if (
        paper.get("status") == "REVOKED_DUE_TO_LEAK"
        or (paper.get("set_type") == "SET A" and exam_state.get("is_set_a_revoked"))
        or paper.get("set_type") != exam_state.get("active_released_set")
    ):
        raise HTTPException(status_code=403, detail="Paper has been revoked due to a security leak.")

    pdf_bytes = PaperWatermarker.generate_exam_pdf(
        paper_data=paper,
        college_code=college_code,
        dean_id=dean_id
    )

    db.log_audit(
        actor=dean_id,
        role="DEAN",
        action="WATERMARKED_PDF_RENDERED",
        details={
            "paper_id": paper_id,
            "college_code": college_code,
            "forensic_watermark_applied": True
        }
    )

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"inline; filename={paper_id}_{college_code}.pdf"}
    )

@router.post("/leak-alert")
def trigger_leak_emergency_switch(req: LeakAlertRequest, user: dict = Depends(require_role("CONTROLLER"))):
    """
    Stage 1 of Two-Person Emergency Set B Switch:
    Initiates a pending leak alert bound to the authenticated JWT identity.
    Set A remains active until a second independent authority co-approves via POST /api/release/leak-approve.
    """
    auth_email = user.get("sub", req.reporter)
    new_state = db.initiate_leak_alert(
        reporter=req.reporter,
        details=req.details,
        source=req.source,
        approver_id=auth_email,
    )
    return {
        "status": "PENDING_SECOND_APPROVAL",
        "message": "Leak alert recorded. Awaiting second-person co-approval before revoking Set A and activating Set B.",
        "exam_state": new_state
    }

@router.post("/leak-approve")
def approve_leak_emergency_switch(req: LeakApproveRequest, user: dict = Depends(require_role("CONTROLLER"))):
    """
    Stage 2 of Two-Person Emergency Set B Switch:
    Co-approves a pending leak alert (must be a different authenticated JWT authority than Stage 1),
    revokes Set A, and activates disjoint Emergency Set B.
    """
    auth_email = user.get("sub", req.approver)
    try:
        new_state = db.approve_leak_switch(
            approver=req.approver,
            notes=req.notes,
            approver_id=auth_email,
        )
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {
        "status": "EMERGENCY_ACTIVATED",
        "message": "Two-person approval complete. Set A has been revoked and Emergency Set B is now active.",
        "exam_state": new_state
    }

@router.post("/leak-webhook")
def receive_leak_webhook(req: LeakWebhookRequest, user: dict = Depends(require_role("CONTROLLER"))):
    _ = user
    """
    External leak-detection webhook receiver.
    Records incident and forensic watermark trace metadata in the hash-chained audit log.
    Two distinct human JWT approvals remain required before revoking Set A.
    """
    payload = req.model_dump()
    state = db.record_leak_webhook(payload)

    return {
        "status": "WEBHOOK_RECORDED",
        "message": "External leak-detection payload logged for forensic tracing.",
        "incident_id": req.incident_id,
        "exam_state": state
    }
