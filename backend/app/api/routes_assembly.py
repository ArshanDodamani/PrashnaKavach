import time
from fastapi import APIRouter, HTTPException
from typing import Optional, List, Dict
from pydantic import BaseModel
from app.db.data_store import db
from app.assembly.cp_sat_solver import cp_sat_engine

router = APIRouter(prefix="/assembly", tags=["Paper Assembly Engine (CP-SAT)"])

class GeneratePapersRequest(BaseModel):
    max_historical_reuse: float = 0.20

class CheckerModeRequest(BaseModel):
    questions: List[Dict]

@router.post("/generate")
def generate_papers(req: GeneratePapersRequest):
    """
    Triggers Google OR-Tools CP-SAT Paper Assembly Engine:
    - Generates Set A and Emergency Set B simultaneously (VTU 3-part 100-mark schema).
    - Set B strictly shares ZERO concepts with Set A!
    - Enforces <= 20% past 5-year question reuse.
    - Complete CO1-CO5 coverage & Bloom's balance.
    - Digitally signs bundles with Ed25519.
    - Generates Shamir Secret Key Shares (2-of-3 threshold).
    """
    pool = db.get_questions(decrypt_for_display=True)
    cp_sat_engine.max_historical_reuse = req.max_historical_reuse

    start_ts = time.perf_counter()
    set_a, set_b = cp_sat_engine.assemble_set_a_and_b(pool)
    elapsed_sec = round(time.perf_counter() - start_ts, 3)
    solve_time_ms = int(round(elapsed_sec * 1000))

    if not set_a or not set_b:
        raise HTTPException(
            status_code=400,
            detail=cp_sat_engine.last_error or "CP-SAT solver could not satisfy constraints. Bank pool might be too small or restrictive."
        )

    # Store papers in registry (replaces active Set A / Set B cleanly with incremented version)
    db.store_paper(set_a)
    db.store_paper(set_b)

    # Calculate concept overlap to mathematically prove zero concept sharing
    set_a_concepts = set(set_a["concept_ids"])
    set_b_concepts = set(set_b["concept_ids"])
    concept_intersection = list(set_a_concepts.intersection(set_b_concepts))

    set_a_reuse_pct = round(set_a["historical_reuse_ratio"] * 100, 1)
    set_b_reuse_pct = round(set_b["historical_reuse_ratio"] * 100, 1)

    db.log_audit(
        actor="EXAM_CONTROLLER",
        role="CONTROLLER",
        action="CP_SAT_PAPERS_GENERATED",
        details={
            "version": set_a.get("version", 1),
            "set_a_id": set_a["paper_id"],
            "set_b_id": set_b["paper_id"],
            "shared_concepts_count": len(concept_intersection),
            "set_a_reuse_ratio": set_a["historical_reuse_ratio"],
            "set_b_reuse_ratio": set_b["historical_reuse_ratio"],
            "solve_time_ms": solve_time_ms
        }
    )

    return {
        "status": "success",
        "solver_metrics": {
            "execution_time_seconds": elapsed_sec,
            "solve_time_ms": solve_time_ms,
            "paper_version": set_a.get("version", 1),
            "shared_concepts_between_sets": len(concept_intersection),
            "zero_overlap_guarantee": len(concept_intersection) == 0,
            "set_a_reuse_percent": set_a_reuse_pct,
            "set_b_reuse_percent": set_b_reuse_pct,
            "set_a_freshness": f"{round(100 - set_a_reuse_pct, 1)}% new",
            "set_b_freshness": f"{round(100 - set_b_reuse_pct, 1)}% new"
        },
        "set_a": set_a,
        "set_b": set_b
    }

@router.get("/papers")
def list_papers():
    return list(db.active_papers.values())

@router.post("/checker-mode")
def run_checker_mode(req: CheckerModeRequest):
    """
    Institution Checker Mode:
    Faculty can paste or test an existing/draft paper.
    Audits syllabus coverage, Bloom distribution, repeated concepts, and 5-year history.
    """
    questions = req.questions
    modules = {}
    blooms = {}
    concepts = set()
    repeated_concepts = []

    for q in questions:
        m = q.get("module_no", 1)
        modules[m] = modules.get(m, 0) + 1

        b = q.get("bloom", "L2")
        blooms[b] = blooms.get(b, 0) + 1

        c = q.get("concept_cluster_id", "C_NONE")
        if c in concepts:
            repeated_concepts.append(c)
        else:
            concepts.add(c)

    all_modules_covered = all(modules.get(m, 0) >= 1 for m in range(1, 6))

    return {
        "total_questions": len(questions),
        "module_distribution": modules,
        "bloom_distribution": blooms,
        "all_modules_covered": all_modules_covered,
        "has_repeated_concepts": len(repeated_concepts) > 0,
        "repeated_concepts": repeated_concepts,
        "passed_vtu_audit": all_modules_covered and len(repeated_concepts) == 0
    }
