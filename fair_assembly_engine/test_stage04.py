"""Unit tests for Stage 04 Fair Assembly & Institution Checker Mode."""

from fair_assembly_engine.checker_mode import audit_draft_paper
from fair_assembly_engine.cp_sat_solver import PaperAssemblyEngine


def _build_mock_pool() -> list[dict]:
    """Create a synthetic 70-question pool across Modules 1-5 with distinct concepts."""
    pool = []
    blooms_cycle = ["L1", "L2", "L3", "L4", "L5", "L6"]
    setters_cycle = ["SETTER_A", "SETTER_B", "SETTER_C", "SETTER_D"]
    idx = 1
    for m in range(1, 6):
        # 6 short (2M) per module = 30
        for j in range(6):
            pool.append({
                "id": f"Q-{idx:03d}",
                "text": f"Short question {idx} for module {m}.",
                "module_no": m,
                "marks": 2,
                "co": f"CO{m}",
                "bloom": blooms_cycle[j % 2],  # L1 / L2
                "setter_id": setters_cycle[idx % len(setters_cycle)],
                "concept_cluster_id": f"CONCEPT-{idx:03d}",
                "calibrated_difficulty": 2.4,
                "in_past_5_years": (j == 0),
            })
            idx += 1
        # 8 descriptive (8M / 12M) per module = 40
        for j in range(8):
            pool.append({
                "id": f"Q-{idx:03d}",
                "text": f"Descriptive question {idx} for module {m}.",
                "module_no": m,
                "marks": 8 if j % 2 == 0 else 12,
                "co": f"CO{m}",
                "bloom": blooms_cycle[2 + (j % 4)],  # L3..L6
                "setter_id": setters_cycle[idx % len(setters_cycle)],
                "concept_cluster_id": f"CONCEPT-{idx:03d}",
                "calibrated_difficulty": 3.2,
                "in_past_5_years": (j == 0),
            })
            idx += 1
    return pool


def test_vtu_3_part_schema_and_disjoint_set_b():
    engine = PaperAssemblyEngine(max_historical_reuse=0.20)
    pool = _build_mock_pool()
    set_a, set_b = engine.assemble_set_a_and_b(pool)

    assert set_a is not None
    assert set_b is not None

    for paper in (set_a, set_b):
        assert paper["max_marks"] == 100
        assert len(paper["question_ids"]) == 22
        assert len(paper["sections"]) == 3

        part_a, part_b, part_c = paper["sections"]
        assert part_a["section_code"] == "PART_A"
        assert part_a["total_marks"] == 30
        assert len(part_a["questions"]) == 10

        assert part_b["section_code"] == "PART_B"
        assert part_b["total_marks"] == 50
        assert len(part_b["questions"]) == 10

        assert part_c["section_code"] == "PART_C"
        assert part_c["total_marks"] == 20
        assert len(part_c["questions"]) == 2

        # Zero repeated concepts inside a paper
        assert len(paper["concept_ids"]) == len(set(paper["concept_ids"]))
        # <= 20% 5-year historical reuse
        assert paper["historical_reuse_ratio"] <= 0.20

    # Strict disjointness: Set A ∩ Set B = ∅
    overlap = set(set_a["concept_ids"]).intersection(set(set_b["concept_ids"]))
    assert len(overlap) == 0


def test_insufficient_pool_sets_last_error():
    engine = PaperAssemblyEngine()
    tiny_pool = _build_mock_pool()[:10]
    set_a, set_b = engine.assemble_set_a_and_b(tiny_pool)
    assert set_a is None
    assert set_b is None
    assert engine.last_error is not None


def test_checker_mode_passes_valid_paper():
    valid_draft = [
        {"module_no": m, "bloom": "L3", "concept_cluster_id": f"C-{m}"}
        for m in range(1, 6)
    ]
    res = audit_draft_paper(valid_draft)
    assert res["all_modules_covered"] is True
    assert res["has_repeated_concepts"] is False
    assert res["passed_vtu_audit"] is True


def test_checker_mode_detects_missing_module_and_duplicate_concept():
    bad_draft = [
        {"module_no": 1, "bloom": "L2", "concept_cluster_id": "C-DUP"},
        {"module_no": 1, "bloom": "L3", "concept_cluster_id": "C-DUP"},
        {"module_no": 2, "bloom": "L4", "concept_cluster_id": "C-2"},
    ]
    res = audit_draft_paper(bad_draft)
    assert res["all_modules_covered"] is False
    assert res["has_repeated_concepts"] is True
    assert res["repeated_concepts"] == ["C-DUP"]
    assert res["passed_vtu_audit"] is False
