"""Pydantic schemas for Stage 04 Fair Assembly & Institution Checker Mode."""

from typing import Dict, List, Optional
from pydantic import BaseModel


class QuestionItem(BaseModel):
    id: str
    text: str
    module_no: int
    marks: int
    co: str
    bloom: str  # L1 to L6
    setter_id: str
    concept_cluster_id: str
    calibrated_difficulty: float = 3.0
    difficulty_label: str = "MEDIUM"
    in_past_5_years: bool = False
    past_years_appeared: List[int] = []


class PaperSection(BaseModel):
    title: str
    section_code: str  # PART_A, PART_B, PART_C
    instructions: str
    total_marks: int
    questions: List[Dict]


class GeneratedPaper(BaseModel):
    paper_id: str
    version: int = 1
    course_title: str = "Software Project Management"
    course_code: str = "21CS51"
    set_type: str  # "SET A" or "SET B"
    max_marks: int = 100
    academic_year: str = "2026-27 (5th Semester)"
    status: str = "ASSEMBLED"
    sections: List[PaperSection]
    concept_ids: List[str]
    question_ids: List[str]
    historical_reuse_count: int
    historical_reuse_ratio: float
    bloom_distribution: Dict[str, int]
    co_distribution: Dict[str, int]
    created_at: str


class AssemblyRequest(BaseModel):
    course_code: str = "21CS51"
    course_title: str = "Software Project Management"
    max_historical_reuse: float = 0.20
    generate_emergency_set_b: bool = True


class CheckerResult(BaseModel):
    total_questions: int
    module_distribution: Dict[int, int]
    bloom_distribution: Dict[str, int]
    all_modules_covered: bool
    has_repeated_concepts: bool
    repeated_concepts: List[str]
    passed_vtu_audit: bool
