"""
Comprehensive Unit & Integration Tests for Stage 02: Quality Gate.

Covers all 10 required verification suites:
1. Spellchecking (dynamic pyspellchecker detection + clean_text suggestions)
2. Technical vocabulary preservation (COCOMO, WBS, CPM, PERT, NPV, IRR, EVA, CPI, SPI)
3. Formatting & grammar validation
4. Syllabus boundary validation across all 5 modules + drift + ambiguity
5. Bloom's taxonomy L1–L6 classification
6. CO and PO tagging + setter override validation/rejection
7. Full quality check orchestration
8. Stage 03 duplicate detection integration (<= 0.88, > 0.88, missing service)
9. Syllabus versioning & question-bank revalidation (including JSON persistence)
10. Edge cases & Stage 01/04 schema compatibility
"""

from __future__ import annotations

import copy
from pathlib import Path
import sys

import pytest

# Allow running `pytest Quality_gate/test_stage02.py -v` from repo root or inside Quality_gate/
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from Quality_gate import (  # noqa: E402
    COURSE_CODE,
    COURSE_TITLE,
    MODULE_PO_MAP,
    SPM_SYLLABUS,
    JsonFileSyllabusStore,
    QualityGate,
    SyllabusVersionManager,
    check_spelling_and_grammar,
    classify_bloom,
    reset_default_version_manager,
    revalidate_question_bank,
    run_full_quality_check,
    update_syllabus_version,
    validate_syllabus_match,
)


# ---------------------------------------------------------------------------
# TEST 1 — SPELLCHECKING
# ---------------------------------------------------------------------------

def test_01_spellchecking_catches_typos_and_preserves_original():
    original = "Explain teh fet of softare project managment."
    res = check_spelling_and_grammar(original)

    assert res["passed"] is False
    detected_typos = {item["typo"]: item["suggestion"] for item in res["typos"]}
    for expected_typo in ("teh", "fet", "softare", "managment"):
        assert expected_typo in detected_typos

    assert detected_typos["softare"] == "software"
    assert detected_typos["managment"] == "management"

    # Original caller string must not be mutated; clean_text provides suggestion
    assert original == "Explain teh fet of softare project managment."
    assert "software" in res["clean_text"]
    assert "management" in res["clean_text"]


def test_01_spellchecking_word_boundary_replacement_does_not_corrupt_substrings():
    # 'teh' inside another word or standalone should only replace whole words
    text = "Explain teh project management plan in detail."
    res = check_spelling_and_grammar(text)
    assert res["passed"] is False
    assert any(t["typo"] == "teh" for t in res["typos"])
    assert res["clean_text"].startswith("Explain ")
    assert "teh" not in res["clean_text"].split()


# ---------------------------------------------------------------------------
# TEST 2 — TECHNICAL VOCABULARY
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "question",
    [
        "Explain COCOMO effort estimation and Albrecht Function Point Analysis.",
        "Construct a WBS and apply CPM and PERT for project scheduling.",
        "Calculate NPV and IRR from the given software project cash flow.",
        "Compute EVA metrics including CPI and SPI for the software project.",
        "Explain RRL and SDLC guidelines for VTU software engineering projects.",
        "Discuss Boehm spiral model and Oldham-Hackman motivation theory.",
    ],
)
def test_02_technical_vocabulary_and_acronyms_not_flagged(question: str):
    res = check_spelling_and_grammar(question)
    assert res["typos"] == [], f"Unexpected typos flagged: {res['typos']}"
    assert res["warnings"] == []
    assert res["passed"] is True


def test_02_dynamic_syllabus_vocabulary_loading():
    custom_modules = [
        {
            "module_no": 1,
            "title": "Quantum Estimation",
            "co": "CO1",
            "description": "Covers quantixmetrics in engineering.",
            "keywords": ["quantixmetrics", "zylophrenic planning"],
        }
    ]
    res = check_spelling_and_grammar(
        "Explain quantixmetrics and zylophrenic planning in detail.",
        syllabus_modules=custom_modules,
    )
    assert res["passed"] is True
    assert res["typos"] == []


# ---------------------------------------------------------------------------
# TEST 3 — FORMATTING
# ---------------------------------------------------------------------------

def test_03_formatting_short_question():
    res = check_spelling_and_grammar("Define NPV.")
    assert res["passed"] is False
    assert any("short" in w.lower() for w in res["warnings"])


