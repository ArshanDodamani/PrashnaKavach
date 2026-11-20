from fastapi import APIRouter
from app.db.data_store import db

router = APIRouter(prefix="/syllabus", tags=["Syllabus"])

@router.get("")
def get_syllabus():
    return {
        "course_code": "21CS51",
        "course_title": "Software Project Management",
        "academic_year": "2026-27 (5th Semester)",
        "modules": db.get_syllabus()
    }
