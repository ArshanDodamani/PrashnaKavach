"""Faculty Assignment, Temp-Password Invite, and Blind-Review Submission Routes (22CS51)."""

from __future__ import annotations

import json
import os
import secrets
import smtplib
import time
from email.message import EmailMessage
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.auth import generate_totp_secret, hash_password, require_role
from app.db.data_store import db
from app.db.models import FacultyAssignmentModel, PaperSubmissionModel, QuestionModel, SessionLocal, UserModel

router = APIRouter(prefix="/faculty", tags=["Faculty Assignments & Submissions"])


class InviteFacultyRequest(BaseModel):
    email: str
    name: Optional[str] = None
    course_code: str = "22CS51"
    course_title: str = "Software Project Management"


class SubmitPaperRequest(BaseModel):
    course_code: str = "22CS51"
    department: str = "CSE"
    scheme_year: int = 2022
    semester: int = 5
    filename: str = "scanned_paper.pdf"
    questions: List[Dict[str, Any]]


class ReviewActionRequest(BaseModel):
    notes: str = ""


def _try_send_smtp_email(to_email: str, subject: str, body: str) -> str:
    """Send real email when SMTP env vars are configured; otherwise return DEMO_PREVIEW_NO_SMTP."""
    host = os.getenv("SMTP_HOST", "").strip()
    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASS", "").strip()
    sender = os.getenv("SMTP_FROM", user or "noreply@vtu.ac.in").strip()

    if not host:
        return "DEMO_PREVIEW_NO_SMTP"

    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = sender
        msg["To"] = to_email
        msg.set_content(body)
        with smtplib.SMTP(host, port, timeout=8) as server:
            server.starttls()
            if user and password:
                server.login(user, password)
            server.send_message(msg)
        return "SENT_VIA_SMTP"
    except Exception:
        return "SMTP_FAILED_PREVIEW_SHOWN"


@router.get("/assignments")
def list_assignments(user: dict = Depends(require_role("CONTROLLER", "SETTER"))):
    """List faculty assignments for 22CS51. Setters only see their own assigned subject(s)."""
    role = user.get("role")
    email = user.get("sub", "")
    s = SessionLocal()
    try:
        q = s.query(FacultyAssignmentModel).order_by(FacultyAssignmentModel.blind_alias.asc())
        if role == "SETTER":
            q = q.filter(FacultyAssignmentModel.setter_email == email)
        rows = q.all()
        result = []
        for r in rows:
            u = s.query(UserModel).filter(UserModel.email == r.setter_email).first()
            result.append({
                "id": r.id,
                "setter_email": r.setter_email,
                "name": r.name,
                "blind_alias": r.blind_alias,
                "department": r.department,
                "scheme_year": r.scheme_year,
                "semester": r.semester,
                "course_code": r.course_code,
                "course_title": r.course_title,
                "status": r.status,
                "last_invited_at": r.last_invited_at or "",
                "must_reset_password": bool(u.must_reset_password) if u else False,
            })
        return {"assignments": result}
    finally:
        s.close()


@router.post("/invite")
def invite_faculty(req: InviteFacultyRequest, user: dict = Depends(require_role("CONTROLLER"))):
    """Generate a temporary password, force reset on first login, and send/preview invite email."""
    email = (req.email or "").strip().lower()
    if not email or "@" not in email:
        raise HTTPException(status_code=400, detail="Please enter a valid institutional email address.")

    temp_password = f"PK-{secrets.token_urlsafe(6)}"
    now_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ")
    course_code = (req.course_code or "22CS51").strip().upper()

    s = SessionLocal()
    try:
        existing_user = s.query(UserModel).filter(UserModel.email == email).first()
        display_name = (req.name or (existing_user.name if existing_user else email.split("@")[0].replace(".", " ").title())).strip()

        if existing_user:
            existing_user.password_hash = hash_password(temp_password)
            existing_user.must_reset_password = True
        else:
            s.add(UserModel(
                id=f"USR-{secrets.token_hex(3).upper()}",
                email=email,
                name=display_name,
                password_hash=hash_password(temp_password),
                role="SETTER",
                institution="KLS GIT Belagavi",
                college_code="",
                college_name="",
                totp_secret=generate_totp_secret(),
                must_reset_password=True,
            ))

        assignment = s.query(FacultyAssignmentModel).filter(
            FacultyAssignmentModel.setter_email == email,
            FacultyAssignmentModel.course_code == course_code,
        ).first()
        if assignment:
            assignment.status = "INVITED"
            assignment.last_invited_at = now_iso
            blind_alias = assignment.blind_alias
        else:
            count = s.query(FacultyAssignmentModel).filter(FacultyAssignmentModel.course_code == course_code).count()
            blind_alias = f"Author #{count + 1}"
            s.add(FacultyAssignmentModel(
                id=f"ASN-{course_code}-{count + 1:02d}",
                setter_email=email,
                name=display_name,
                blind_alias=blind_alias,
                department="CSE",
                scheme_year=2022,
                semester=5,
                course_code=course_code,
                course_title=req.course_title,
                status="INVITED",
                last_invited_at=now_iso,
            ))
        s.commit()
    finally:
        s.close()

    subject = f"VTU PrashnaKavach Setter Invite — {course_code}"
    body = (
        f"Dear {display_name},\n\n"
        f"You have been assigned to submit a question paper for {course_code} ({req.course_title}).\n\n"
        f"Login Email: {email}\n"
        f"Temporary Password: {temp_password}\n\n"
        f"Note: You will be required to reset this temporary password on your first login.\n"
        f"Only your assigned subject ({course_code}) will appear in your dashboard.\n"
    )
    delivery_mode = _try_send_smtp_email(email, subject, body)

    db.log_audit(
        actor=user.get("sub", "controller@vtu.ac.in"),
        role="CONTROLLER",
        action="FACULTY_INVITE_GENERATED",
        details={"email": email, "course_code": course_code, "blind_alias": blind_alias, "delivery_mode": delivery_mode},
    )

    return {
        "status": "INVITED",
        "delivery_mode": delivery_mode,
        "email_preview": {
            "to": email,
            "name": display_name,
            "subject": subject,
            "temp_password": temp_password,
            "course_code": course_code,
            "blind_alias": blind_alias,
            "body": body,
        },
    }


