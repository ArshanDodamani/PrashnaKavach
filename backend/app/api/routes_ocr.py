"""Controller-only OCR ingestion proxy and batch confirmation routes."""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

import httpx
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel

from app.core.auth import require_role
from app.db.data_store import COURSE_OFFERINGS, db
from app.db.models import QuestionModel, SessionLocal
from app.nlp.subject_detector import check_question_syllabus_match, detect_subject_from_ocr

router = APIRouter(prefix="/questions/ocr", tags=["OCR Question Ingestion"])

ALLOWED_MARKS = {2, 6, 8, 10, 12, 16, 20}
ALLOWED_MODULES = {1, 2, 3, 4, 5}
ALLOWED_COS = {"CO1", "CO2", "CO3", "CO4", "CO5"}
ALLOWED_BLOOMS = {"L1", "L2", "L3", "L4", "L5", "L6"}


def _get_ocr_url() -> str:
    return os.getenv("OCR_SERVICE_URL", "http://127.0.0.1:8090").rstrip("/")


def _get_ocr_secret() -> str:
    return os.getenv("OCR_SERVICE_SECRET", "").strip()


def _get_ocr_timeout() -> float:
    return float(os.getenv("OCR_REQUEST_TIMEOUT_S", "120"))


def _get_max_file_mb() -> int:
    return max(1, int(os.getenv("OCR_MAX_FILE_MB", "20")))


class OcrConfirmRequest(BaseModel):
    questions: List[Dict[str, Any]]
    allow_mismatch: bool = False

class OcrSubjectCheckRequest(BaseModel):
    course_code: str
    questions: List[str]


def _validate_confirm_row(raw: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError("Row must be a JSON object.")

    text = raw.get("text")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Missing or empty 'text'.")

    module_no = raw.get("module_no")
    if isinstance(module_no, bool) or not isinstance(module_no, int) or module_no not in ALLOWED_MODULES:
        raise ValueError("Invalid or missing 'module_no' (must be integer 1..5).")

    marks = raw.get("marks")
    if isinstance(marks, bool) or not isinstance(marks, int) or marks not in ALLOWED_MARKS:
        raise ValueError(f"Invalid or missing 'marks' (must be one of {sorted(ALLOWED_MARKS)}).")

    co = raw.get("co")
    if not isinstance(co, str) or co.strip().upper() not in ALLOWED_COS:
        raise ValueError("Invalid or missing 'co' (must be CO1..CO5).")

    bloom = raw.get("bloom")
    if not isinstance(bloom, str) or bloom.strip().upper() not in ALLOWED_BLOOMS:
        raise ValueError("Invalid or missing 'bloom' (must be L1..L6).")

    setter_id = raw.get("setter_id")
    if not isinstance(setter_id, str) or not setter_id.strip():
        raise ValueError("Missing or empty 'setter_id'.")

    po_tags = raw.get("po_tags", [])
    if po_tags is None:
        po_tags = []
    if not isinstance(po_tags, list):
        raise ValueError("'po_tags' must be a list of strings.")

    department = str(raw.get("department") or "CSE").strip().upper()
    scheme_year = int(raw.get("scheme_year") or 2022)
    semester = int(raw.get("semester") or 5)
    course_code = str(raw.get("course_code") or "22CS51").strip().upper()

    return {
        "text": text.strip(),
        "module_no": module_no,
        "marks": marks,
        "co": co.strip().upper(),
        "bloom": bloom.strip().upper(),
        "setter_id": setter_id.strip(),
        "po_tags": [str(tag).strip() for tag in po_tags if str(tag).strip()],
        "department": department,
        "scheme_year": scheme_year,
        "semester": semester,
        "course_code": course_code,
    }


@router.get("/health")
def ocr_health(user: dict = Depends(require_role("SETTER", "CONTROLLER"))):
    """Check whether the local Python 3.11 OCR sidecar is reachable."""
    _ = user
    ocr_url = _get_ocr_url()
    try:
        resp = httpx.get(f"{ocr_url}/health", timeout=3.0)
        if resp.status_code == 200:
            payload = resp.json()
            payload.setdefault("status", "ok")
            payload["url"] = ocr_url
            return payload
        return {
            "status": "offline",
            "url": ocr_url,
            "detail": f"OCR sidecar returned HTTP {resp.status_code}",
        }
    except httpx.RequestError:
        return {
            "status": "offline",
            "url": ocr_url,
            "detail": "OCR sidecar is not running on port 8090",
        }


@router.post("/extract")
async def ocr_extract(
    file: UploadFile = File(...),
    default_setter_id: Optional[str] = Form(None),
    use_vl: bool = Form(False),
    user: dict = Depends(require_role("SETTER", "CONTROLLER")),
):
    """Forward scanned exam paper bytes in memory to the local OCR sidecar (no DB writes)."""
    _ = user
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")

    max_mb = _get_max_file_mb()
    if len(raw_bytes) > max_mb * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {max_mb} MB.",
        )

    ocr_url = _get_ocr_url()
    secret = _get_ocr_secret()
    headers = {"X-OCR-Secret": secret} if secret else {}
    form_data: Dict[str, str] = {"use_vl": "true" if use_vl else "false"}
    if default_setter_id and default_setter_id.strip():
        form_data["default_setter_id"] = default_setter_id.strip()

    try:
        resp = httpx.post(
            f"{ocr_url}/extract",
            files={"file": (file.filename or "upload.bin", raw_bytes, file.content_type or "application/octet-stream")},
            data=form_data,
            headers=headers,
            timeout=_get_ocr_timeout(),
        )
    except httpx.TimeoutException as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="OCR sidecar timed out while processing the document.",
        ) from exc
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"OCR sidecar is unavailable at {ocr_url}. Start ocr_service on port 8090.",
        ) from exc

    if resp.status_code != 200:
        detail = None
        try:
            detail = resp.json().get("detail")
        except Exception:
            detail = resp.text
        raise HTTPException(status_code=resp.status_code, detail=detail or "OCR extraction failed.")

    payload = resp.json()
    drafts = payload.get("draft_questions", [])
    detection = detect_subject_from_ocr(
        filename=file.filename or "",
        draft_questions=drafts,
        offerings=COURSE_OFFERINGS,
    )
    detected_code = (detection.get("detected") or {}).get("course_code")
    if detected_code:
        for dq in drafts:
            dq["syllabus_check"] = check_question_syllabus_match(
                text=str(dq.get("text", "")),
                target_course_code=detected_code,
                offerings=COURSE_OFFERINGS,
            )
    payload["detected_subject"] = detection
    return payload