def test_03_formatting_missing_punctuation():
    res = check_spelling_and_grammar("Explain software project management activities")
    assert res["passed"] is False
    assert any("end with" in w.lower() or "punctuation" in w.lower() for w in res["warnings"])


def test_03_formatting_repeated_punctuation():
    res = check_spelling_and_grammar("What is Critical Path Method in project scheduling??")
    assert res["passed"] is False
    assert any("repeated punctuation" in w.lower() for w in res["warnings"])

    res_bang = check_spelling_and_grammar("Explain Earned Value Analysis!!")
    assert res_bang["passed"] is False
    assert any("repeated punctuation" in w.lower() for w in res_bang["warnings"])


def test_03_formatting_consecutive_duplicate_words():
    res = check_spelling_and_grammar(
        "Explain the the Critical Path Method in software project management."
    )
    assert res["passed"] is False
    assert any("repeated word" in w.lower() for w in res["warnings"])


def test_03_formatting_empty_text():
    for empty in ("", "   ", "\n\t"):
        res = check_spelling_and_grammar(empty)
        assert res["passed"] is False
        assert len(res["warnings"]) >= 1
        assert res["clean_text"] == ""


# ---------------------------------------------------------------------------
# TEST 4 — SYLLABUS VALIDATION
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    ("question", "expected_module"),
    [
        (
            "Calculate NPV, IRR, and Payback Period using cost-benefit analysis for project evaluation.",
            1,
        ),
        (
            "Compare Waterfall, Spiral, and Agile Scrum life cycles with COCOMO and Function Point (FPA) estimation.",
            2,
        ),
        (
            "Construct a WBS and apply CPM and PERT forward pass and backward pass to compute slack and float.",
            3,
        ),
        (
            "Explain Risk Management, Risk Mitigation, RRL, Resource Smoothing, and Resource Leveling.",
            4,
        ),
        (
            "Evaluate Earned Value Analysis (EVA) using CPI and SPI, and compare Maslow and Herzberg theories.",
            5,
        ),
    ],
)
def test_04_syllabus_validation_all_five_modules(question: str, expected_module: int):
    res = validate_syllabus_match(question, SPM_SYLLABUS, target_module=expected_module)
    assert res["in_syllabus"] is True
    assert res["matched_module"] == expected_module
    assert res["is_target_consistent"] is True
    assert res["match_score"] >= 1.0
    assert len(res["matched_keywords"]) >= 2


def test_04_syllabus_validation_wrong_module():
    q_mod3 = "Demonstrate Forward Pass and Backward Pass in Critical Path Method (CPM) using PERT."
    res = validate_syllabus_match(q_mod3, SPM_SYLLABUS, target_module=1)
    assert res["in_syllabus"] is True
    assert res["matched_module"] == 3
    assert res["is_target_consistent"] is False
    assert any("mismatch" in w.lower() for w in res["warnings"])


def test_04_syllabus_validation_out_of_syllabus():
    off_topic = "Explain photosynthesis and chlorophyll light reactions in vascular plants."
    res = validate_syllabus_match(off_topic, SPM_SYLLABUS, target_module=1)
    assert res["in_syllabus"] is False
    assert res["matched_module"] is None
    assert res["match_score"] == 0.0
    assert res["is_target_consistent"] is False


def test_04_syllabus_validation_single_common_word_not_enough():
    # 'float' appears in Module 3, 'risk' in Module 4, 'waterfall' in Module 2,
    # but isolated generic/non-SPM usage must not pass syllabus threshold alone.
    res_float = validate_syllabus_match(
        "Explain the difference between float and double data types in C programming.",
        SPM_SYLLABUS,
        target_module=3,
    )
    assert res_float["in_syllabus"] is False
    assert res_float["is_target_consistent"] is False


def test_04_syllabus_validation_ambiguous_multi_module():
    ambiguous = (
        "Compare COCOMO effort estimation with PERT and CPM network scheduling."
    )
    res = validate_syllabus_match(ambiguous, SPM_SYLLABUS, target_module=2)
    assert res["in_syllabus"] is True
    assert res["is_ambiguous"] is True
    assert any("ambiguous" in w.lower() for w in res["warnings"])