@router.post("/submissions")
def submit_faculty_paper(req: SubmitPaperRequest, user: dict = Depends(require_role("SETTER", "CONTROLLER"))):
    """Faculty submits OCR-extracted questions bound to their verified JWT email."""
    if not req.questions:
        raise HTTPException(status_code=400, detail="Cannot submit an empty question list.")

    setter_email = user.get("sub", "")
    setter_name = user.get("name", setter_email)
    course_code = (req.course_code or "22CS51").strip().upper()
    sub_id = f"SUB-{course_code}-{secrets.token_hex(3).upper()}"
    now_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ")

    s = SessionLocal()
    try:
        assignment = s.query(FacultyAssignmentModel).filter(
            FacultyAssignmentModel.setter_email == setter_email,
            FacultyAssignmentModel.course_code == course_code,
        ).first()
        blind_alias = assignment.blind_alias if assignment else "Author #X"
        if assignment:
            assignment.status = "SUBMITTED"

        # Bind every question's setter_id to the verified JWT email
        bound_questions = []
        for q in req.questions:
            qc = dict(q)
            qc["setter_id"] = setter_email
            qc["course_code"] = course_code
            qc["department"] = req.department
            qc["scheme_year"] = req.scheme_year
            qc["semester"] = req.semester
            bound_questions.append(qc)

        s.add(PaperSubmissionModel(
            submission_id=sub_id,
            setter_email=setter_email,
            setter_name=setter_name,
            blind_alias=blind_alias,
            department=req.department,
            scheme_year=req.scheme_year,
            semester=req.semester,
            course_code=course_code,
            filename=req.filename or "scanned_paper.pdf",
            questions_json=json.dumps(bound_questions),
            question_count=len(bound_questions),
            status="PENDING_REVIEW",
            submitted_at=now_iso,
        ))
        s.commit()
    finally:
        s.close()

    db.log_audit(
        actor=setter_email,
        role=user.get("role", "SETTER"),
        action="FACULTY_PAPER_SUBMITTED",
        details={"submission_id": sub_id, "course_code": course_code, "question_count": len(req.questions), "blind_alias": blind_alias},
    )

    return {
        "status": "PENDING_REVIEW",
        "submission_id": sub_id,
        "blind_alias": blind_alias,
        "question_count": len(req.questions),
        "message": f"Submitted {len(req.questions)} question(s) to VTU Exam Controller for review.",
    }


@router.get("/submissions")
def list_submissions(blind: bool = True, user: dict = Depends(require_role("CONTROLLER", "SETTER"))):
    """List faculty paper submissions. Supports blind=true to hide identity during review."""
    role = user.get("role")
    email = user.get("sub", "")
    s = SessionLocal()
    try:
        q = s.query(PaperSubmissionModel).order_by(PaperSubmissionModel.submitted_at.desc())
        if role == "SETTER":
            q = q.filter(PaperSubmissionModel.setter_email == email)
            blind = False  # Setters always see their own submission
        rows = q.all()
        items = []
        for r in rows:
            hide_identity = bool(blind and role == "CONTROLLER")
            items.append({
                "submission_id": r.submission_id,
                "author_label": r.blind_alias if hide_identity else r.setter_name,
                "author_email": "hidden (blind review)" if hide_identity else r.setter_email,
                "blind_alias": r.blind_alias,
                "is_blinded": hide_identity,
                "department": r.department,
                "scheme_year": r.scheme_year,
                "semester": r.semester,
                "course_code": r.course_code,
                "filename": r.filename,
                "question_count": r.question_count,
                "questions": json.loads(r.questions_json) if r.questions_json else [],
                "status": r.status,
                "review_notes": r.review_notes or "",
                "submitted_at": r.submitted_at,
                "reviewed_at": r.reviewed_at or "",
            })
        return {"submissions": items}
    finally:
        s.close()


