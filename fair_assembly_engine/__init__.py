"""Stage 04: Fair Assembly (OR-Tools CP-SAT & Institution Checker Mode)."""

from .models import (
    AssemblyRequest,
    CheckerResult,
    GeneratedPaper,
    PaperSection,
    QuestionItem,
)
from .cp_sat_solver import PaperAssemblyEngine, cp_sat_engine
from .checker_mode import audit_draft_paper

__all__ = [
    "AssemblyRequest",
    "CheckerResult",
    "GeneratedPaper",
    "PaperSection",
    "QuestionItem",
    "PaperAssemblyEngine",
    "cp_sat_engine",
    "audit_draft_paper",
]