# ---------------------------------------------------------------------------
# TEST 5 — BLOOM CLASSIFICATION
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    ("question", "expected_level"),
    [
        ("Define software project management and list five activities.", "L1"),
        ("Explain and summarize the cost-benefit analysis techniques.", "L2"),
        ("Calculate Net Present Value (NPV) and solve for payback period.", "L3"),
        ("Compare and differentiate between resource leveling and resource smoothing.", "L4"),
        ("Evaluate and justify the use of Boehm Spiral model for high-risk systems.", "L5"),
        ("Design and formulate a comprehensive disaster recovery and risk mitigation plan.", "L6"),
    ],
)
def test_05_bloom_classification_all_six_levels(question: str, expected_level: str):
    res = classify_bloom(question)
    assert res["bloom_level"] == expected_level
    assert 0.0 < res["confidence"] <= 1.0
    assert res["detected_verb"] is not None
    assert len(res["action_verbs_matched"]) >= 1
    assert isinstance(res["explanation"], str) and len(res["explanation"]) > 10


def test_05_bloom_handles_multiple_verbs_and_ambiguity():
    tie_q = "In software teams, how do we analyze and evaluate motivation models?"
    res = classify_bloom(tie_q)
    assert res["bloom_level"] in ("L4", "L5")
    assert res["is_ambiguous"] is True
    assert "L4" in res["all_matched_verbs"] and "L5" in res["all_matched_verbs"]
    assert "ambiguous" in res["explanation"].lower()


def test_05_bloom_no_substring_false_positive_on_leading_words():
    # Leading token 'in' must NOT match L4 'investigate' via prefix
    res = classify_bloom("In project scheduling, define critical path and slack.")
    assert res["bloom_level"] == "L1"
    assert res["detected_verb"] == "define"


# ---------------------------------------------------------------------------
# TEST 6 — CO / PO TAGGING
# ---------------------------------------------------------------------------

def test_06_co_po_defaults_and_valid_overrides():
    q = "Explain Earned Value Analysis (EVA), CPI, and SPI in project control."
    res_default = run_full_quality_check(
        q,
        module_no=5,
        syllabus_modules=SPM_SYLLABUS,
        require_duplicate_check=False,
    )
    assert res_default["co"] == "CO5"
    assert res_default["po_tags"] == MODULE_PO_MAP[5]
    assert res_default["passed"] is True

    res_override = run_full_quality_check(
        q,
        module_no=5,
        syllabus_modules=SPM_SYLLABUS,
        co="co4",
        po_tags=["PO1", "po11", "PO1"],
        require_duplicate_check=False,
    )
    assert res_override["passed"] is True
    assert res_override["co"] == "CO4"
    assert res_override["po_tags"] == ["PO1", "PO11"]


def test_06_co_po_invalid_override_rejection():
    q = "Explain Critical Path Method (CPM) and PERT scheduling."

    bad_co = run_full_quality_check(
        q,
        module_no=3,
        syllabus_modules=SPM_SYLLABUS,
        co="CO6",
        require_duplicate_check=False,
    )
    assert bad_co["passed"] is False
    assert bad_co["can_ingest"] is False
    assert bad_co["co"] is None
    assert any("invalid co override" in w.lower() for w in bad_co["warnings"])

    bad_po = run_full_quality_check(
        q,
        module_no=3,
        syllabus_modules=SPM_SYLLABUS,
        po_tags=["PO2", "PO13"],
        require_duplicate_check=False,
    )
    assert bad_po["passed"] is False
    assert bad_po["can_ingest"] is False
    assert bad_po["po_tags"] == []
    assert any("invalid po override" in w.lower() for w in bad_po["warnings"])

    empty_po = run_full_quality_check(
        q,
        module_no=3,
        syllabus_modules=SPM_SYLLABUS,
        po_tags=[],
        require_duplicate_check=False,
    )
    assert empty_po["passed"] is False
    assert empty_po["po_tags"] == []


def test_06_tag_co_and_po_strict_mode_raises():
    with pytest.raises(ValueError):
        QualityGate.tag_co_and_po(module_no=1, co="CO9", strict=True)
    with pytest.raises(ValueError):
        QualityGate.tag_co_and_po(module_no=1, po_tags=["PO99"], strict=True)


# ---------------------------------------------------------------------------
# TEST 7 — FULL QUALITY CHECK
# ---------------------------------------------------------------------------