@router.post("/check-subject")
def ocr_check_subject(
    req: OcrSubjectCheckRequest,
    user: dict = Depends(require_role("SETTER", "CONTROLLER")),
):
    """Re-check extracted questions against a manually chosen target course code."""
    _ = user
    checks = [
        check_question_syllabus_match(
            text=txt,
            target_course_code=req.course_code,
            offerings=COURSE_OFFERINGS,
        )
        for txt in req.questions
    ]
    mismatch_count = sum(1 for c in checks if c["status"] == "MISMATCH")
    return {
        "course_code": req.course_code.strip().upper(),
        "mismatch_count": mismatch_count,
        "checks": checks,
    }


@router.post("/confirm")
def ocr_confirm(
    req: OcrConfirmRequest,
    user: dict = Depends(require_role("SETTER", "CONTROLLER")),
):
    """Validate and save Controller-approved OCR questions row-by-row via db.add_question()."""
    _ = user
    results: List[Dict[str, Any]] = []
    saved_count = 0
    failed_count = 0
    quarantined_count = 0

    for idx, raw_row in enumerate(req.questions):
        try:
            cleaned = _validate_confirm_row(raw_row)

            # Hard anti-mixup guardrail: quarantine cross-subject contaminated questions
            if not req.allow_mismatch:
                syl_check = check_question_syllabus_match(
                    text=cleaned["text"],
                    target_course_code=cleaned["course_code"],
                    offerings=COURSE_OFFERINGS,
                )
                if syl_check["status"] == "MISMATCH":
                    quarantined_count += 1
                    results.append(
                        {
                            "index": idx,
                            "status": "quarantined",
                            "question_id": None,
                            "cleaned_text": cleaned["text"],
                            "syllabus_check": syl_check,
                            "error": f"Quarantined (cross-subject mismatch): {syl_check['reason']}",
                        }
                    )
                    continue

            saved = db.add_question(cleaned)
            saved_count += 1
            qid = saved.get("id")
            encrypted_preview: Optional[Dict[str, str]] = None
            if qid:
                s = SessionLocal()
                try:
                    qm = s.query(QuestionModel).filter(QuestionModel.id == qid).first()
                    if qm:
                        ct = qm.encrypted_ciphertext or ""
                        dk = qm.encrypted_wrapped_dek or ""
                        nc = qm.encrypted_nonce or ""
                        encrypted_preview = {
                            "algorithm": "AES-256-GCM (DEK/KEK)",
                            "ciphertext_preview": (ct[:40] + "…") if len(ct) > 40 else ct,
                            "nonce_preview": (nc[:16] + "…") if len(nc) > 16 else nc,
                            "wrapped_dek_preview": (dk[:24] + "…") if len(dk) > 24 else dk,
                        }
                finally:
                    s.close()
            results.append(
                {
                    "index": idx,
                    "status": "saved",
                    "question_id": qid,
                    "cleaned_text": saved.get("text", cleaned["text"]),
                    "is_duplicate_cluster": saved.get("is_duplicate_cluster", False),
                    "concept_cluster_id": saved.get("concept_cluster_id", ""),
                    "raw_difficulty": saved.get("raw_difficulty"),
                    "calibrated_difficulty": saved.get("calibrated_difficulty"),
                    "z_score": saved.get("z_score"),
                    "difficulty_label": saved.get("difficulty_label", "MEDIUM"),
                    "encrypted_preview": encrypted_preview,
                    "error": None,
                }
            )
        except Exception as exc:
            failed_count += 1
            results.append(
                {
                    "index": idx,
                    "status": "failed",
                    "question_id": None,
                    "error": str(exc),
                }
            )

    return {
        "saved_count": saved_count,
        "quarantined_count": quarantined_count,
        "failed_count": failed_count,
        "results": results,
    }
