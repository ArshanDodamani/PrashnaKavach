"""Institution Checker Mode: audits draft papers for VTU coverage and duplicate concepts."""

from typing import Dict, List


def audit_draft_paper(questions: List[Dict]) -> Dict:
    """
    Audit a list of draft questions for:
      - Module 1-5 coverage
      - Bloom taxonomy distribution
      - Repeated concept_cluster_id values
    """
    modules: Dict[int, int] = {}
    blooms: Dict[str, int] = {}
    seen_concepts = set()
    repeated_concepts: List[str] = []

    for q in questions:
        m = int(q.get("module_no", 1))
        modules[m] = modules.get(m, 0) + 1

        b = q.get("bloom", "L2")
        blooms[b] = blooms.get(b, 0) + 1

        c = q.get("concept_cluster_id", "C_NONE")
        if c in seen_concepts:
            repeated_concepts.append(c)
        else:
            seen_concepts.add(c)

    all_modules_covered = all(modules.get(m, 0) >= 1 for m in range(1, 6))

    return {
        "total_questions": len(questions),
        "module_distribution": modules,
        "bloom_distribution": blooms,
        "all_modules_covered": all_modules_covered,
        "has_repeated_concepts": len(repeated_concepts) > 0,
        "repeated_concepts": repeated_concepts,
        "passed_vtu_audit": all_modules_covered and len(repeated_concepts) == 0,
    }
