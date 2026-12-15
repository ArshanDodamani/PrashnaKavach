"""
Shared data contracts and schema definitions for Stage 03: Dedup & Calibrate.

Owned `questions` table columns (from Tasks/Arsh.md & Tasks/task.md):
- concept_cluster_id: str (e.g. "CONCEPT-101")
- cluster_size: int (>= 1)
- is_duplicate_cluster: bool (True if cluster_size > 1)
- raw_difficulty: float in [1.0, 5.0]
- calibrated_difficulty: float in [1.0, 5.0]
- z_score: float (per-setter z-score)
- difficulty_label: str ("EASY" | "MEDIUM" | "HARD")
"""

from __future__ import annotations

from typing import Any, Literal, TypedDict

DifficultyLabel = Literal["EASY", "MEDIUM", "HARD"]

# Default thresholds aligned with Stage 03 spec
CLUSTER_SIMILARITY_THRESHOLD = 0.55
DUPLICATE_BLOCK_THRESHOLD = 0.88

BLOOM_BASE_DIFFICULTY: dict[str, float] = {
    "L1": 1.5,
    "L2": 2.5,
    "L3": 3.5,
    "L4": 4.0,
    "L5": 4.5,
    "L6": 4.8,
}


class DuplicateMatch(TypedDict):
    id: str
    text: str
    similarity: float
    concept_cluster_id: str


class DuplicateCheckResult(TypedDict):
    has_duplicate: bool
    max_similarity: float
    matches: list[DuplicateMatch]


class SingleCalibrationResult(TypedDict):
    raw_difficulty: float
    raw_z_score: float
    raw_difficulty_label: DifficultyLabel
    calibrated_difficulty: float
    setter_z_score: float
    z_score: float
    difficulty_label: DifficultyLabel
    setter_question_count: int
    shrinkage_applied: bool


def classify_difficulty_label(score: float) -> DifficultyLabel:
    """Map a difficulty score in [1.0, 5.0] to EASY / MEDIUM / HARD."""
    if score < 2.3:
        return "EASY"
    if score < 3.7:
        return "MEDIUM"
    return "HARD"


def clamp_difficulty(score: float) -> float:
    """Clamp a difficulty score to [1.0, 5.0] and round to 2 decimals."""
    return round(max(1.0, min(5.0, float(score))), 2)


def normalize_question_record(record: dict[str, Any]) -> dict[str, Any]:
    """Return a shallow copy of a question dict with safe defaults for Stage 03 fields."""
    q = dict(record)
    q.setdefault("id", "")
    q.setdefault("text", "")
    q.setdefault("module_no", 1)
    q.setdefault("marks", 8)
    q.setdefault("bloom", "L2")
    q.setdefault("setter_id", "UNKNOWN")
    return q
