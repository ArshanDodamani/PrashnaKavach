"""
Unit tests for Stage 03: Dedup & Calibrate Engine (`test_stage03.py`).
"""

from __future__ import annotations

import sys
from pathlib import Path

_ENGINE_DIR = str(Path(__file__).resolve().parent)
if _ENGINE_DIR not in sys.path:
    sys.path.insert(0, _ENGINE_DIR)

from dedup_engine import check_new_question_duplicates, cluster_questions  # noqa: E402
from difficulty_calibrator import (  # noqa: E402
    calibrate_bank,
    calibrate_single_question,
    estimate_raw_difficulty,
)
from schemas import classify_difficulty_label  # noqa: E402


def _sample_bank() -> list[dict]:
    return [
        {
            "id": "SPM-Q001",
            "module_no": 1,
            "marks": 8,
            "bloom": "L2",
            "setter_id": "SETTER_A",
            "text": "Explain the COCOMO cost estimation model and its three modes.",
        },
        {
            "id": "SPM-Q002",
            "module_no": 1,
            "marks": 8,
            "bloom": "L2",
            "setter_id": "SETTER_A",
            "text": "Discuss the COCOMO cost estimation model along with its modes.",
        },
        {
            "id": "SPM-Q003",
            "module_no": 1,
            "marks": 10,
            "bloom": "L4",
            "setter_id": "SETTER_A",
            "text": "Analyze critical path method scheduling with forward and backward pass.",
        },
        {
            "id": "SPM-Q004",
            "module_no": 2,
            "marks": 6,
            "bloom": "L1",
            "setter_id": "SETTER_B",
            "text": "Define work breakdown structure in software project management.",
        },
        {
            "id": "SPM-Q005",
            "module_no": 2,
            "marks": 12,
            "bloom": "L5",
            "setter_id": "SETTER_C",
            "text": "Evaluate risk mitigation strategies for distributed agile teams.",
        },
    ]


# ---------------------------------------------------------------------------
# Dedup Engine Tests
# ---------------------------------------------------------------------------


def test_paraphrases_same_module_share_concept_cluster():
    clustered = cluster_questions(_sample_bank())
    by_id = {q["id"]: q for q in clustered}

    assert by_id["SPM-Q001"]["concept_cluster_id"] == by_id["SPM-Q002"]["concept_cluster_id"]
    assert by_id["SPM-Q001"]["concept_cluster_id"].startswith("CONCEPT-1")
    assert by_id["SPM-Q001"]["cluster_size"] == 2
    assert by_id["SPM-Q001"]["is_duplicate_cluster"] is True
    assert by_id["SPM-Q002"]["is_duplicate_cluster"] is True


def test_distinct_topics_get_distinct_concept_clusters():
    clustered = cluster_questions(_sample_bank())
    by_id = {q["id"]: q for q in clustered}

    assert by_id["SPM-Q001"]["concept_cluster_id"] != by_id["SPM-Q003"]["concept_cluster_id"]
    assert by_id["SPM-Q003"]["cluster_size"] == 1
    assert by_id["SPM-Q003"]["is_duplicate_cluster"] is False


def test_cross_module_isolation():
    bank = [
        {
            "id": "Q1",
            "module_no": 1,
            "text": "Explain risk management plan and mitigation strategies.",
        },
        {
            "id": "Q2",
            "module_no": 3,
            "text": "Explain risk management plan and mitigation strategies.",
        },
    ]
    clustered = cluster_questions(bank)
    assert clustered[0]["concept_cluster_id"] == "CONCEPT-101"
    assert clustered[1]["concept_cluster_id"] == "CONCEPT-301"
    assert clustered[0]["is_duplicate_cluster"] is False
    assert clustered[1]["is_duplicate_cluster"] is False


def test_check_new_question_duplicates_blocks_near_exact():
    clustered = cluster_questions(_sample_bank())
    res = check_new_question_duplicates(
        new_question="Explain the COCOMO cost estimation model and its three modes.",
        module_no=1,
        existing_bank=clustered,
    )
    assert res["has_duplicate"] is True
    assert res["max_similarity"] > 0.88
    assert len(res["matches"]) >= 1
    assert res["matches"][0]["id"] == "SPM-Q001"
    assert res["matches"][0]["concept_cluster_id"].startswith("CONCEPT-1")