@router.post("/submissions/{submission_id}/approve")
def approve_submission(
    submission_id: str,
    req: ReviewActionRequest,
    user: dict = Depends(require_role("CONTROLLER")),
):
    """Approve a faculty submission and ingest every question encrypted with AES-256-GCM."""
    s = SessionLocal()
    try:
        sub = s.query(PaperSubmissionModel).filter(PaperSubmissionModel.submission_id == submission_id).first()
        if not sub:
            raise HTTPException(status_code=404, detail="Submission not found")
        if sub.status == "APPROVED":
            raise HTTPException(status_code=400, detail="Submission already approved and ingested.")
        raw_questions = json.loads(sub.questions_json) if sub.questions_json else []
        setter_email = sub.setter_email
        course_code = sub.course_code
        dept = sub.department
        scheme = sub.scheme_year
        sem = sub.semester
        blind_alias = sub.blind_alias
    finally:
        s.close()

    saved_count = 0
    failed_count = 0
    results = []
    for idx, q in enumerate(raw_questions):
        try:
            payload = {
                "text": str(q.get("text", "")).strip(),
                "module_no": int(q.get("module_no") or 1),
                "marks": int(q.get("marks") or 6),
                "co": str(q.get("co") or "CO1").upper(),
                "bloom": str(q.get("bloom") or "L2").upper(),
                "setter_id": setter_email,  # ALWAYS real verified identity in DB!
                "po_tags": q.get("po_tags") or [],
                "department": dept,
                "scheme_year": scheme,
                "semester": sem,
                "course_code": course_code,
            }
            saved = db.add_question(payload)
            saved_count += 1
            results.append({
                "index": idx,
                "status": "saved",
                "question_id": saved.get("id"),
                "concept_cluster_id": saved.get("concept_cluster_id", ""),
                "difficulty_label": saved.get("difficulty_label", "MEDIUM"),
            })
        except Exception as exc:
            failed_count += 1
            results.append({"index": idx, "status": "failed", "question_id": None, "error": str(exc)})

    now_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ")
    s = SessionLocal()
    try:
        sub = s.query(PaperSubmissionModel).filter(PaperSubmissionModel.submission_id == submission_id).first()
        if sub:
            sub.status = "APPROVED"
            sub.review_notes = req.notes or "Approved & ingested to encrypted DB."
            sub.reviewed_at = now_iso
            sub.reviewed_by = user.get("sub", "controller@vtu.ac.in")
        assignment = s.query(FacultyAssignmentModel).filter(
            FacultyAssignmentModel.setter_email == setter_email,
            FacultyAssignmentModel.course_code == course_code,
        ).first()
        if assignment:
            assignment.status = "APPROVED"
        s.commit()
    finally:
        s.close()

    db.log_audit(
        actor=user.get("sub", "controller@vtu.ac.in"),
        role="CONTROLLER",
        action="SUBMISSION_APPROVED_AND_INGESTED",
        details={
            "submission_id": submission_id,
            "blind_alias": blind_alias,
            "saved_count": saved_count,
            "failed_count": failed_count,
            "course_code": course_code,
        },
    )

    return {
        "status": "APPROVED",
        "submission_id": submission_id,
        "saved_count": saved_count,
        "failed_count": failed_count,
        "results": results,
    }


@router.post("/submissions/{submission_id}/reject")
def reject_submission(
    submission_id: str,
    req: ReviewActionRequest,
    user: dict = Depends(require_role("CONTROLLER")),
):
    s = SessionLocal()
    try:
        sub = s.query(PaperSubmissionModel).filter(PaperSubmissionModel.submission_id == submission_id).first()
        if not sub:
            raise HTTPException(status_code=404, detail="Submission not found")
        sub.status = "REJECTED"
        sub.review_notes = req.notes or "Returned for revision."
        sub.reviewed_at = time.strftime("%Y-%m-%dT%H:%M:%SZ")
        sub.reviewed_by = user.get("sub", "controller@vtu.ac.in")
        s.commit()
    finally:
        s.close()
    return {"status": "REJECTED", "submission_id": submission_id}