def test_07_full_quality_check_structure_and_decision():
    bank = [
        {
            "id": "SPM-Q001",
            "module_no": 3,
            "text": "Define Work Breakdown Structure (WBS) and state its types.",
        }
    ]
    q = "Calculate Forward Pass, Backward Pass, and Slack for the given CPM activity network."
    res = run_full_quality_check(
        q,
        module_no=3,
        syllabus_modules=SPM_SYLLABUS,
        existing_bank=bank,
    )

    required_keys = {
        "passed",
        "can_ingest",
        "clean_text",
        "typos",
        "warnings",
        "syllabus_validation",
        "bloom",
        "bloom_confidence",
        "co",
        "po_tags",
        "duplicate_check",
        "needs_revalidation",
    }
    assert required_keys.issubset(res.keys())
    assert res["passed"] is True
    assert res["can_ingest"] is True
    assert res["bloom"] == "L3"
    assert res["bloom_confidence"] >= 0.7
    assert res["co"] == "CO3"
    assert res["po_tags"] == MODULE_PO_MAP[3]
    assert res["needs_revalidation"] is False
    assert res["duplicate_check"]["checked"] is True


# ---------------------------------------------------------------------------
# TEST 8 — DUPLICATE INTEGRATION
# ---------------------------------------------------------------------------

def test_08_duplicate_detected_above_088_with_stage03_and_injection():
    existing_bank = [
        {
            "id": "SPM-Q010",
            "module_no": 2,
            "text": "Explain COCOMO effort estimation model and Function Point Analysis.",
            "concept_cluster_id": "CONCEPT-201",
        }
    ]
    near_identical = (
        "Explain COCOMO effort estimation model and Function Point Analysis."
    )
    res_dup = run_full_quality_check(
        near_identical,
        module_no=2,
        syllabus_modules=SPM_SYLLABUS,
        existing_bank=existing_bank,
    )
    assert res_dup["passed"] is True
    assert res_dup["duplicate_check"]["checked"] is True
    assert res_dup["duplicate_check"]["has_duplicate"] is True
    assert res_dup["duplicate_check"]["max_similarity"] > 0.88
    assert res_dup["can_ingest"] is False

    # Boundary test via dependency injection: exactly 0.88 passes, 0.89 blocks
    res_boundary_ok = run_full_quality_check(
        "Explain Waterfall and Agile life cycle models in software effort estimation.",
        module_no=2,
        syllabus_modules=SPM_SYLLABUS,
        duplicate_checker=lambda **_: {
            "has_duplicate": False,
            "max_similarity": 0.88,
            "matches": [],
        },
    )
    assert res_boundary_ok["can_ingest"] is True

    res_boundary_fail = run_full_quality_check(
        "Explain Waterfall and Agile life cycle models in software effort estimation.",
        module_no=2,
        syllabus_modules=SPM_SYLLABUS,
        duplicate_checker=lambda **_: {
            "has_duplicate": True,
            "max_similarity": 0.89,
            "matches": [{"id": "X1", "similarity": 0.89}],
        },
    )
    assert res_boundary_fail["can_ingest"] is False


def test_08_missing_duplicate_service_explicitly_reported():
    q = "Explain Earned Value Analysis (EVA) and Cost Performance Index (CPI)."
    res = run_full_quality_check(q, module_no=5, syllabus_modules=SPM_SYLLABUS)
    assert res["passed"] is True
    assert res["duplicate_check"]["checked"] is False
    assert res["duplicate_check"]["service_available"] is False
    assert res["duplicate_check"]["has_duplicate"] is None
    assert res["duplicate_check"]["max_similarity"] is None
    assert res["can_ingest"] is False
    assert any("duplicate" in w.lower() for w in res["warnings"])


# ---------------------------------------------------------------------------
# TEST 9 — SYLLABUS VERSIONING
# ---------------------------------------------------------------------------