def test_check_new_question_duplicates_allows_novel_topic():
    clustered = cluster_questions(_sample_bank())
    res = check_new_question_duplicates(
        new_question="Compute earned value CPI and SPI for a software project.",
        module_no=1,
        existing_bank=clustered,
    )
    assert res["has_duplicate"] is False
    assert res["max_similarity"] < 0.55
    assert res["matches"] == []


def test_empty_bank_dedup():
    assert cluster_questions([]) == []
    res = check_new_question_duplicates("Any question", 1, [])
    assert res == {"has_duplicate": False, "max_similarity": 0.0, "matches": []}


# ---------------------------------------------------------------------------
# Difficulty Calibrator Tests
# ---------------------------------------------------------------------------


def test_estimate_raw_difficulty_bounds_and_monotonicity():
    easy = estimate_raw_difficulty("Define risk.", "L1", 2)
    medium = estimate_raw_difficulty(
        "Explain the COCOMO cost estimation model and its three modes in detail.",
        "L2",
        8,
    )
    hard = estimate_raw_difficulty(
        "Design and evaluate a comprehensive risk mitigation and earned value tracking framework for large distributed teams.",
        "L6",
        16,
    )

    assert 1.0 <= easy <= 5.0
    assert 1.0 <= medium <= 5.0
    assert 1.0 <= hard <= 5.0
    assert easy < medium < hard


def test_calibrate_bank_handles_single_question_setter_with_shrinkage():
    calibrated = calibrate_bank(_sample_bank())
    by_id = {q["id"]: q for q in calibrated}

    # SETTER_B and SETTER_C each have only 1 question (n < 3 -> shrinkage applies)
    for q in calibrated:
        assert 1.0 <= q["raw_difficulty"] <= 5.0
        assert 1.0 <= q["calibrated_difficulty"] <= 5.0
        assert isinstance(q["raw_z_score"], float)
        assert isinstance(q["setter_z_score"], float)
        assert q["z_score"] == q["setter_z_score"]
        assert q["difficulty_label"] in {"EASY", "MEDIUM", "HARD"}
        assert q["raw_difficulty_label"] in {"EASY", "MEDIUM", "HARD"}

    # Single-question setter must not get extreme/NaN/zero-division z-score
    assert abs(by_id["SPM-Q004"]["setter_z_score"]) < 5.0
    assert abs(by_id["SPM-Q005"]["setter_z_score"]) < 5.0


def test_calibrate_bank_zero_variance_setter():
    bank = [
        {"id": "1", "module_no": 1, "marks": 8, "bloom": "L2", "setter_id": "S1", "text": "Explain software project planning steps."},
        {"id": "2", "module_no": 1, "marks": 8, "bloom": "L2", "setter_id": "S1", "text": "Explain software project tracking steps."},
        {"id": "3", "module_no": 1, "marks": 8, "bloom": "L2", "setter_id": "S1", "text": "Explain software project closure steps."},
        {"id": "4", "module_no": 2, "marks": 16, "bloom": "L5", "setter_id": "S2", "text": "Evaluate earned value metrics for complex multi-vendor agile programs."},
    ]
    calibrated = calibrate_bank(bank)
    for q in calibrated:
        assert 1.0 <= q["calibrated_difficulty"] <= 5.0
        assert q["z_score"] == q["setter_z_score"]


def test_calibrate_single_question_live_authoring():
    bank = _sample_bank()
    result = calibrate_single_question(
        text="Evaluate earned value management variances for an enterprise software release.",
        bloom_level="L5",
        marks=12,
        setter_id="SETTER_NEW",
        existing_bank=bank,
    )
    assert 1.0 <= result["raw_difficulty"] <= 5.0
    assert 1.0 <= result["calibrated_difficulty"] <= 5.0
    assert result["setter_question_count"] == 1
    assert result["shrinkage_applied"] is True
    assert result["difficulty_label"] in {"EASY", "MEDIUM", "HARD"}


def test_difficulty_label_boundaries():
    assert classify_difficulty_label(2.29) == "EASY"
    assert classify_difficulty_label(2.3) == "MEDIUM"
    assert classify_difficulty_label(3.69) == "MEDIUM"
    assert classify_difficulty_label(3.7) == "HARD"
