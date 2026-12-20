from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List
from app.core.auth import require_role
from app.db.data_store import db
from app.nlp.quality_gate import quality_gate
from app.nlp.dedup_engine import dedup_engine
from app.nlp.difficulty_calibrator import difficulty_calibrator

router = APIRouter(prefix="/questions", tags=["Questions & Quality Gate"])

class ValidationRequest(BaseModel):
    text: str
    module_no: int
    marks: int = 8
    setter_id: str = "SETTER_SHARMA"
    co: Optional[str] = None
    po_tags: Optional[List[str]] = None
    department: str = "CSE"
    scheme_year: int = 2022
    semester: int = 5
    course_code: str = "22CS51"

class IngestQuestionRequest(BaseModel):
    text: str
    module_no: int
    marks: int
    co: str
    bloom: str
    setter_id: str
    po_tags: List[str] = []
    department: str = "CSE"
    scheme_year: int = 2022
    semester: int = 5
    course_code: str = "22CS51"

@router.get("")
def get_questions(
    decrypt: bool = Query(True, description="Toggle between decrypted plaintext and raw encrypted ciphertext"),
    department: Optional[str] = Query(None),
    scheme_year: Optional[int] = Query(None),
    semester: Optional[int] = Query(None),
    course_code: Optional[str] = Query(None),
    user: dict = Depends(require_role("CONTROLLER", "SETTER")),
):
    _ = user
    questions = db.get_questions(
        decrypt_for_display=decrypt,
        department=department,
        scheme_year=scheme_year,
        semester=semester,
        course_code=course_code,
    )
    return {
        "total": len(questions),
        "is_decrypted_view": decrypt,
        "questions": questions
    }

@router.post("/validate")
def validate_question(req: ValidationRequest, user: dict = Depends(require_role("SETTER", "CONTROLLER"))):
    _ = user
    """
    Runs Member 1's NLP Quality Gate:
    1. Spelling and grammar check
    2. Syllabus topic verification
    3. Bloom's cognitive taxonomy classification
    4. Semantic Paraphrase Deduplication check against the bank
    """
    raw_bank = db.get_questions(
        decrypt_for_display=True,
        department=req.department,
        scheme_year=req.scheme_year,
        semester=req.semester,
        course_code=req.course_code,
    )
    
    # 1. Quality gate & Bloom / CO / PO (Stage 02 Quality_gate + Stage 03 Dedup)
    qg_result = quality_gate.run_full_quality_check(
        text=req.text,
        module_no=req.module_no,
        syllabus_modules=db.get_syllabus(),
        co=req.co,
        po_tags=req.po_tags,
        existing_bank=raw_bank,
        duplicate_checker=dedup_engine.check_new_question_duplicates,
    )

    # 2. Semantic Duplicate Check
    dedup_result = dedup_engine.check_new_question_duplicates(
        new_question=req.text,
        module_no=req.module_no,
        existing_bank=raw_bank
    )

    # 3. Difficulty estimation & per-setter calibration
    bloom_raw = qg_result.get("bloom")
    bloom_details = qg_result.get("bloom_details", {}) if isinstance(bloom_raw, str) else (bloom_raw or {})
    bloom_level = bloom_details.get("bloom_level", bloom_raw if isinstance(bloom_raw, str) else "L2")

    expected_co = f"CO{req.module_no}"
    co_consistent = (not req.co) or (req.co.strip().upper() == expected_co)

    qg_response = dict(qg_result)
    qg_response["bloom"] = bloom_details
    if not co_consistent:
        mismatch_msg = f"Course Outcome {req.co} does not match Module {req.module_no} (expected {expected_co} per 21CS51 syllabus)."
        qg_response["warnings"] = list(qg_response.get("warnings", [])) + [mismatch_msg]
        syl = dict(qg_response.get("syllabus", {}))
        syl["co_consistent"] = False
        syl["reason"] = syl.get("reason") or mismatch_msg
        qg_response["syllabus"] = syl
        qg_response["passed"] = False

    calibration_summary = difficulty_calibrator.calibrate_single_question(
        text=req.text,
        bloom_level=bloom_level,
        marks=req.marks,
        setter_id=req.setter_id,
        existing_bank=raw_bank
    )

    # 4. Synthesize dedup details
    has_dup = dedup_result.get("has_duplicate", False)
    max_sim = dedup_result.get("max_similarity", 0.0)
    matches = dedup_result.get("matches", [])
    concept_id = matches[0]["concept_cluster_id"] if matches else "CONCEPT-NEW"

    dedup_summary = {
        "is_duplicate": has_dup,
        "has_duplicate": has_dup,
        "max_similarity": max_sim,
        "concept_cluster_id": concept_id,
        "cluster_size": len(matches) + 1,
        "matches": matches
    }

    return {
        "quality_gate": qg_response,
        "dedup_analysis": dedup_result,
        "dedup": dedup_summary,
        "calibration": calibration_summary,
        "can_ingest": bool(qg_response["passed"] and co_consistent and max_sim <= 0.88)
    }

@router.post("/ingest")
def ingest_question(req: IngestQuestionRequest, user: dict = Depends(require_role("SETTER", "CONTROLLER"))):
    _ = user
    new_q = db.add_question(req.model_dump())
    return {
        "status": "success",
        "message": f"Question {new_q['id']} sealed with AES-256-GCM and stored.",
        "question": new_q
    }
