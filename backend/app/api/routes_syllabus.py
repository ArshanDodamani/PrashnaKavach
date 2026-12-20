from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import List, Dict, Optional
from app.core.auth import require_role
from app.db.data_store import db

router = APIRouter(prefix="/syllabus", tags=["Syllabus"])

class SyllabusVersionRequest(BaseModel):
    version: str
    modules: Optional[List[Dict]] = None
    actor: str = "EXAM_CONTROLLER"

class RevalidateRequest(BaseModel):
    actor: str = "EXAM_CONTROLLER"

@router.get("")
def get_syllabus(user: dict = Depends(require_role("CONTROLLER", "SETTER", "DEAN"))):
    _ = user
    return {
        "course_code": "22CS51",
        "course_title": "Software Project Management",
        "academic_year": "2026-27 (5th Semester)",
        "syllabus_version": db.syllabus_version,
        "needs_revalidation_count": len(db._revalidation_pending_ids),
        "modules": db.get_syllabus()
    }

@router.post("/version")
def update_syllabus_version(req: SyllabusVersionRequest, user: dict = Depends(require_role("CONTROLLER"))):
    _ = user
    """
    Updates the active syllabus version (and optionally module definitions),
    marking existing bank questions as needing re-validation.
    """
    return db.update_syllabus_version(version=req.version, modules=req.modules, actor=req.actor)

@router.post("/revalidate")
def revalidate_bank(req: RevalidateRequest = RevalidateRequest(), user: dict = Depends(require_role("CONTROLLER"))):
    _ = user
    """
    Re-validates all questions in the bank against the current syllabus version.
    """
    return db.revalidate_question_bank(actor=req.actor)
