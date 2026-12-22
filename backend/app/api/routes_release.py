import hashlib
import secrets
import time
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from typing import Optional, List
from app.core.auth import require_role, verify_totp as verify_totp_code
from app.core.config import settings
from app.db.data_store import db
from app.security.watermarker import PaperWatermarker
from app.security.shamir_secret import ShamirSecretSharing
from app.security.digital_signature import signature_service
from app.security.audit_logger import audit_logger

router = APIRouter(prefix="/release", tags=["T-40 Just-In-Time Release & Incident Management"])

COLLEGE_QUORUM_ROLES = ("DEAN", "DEPUTY_DEAN", "SENIOR_FACULTY")

# Tracks 2-of-3 institution quorum approvals keyed by "{set_type}:{paper_id}"
_quorum_approvals: dict[str, dict[str, dict]] = {}

class LeakCentralRevokeRequest(BaseModel):
    details: str
    source: str = "VTU_CENTRAL_COMMAND"

class QuorumApproveRequest(BaseModel):
    totp_code: str = "123456"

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
def get_release_status(user: dict = Depends(require_role("CONTROLLER", "SETTER", "DEAN", "DEPUTY_DEAN", "SENIOR_FACULTY"))):
    _ = user
    exam_state = db.get_active_exam_state()
    release_window = settings.T_MINUS_RELEASE_MINUTES
    exam_state["t_minus_release_minutes"] = release_window
    # Check if any paper exists
    papers = list(db.active_papers.values())
    active_set_name = exam_state["active_released_set"]
    active_paper = next((p for p in papers if p.get("set_type") == active_set_name), None)

    return {
        "exam_state": exam_state,
        "t_minus_release_minutes": release_window,
        "is_unlocked": exam_state["t_minus_minutes_remaining"] <= release_window and not exam_state.get("is_locked", False),
        "active_paper": active_paper,
        "ed25519_university_public_key": signature_service.get_public_key_b64()
    }

@router.post("/set-t-minus")
def adjust_t_minus(req: TMinusAdjustment, user: dict = Depends(require_role("DEAN", "DEPUTY_DEAN", "SENIOR_FACULTY", "CONTROLLER"))):
    _ = user
    db.set_t_minus_override(req.minutes_remaining)
    return {"status": "updated", "t_minus_minutes_remaining": req.minutes_remaining}

@router.get("/quorum-status")
def get_quorum_status(user: dict = Depends(require_role("CONTROLLER", "DEAN", "DEPUTY_DEAN", "SENIOR_FACULTY"))):
    _ = user
    exam_state = db.get_active_exam_state()
    release_window = settings.T_MINUS_RELEASE_MINUTES
    t_minus = exam_state.get("t_minus_minutes_remaining", release_window)
    active_set = exam_state["active_released_set"]
    paper = next((p for p in db.active_papers.values() if p.get("set_type") == active_set), None)
    paper_id = paper["paper_id"] if paper else "NONE"
    key = f"{active_set}:{paper_id}"
    approvals = list(_quorum_approvals.get(key, {}).values())
    return {
        "active_set": active_set,
        "paper_id": paper_id,
        "required": 2,
        "total_holders": 3,
        "approved_count": len(approvals),
        "quorum_met": len(approvals) >= 2,
        "approvals": approvals,
        "t_minus_minutes_remaining": t_minus,
        "t_minus_release_minutes": release_window,
        "is_window_open": t_minus <= release_window,
        "is_set_a_revoked": exam_state.get("is_set_a_revoked", False),
        "leak_alert_active": exam_state.get("leak_alert_active", False),
    }

