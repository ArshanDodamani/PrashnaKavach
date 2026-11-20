from pydantic import BaseModel, Field
from typing import List, Optional, Dict

class QuestionItem(BaseModel):
    id: str
    text: str
    module_no: int
    marks: int
    co: str
    bloom: str # L1 to L6
    setter_id: str
    concept_cluster_id: str
    calibrated_difficulty: float
    difficulty_label: str # EASY, MEDIUM, HARD
    in_past_5_years: bool = False
    past_years_appeared: List[int] = []
    encrypted_payload: Optional[Dict] = None

class PaperSection(BaseModel):
    title: str
    section_code: str # PART_A, PART_B, PART_C
    instructions: str
    total_marks: int
    questions: List[Dict]

class GeneratedPaper(BaseModel):
    paper_id: str
    course_title: str
    course_code: str
    set_type: str # "SET A" or "SET B"
    max_marks: int
    academic_year: str
    status: str # DRAFT, ENCRYPTED, SIGNED, UNLOCKED, REVOKED
    sections: List[PaperSection]
    concept_ids: List[str]
    question_ids: List[str]
    historical_reuse_count: int
    historical_reuse_ratio: float
    bloom_distribution: Dict[str, int]
    co_distribution: Dict[str, int]
    signature: Optional[str] = None
    created_at: str
    key_shares: Optional[List[Dict]] = None

class AssemblyRequest(BaseModel):
    course_code: str = "21CS51"
    course_title: str = "Software Project Management"
    max_historical_reuse: float = 0.20
    generate_emergency_set_b: bool = True