def test_09_syllabus_versioning_and_revalidation(tmp_path: Path):
    reset_default_version_manager()

    questions = [
        {
            "id": "SPM-Q001",
            "module_no": 1,
            "text": "Calculate NPV and Payback Period using cost-benefit analysis.",
            "needs_revalidation": False,
        },
        {
            "id": "SPM-Q002",
            "module_no": 4,
            "text": "Explain Risk Management, Risk Mitigation, and Resource Leveling.",
            "needs_revalidation": False,
        },
        {
            "id": "SPM-Q003",
            "module_no": 2,
            "text": "Discuss quantum blockchain compilers in biology.",
            "needs_revalidation": False,
        },
    ]

    # Update syllabus version and drop 'resource leveling' from Module 4 to force a new flag
    updated_modules = copy.deepcopy(SPM_SYLLABUS)
    updated_modules[3]["keywords"] = ["disaster recovery", "rrl"]

    ver_res = update_syllabus_version(
        "2026.2",
        modules=updated_modules,
        questions=questions,
    )
    assert ver_res["previous_version"] == "2026.1"
    assert ver_res["syllabus_version"] == "2026.2"
    assert ver_res["version_changed"] is True
    assert ver_res["questions_marked_for_revalidation"] == 3
    assert all(q["needs_revalidation"] is True for q in questions)

    reval_res = revalidate_question_bank(questions)
    assert reval_res["total_checked"] == 3
    assert reval_res["passed_count"] == 1
    assert reval_res["flagged_count"] == 2
    assert set(reval_res["flagged_question_ids"]) == {"SPM-Q002", "SPM-Q003"}
    assert questions[0]["needs_revalidation"] is False
    assert questions[1]["needs_revalidation"] is True
    assert questions[2]["needs_revalidation"] is True

    # Empty question bank handling
    empty_res = revalidate_question_bank([])
    assert empty_res["total_checked"] == 0
    assert empty_res["passed_count"] == 0
    assert empty_res["flagged_count"] == 0
    assert empty_res["flagged_question_ids"] == []

    # Verify persistent JSON metadata store across manager instances
    state_file = tmp_path / "syllabus_state.json"
    mgr1 = SyllabusVersionManager(store=JsonFileSyllabusStore(state_file))
    mgr1.update_syllabus_version("2027.1", question_ids=["Q10", "Q11"])

    mgr2 = SyllabusVersionManager(store=JsonFileSyllabusStore(state_file))
    assert mgr2.current_version == "2027.1"
    assert mgr2.pending_revalidation_ids == {"Q10", "Q11"}
    assert mgr2.get_state()["persisted"] is True


# ---------------------------------------------------------------------------
# TEST 10 — EDGE CASES & SCHEMA COMPATIBILITY
# ---------------------------------------------------------------------------

def test_10_edge_cases_and_invalid_inputs():
    # None text
    res_none = run_full_quality_check(
        None,
        module_no=1,
        syllabus_modules=SPM_SYLLABUS,
        require_duplicate_check=False,
    )
    assert res_none["passed"] is False
    assert res_none["can_ingest"] is False

    # Invalid module numbers (0, 6, bool, string)
    for bad_mod in (0, 6, -1, True, "1"):
        res_bad_mod = run_full_quality_check(
            "Explain software project management and NPV.",
            module_no=bad_mod,
            syllabus_modules=SPM_SYLLABUS,
            require_duplicate_check=False,
        )
        assert res_bad_mod["passed"] is False
        assert res_bad_mod["can_ingest"] is False
        assert res_bad_mod["co"] is None

    # Unicode punctuation & currency symbols + technical abbreviations
    unicode_q = (
        "Apply Earned Value Analysis (EVA) to compute CPI and SPI for "
        "PV = \u20b950,000, EV = \u20b945,000, and AC = \u20b955,000\u2014interpret \u201cproject health\u201d."
    )
    res_unicode = run_full_quality_check(
        unicode_q,
        module_no=5,
        syllabus_modules=SPM_SYLLABUS,
        require_duplicate_check=False,
    )
    assert res_unicode["passed"] is True
    assert res_unicode["bloom"] == "L3"
    assert res_unicode["co"] == "CO5"
    assert res_unicode["po_tags"] == MODULE_PO_MAP[5]


def test_10_course_metadata_and_stage04_keys():
    assert COURSE_CODE == "21CS51"
    assert COURSE_TITLE == "Software Project Management"
    assert len(SPM_SYLLABUS) == 5
    for idx, mod in enumerate(SPM_SYLLABUS, start=1):
        assert mod["module_no"] == idx
        assert mod["co"] == f"CO{idx}"
        assert mod["title"]
        assert mod["description"]
        assert len(mod["keywords"]) >= 5