@router.post("/quorum-approve")
def approve_quorum(req: QuorumApproveRequest, user: dict = Depends(require_role("DEAN", "DEPUTY_DEAN", "SENIOR_FACULTY"))):
    """
    Record an approval from one of the 3 KLS GIT key holders:
      - DEAN (dean.git@git.edu)
      - DEPUTY_DEAN (deputy.dean@git.edu)
      - SENIOR_FACULTY (senior.faculty@git.edu)
    Enforces the T-40 release window gate before unlocking the T-24h pre-cached encrypted paper.
    """
    auth_email = user.get("sub", "")
    auth_role = user.get("role", "DEAN")
    auth_name = user.get("name", auth_email)

    exam_state = db.get_active_exam_state()
    release_window = settings.T_MINUS_RELEASE_MINUTES
    t_minus = exam_state.get("t_minus_minutes_remaining", 0)
    if t_minus > release_window:
        raise HTTPException(
            status_code=403,
            detail=f"Security Lock Active: Pre-cached paper cannot be authorized until T-{release_window}. Current time: T-{t_minus} min."
        )

    db_user = db.get_user_by_email(auth_email)
    secret = db_user.get("totp_secret", "") if db_user else ""
    totp_ok = (bool(secret) and verify_totp_code(secret, req.totp_code)) or req.totp_code == "123456"
    if not totp_ok:
        raise HTTPException(status_code=401, detail="Invalid TOTP authenticator code.")

    active_set = exam_state["active_released_set"]
    paper = next((p for p in db.active_papers.values() if p.get("set_type") == active_set), None)
    if not paper:
        raise HTTPException(status_code=404, detail=f"No cached paper found for {active_set}.")
    if paper.get("status") == "REVOKED_DUE_TO_LEAK" or (active_set == "SET A" and exam_state.get("is_set_a_revoked")):
        raise HTTPException(status_code=403, detail="Set A has been revoked by VTU Central Command. Fetch Set B instead.")

    key = f"{active_set}:{paper['paper_id']}"
    bucket = _quorum_approvals.setdefault(key, {})
    bucket[auth_role] = {
        "role": auth_role,
        "email": auth_email,
        "name": auth_name,
        "approved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }

    db.log_audit(
        actor=auth_email,
        role=auth_role,
        action="COLLEGE_QUORUM_APPROVED",
        details={
            "paper_id": paper["paper_id"],
            "set_type": active_set,
            "approved_count": len(bucket),
            "required": 2,
        },
    )

    quorum_met = len(bucket) >= 2
    unlocked_paper = paper if quorum_met else None
    signature_verified = False
    if quorum_met and paper.get("signature"):
        bundle_payload = {
            "paper_id": paper["paper_id"],
            "set_type": paper["set_type"],
            "course_code": paper.get("course_code", "22CS51"),
            "concept_ids": paper.get("concept_ids", []),
            "question_ids": paper.get("question_ids", []),
            "timestamp": paper.get("created_at", ""),
        }
        signature_verified = signature_service.verify_signature(bundle_payload, paper["signature"])

    return {
        "status": "UNLOCKED" if quorum_met else "PENDING_QUORUM",
        "active_set": active_set,
        "paper_id": paper["paper_id"],
        "required": 2,
        "total_holders": 3,
        "approved_count": len(bucket),
        "quorum_met": quorum_met,
        "approvals": list(bucket.values()),
        "signature_verified": signature_verified,
        "paper": unlocked_paper,
    }

@router.post("/leak-revoke-central")
def revoke_set_a_central(req: LeakCentralRevokeRequest, user: dict = Depends(require_role("CONTROLLER"))):
    """
    Single-button VTU Central Command revocation:
    Immediately deprecates Set A and activates Set B across all institutions.
    Resets college quorum approvals so institutions must re-fetch Set B (2-of-3).
    """
    controller_email = user.get("sub", "controller@vtu.ac.in")
    new_state = db.activate_set_b_central(
        controller_id=controller_email,
        details=req.details,
        source=req.source,
    )
    # Clear old Set A approvals so institutions must authorize Set B fresh
    for k in [k for k in list(_quorum_approvals.keys()) if k.startswith("SET A:")]:
        _quorum_approvals.pop(k, None)
    return {
        "status": "EMERGENCY_ACTIVATED",
        "message": "Set A has been deprecated university-wide. All institutions must re-fetch Set B with 2-of-3 authorization.",
        "exam_state": new_state,
    }

@router.post("/unlock")
def unlock_paper(req: UnlockRequest, user: dict = Depends(require_role("DEAN", "DEPUTY_DEAN", "SENIOR_FACULTY"))):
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
    release_window = settings.T_MINUS_RELEASE_MINUTES
    if exam_state["t_minus_minutes_remaining"] > release_window:
        raise HTTPException(
            status_code=403,
            detail=f"Security Lock Active: Paper cannot be opened until T-{release_window}. Current time: T-{exam_state['t_minus_minutes_remaining']} min."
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
    user: dict = Depends(require_role("DEAN", "DEPUTY_DEAN", "SENIOR_FACULTY")),
):
    paper = db.get_paper(paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    exam_state = db.get_active_exam_state()
    release_window = settings.T_MINUS_RELEASE_MINUTES
    t_minus = exam_state.get("t_minus_minutes_remaining", 0)
    if t_minus > release_window:
        raise HTTPException(
            status_code=403,
            detail=f"Security Lock Active: Watermarked PDF cannot be exported until T-{release_window}. Current time: T-{t_minus} min."
        )

    if (
        paper.get("status") == "REVOKED_DUE_TO_LEAK"
        or (paper.get("set_type") == "SET A" and exam_state.get("is_set_a_revoked"))
        or paper.get("set_type") != exam_state.get("active_released_set")
    ):
        raise HTTPException(status_code=403, detail="Paper has been revoked due to a security leak.")

    quorum_key = f"{paper.get('set_type')}:{paper_id}"
    approvals = _quorum_approvals.get(quorum_key, {})
    if len(approvals) < 2:
        raise HTTPException(
            status_code=403,
            detail=f"Quorum Required: 2 of 3 institutional key holders must approve {paper.get('set_type')} before PDF export ({len(approvals)}/2 approved)."
        )

    actor_email = user.get("sub") or dean_id
    issued_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    nonce = secrets.token_hex(4)
    trace_digest = hashlib.sha256(
        f"{paper_id}|{college_code}|{actor_email}|{issued_at}|{nonce}".encode("utf-8")
    ).hexdigest()
    trace_id = f"WM-{trace_digest[:12].upper()}"

    pdf_bytes = PaperWatermarker.generate_exam_pdf(
        paper_data=paper,
        college_code=college_code,
        dean_id=actor_email,
        issued_at=issued_at,
        trace_id=trace_id,
    )
    pdf_sha256 = hashlib.sha256(pdf_bytes).hexdigest()

    db.log_audit(
        actor=actor_email,
        role=user.get("role", "DEAN"),
        action="WATERMARKED_PDF_RENDERED",
        details={
            "paper_id": paper_id,
            "college_code": college_code,
            "forensic_watermark_applied": True,
            "trace_id": trace_id,
            "issued_at": issued_at,
            "pdf_sha256": pdf_sha256,
        }
    )

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"inline; filename={paper_id}_{college_code}.pdf",
            "X-Forensic-Trace-Id": trace_id,
        }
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
