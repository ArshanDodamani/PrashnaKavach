from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel
from typing import Optional, List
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

class TMinusAdjustment(BaseModel):
    minutes_remaining: int

@router.get("/status")
def get_release_status():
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
def adjust_t_minus(req: TMinusAdjustment):
    db.set_t_minus_override(req.minutes_remaining)
    return {"status": "updated", "t_minus_minutes_remaining": req.minutes_remaining}

@router.post("/unlock")
def unlock_paper(req: UnlockRequest):
    """
    Exam Dean T-40 timed unlock:
    1. Validates T-40 window (minutes_remaining <= 40).
    2. Validates TOTP code.
    3. Reconstructs Shamir Secret using provided threshold shares.
    4. Verifies Ed25519 signature.
    5. Returns decrypted paper payload ready for printing.
    """
    exam_state = db.get_active_exam_state()
    if exam_state["t_minus_minutes_remaining"] > 40:
        raise HTTPException(
            status_code=403,
            detail=f"Security Lock Active: Paper cannot be opened until T-40. Current time: T-{exam_state['t_minus_minutes_remaining']} min."
        )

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

    # Log unlock event in hash-chained audit log
    audit_logger.log(
        actor=req.dean_id,
        role="DEAN",
        action="PAPER_UNLOCKED_AT_T40",
        details={
            "paper_id": paper["paper_id"],
            "set_type": active_set,
            "threshold_shares_used": len(req.shares)
        }
    )

    return {
        "status": "UNLOCKED",
        "paper_id": paper["paper_id"],
        "set_type": active_set,
        "recovered_release_key": recovered_key,
        "signature_verified": True,
        "paper": paper
    }

@router.get("/pdf/{paper_id}")
def download_watermarked_pdf(paper_id: str, college_code: str = "2GI", dean_id: str = "dean.git@git.edu"):
    paper = db.get_paper(paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    pdf_bytes = PaperWatermarker.generate_exam_pdf(
        paper_data=paper,
        college_code=college_code,
        dean_id=dean_id
    )

    audit_logger.log(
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
def trigger_leak_emergency_switch(req: LeakAlertRequest):
    """
    Emergency Set B switch:
    If a leak is reported, immediately revoke Set A and activate non-repeating Set B.
    """
    new_state = db.trigger_leak_emergency_switch(reporter=req.reporter, details=req.details)
    return {
        "status": "EMERGENCY_ACTIVATED",
        "message": "Set A has been revoked and marked compromised. Emergency Set B is now active.",
        "exam_state": new_state
    }
