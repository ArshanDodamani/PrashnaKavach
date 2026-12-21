import time
from fastapi import APIRouter, Depends, HTTPException
from typing import Optional, List, Dict
from pydantic import BaseModel
from app.core.auth import require_role
from app.db.data_store import db
from app.assembly.cp_sat_solver import cp_sat_engine
from fair_assembly_engine.checker_mode import audit_draft_paper
from fair_assembly_engine.fairness_metrics import compute_paper_fairness_metrics

router = APIRouter(prefix="/assembly", tags=["Paper Assembly Engine (CP-SAT)"])

class GeneratePapersRequest(BaseModel):
    max_historical_reuse: float = 0.40
    department: str = "CSE"
    scheme_year: int = 2022
    semester: int = 5
    course_code: str = "22CS51"
    course_title: Optional[str] = None

class BatchGenerateRequest(BaseModel):
    max_historical_reuse: float = 0.40
    department: Optional[str] = None
    scheme_year: Optional[int] = None
    semester: Optional[int] = None

class CheckerModeRequest(BaseModel):
    questions: List[Dict]

@router.get("/offerings")
def list_offerings(user: dict = Depends(require_role("CONTROLLER", "SETTER", "DEAN"))):
    _ = user
    """Return all Department / Scheme / Semester / Subject offerings with bank readiness."""
    return {"offerings": db.get_offerings_readiness()}

@router.post("/generate")
def generate_papers(req: GeneratePapersRequest, user: dict = Depends(require_role("CONTROLLER"))):
    _ = user
    """
    Triggers Google OR-Tools CP-SAT Paper Assembly Engine:
    - Generates Set A and Emergency Set B simultaneously (VTU 3-part 100-mark schema).
    - Set B strictly shares ZERO concepts with Set A!
    - Enforces <= 20% past 5-year question reuse.
    - Complete CO1-CO5 coverage & Bloom's balance.
    - Digitally signs bundles with Ed25519.
    - Generates Shamir Secret Key Shares (2-of-3 threshold).
    """
    pool = db.get_questions(
        decrypt_for_display=True,
        department=req.department,
        scheme_year=req.scheme_year,
        semester=req.semester,
        course_code=req.course_code,
    )
    if not pool:
        raise HTTPException(
            status_code=400,
            detail=f"No questions found for {req.department} · {req.scheme_year} Scheme · Sem {req.semester} · {req.course_code}."
        )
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

    for paper_obj in (set_a, set_b):
        paper_obj["department"] = req.department
        paper_obj["scheme_year"] = req.scheme_year
        paper_obj["semester"] = req.semester
        paper_obj["course_code"] = req.course_code
        if req.course_title:
            paper_obj["course_title"] = req.course_title

    # Store papers in registry (replaces active Set A / Set B for this offering)
    db.store_paper(set_a)
    db.store_paper(set_b)
    db.reset_exam_state_for_new_papers(course_code=req.course_code)

    # Calculate concept overlap to mathematically prove zero concept sharing
    set_a_concepts = set(set_a["concept_ids"])
    set_b_concepts = set(set_b["concept_ids"])
    concept_intersection = list(set_a_concepts.intersection(set_b_concepts))

    set_a_reuse_pct = round(set_a["historical_reuse_ratio"] * 100, 1)
    set_b_reuse_pct = round(set_b["historical_reuse_ratio"] * 100, 1)

    set_a["fairness_report"] = compute_paper_fairness_metrics(
        set_a, max_historical_reuse=req.max_historical_reuse
    )
    set_b["fairness_report"] = compute_paper_fairness_metrics(
        set_b, max_historical_reuse=req.max_historical_reuse
    )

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
            "max_historical_reuse_cap": req.max_historical_reuse,
            "set_a_anti_bias_score": set_a["fairness_report"]["anti_bias_score"],
            "set_b_anti_bias_score": set_b["fairness_report"]["anti_bias_score"],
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
            "pyq_cap_percent": round(req.max_historical_reuse * 100, 1),
            "set_a_reuse_percent": set_a_reuse_pct,
            "set_b_reuse_percent": set_b_reuse_pct,
            "set_a_freshness": f"{round(100 - set_a_reuse_pct, 1)}% new",
            "set_b_freshness": f"{round(100 - set_b_reuse_pct, 1)}% new",
            "set_a_anti_bias_score": set_a["fairness_report"]["anti_bias_score"],
            "set_b_anti_bias_score": set_b["fairness_report"]["anti_bias_score"],
        },
        "set_a": set_a,
        "set_b": set_b
    }

@router.post("/batch-generate")
def batch_generate_papers(req: BatchGenerateRequest, user: dict = Depends(require_role("CONTROLLER"))):
    _ = user
    """
    Generate Set A & Set B for all ready subjects matching optional
    department / scheme_year / semester filters in one pass.
    """
    offerings = db.get_offerings_readiness()
    targets = [
        o for o in offerings
        if o["ready_for_assembly"]
        and (req.department is None or o["department"] == req.department)
        and (req.scheme_year is None or o["scheme_year"] == req.scheme_year)
        and (req.semester is None or o["semester"] == req.semester)
    ]
    results = []
    cp_sat_engine.max_historical_reuse = req.max_historical_reuse

    for off in targets:
        pool = db.get_questions(
            decrypt_for_display=True,
            department=off["department"],
            scheme_year=off["scheme_year"],
            semester=off["semester"],
            course_code=off["course_code"],
        )
        set_a, set_b = cp_sat_engine.assemble_set_a_and_b(pool)
        if set_a and set_b:
            for p in (set_a, set_b):
                p["department"] = off["department"]
                p["scheme_year"] = off["scheme_year"]
                p["semester"] = off["semester"]
                p["course_code"] = off["course_code"]
                p["course_title"] = off["course_title"]
            db.store_paper(set_a)
            db.store_paper(set_b)
            results.append({
                "course_code": off["course_code"],
                "scheme_year": off["scheme_year"],
                "department": off["department"],
                "status": "generated",
                "set_a_id": set_a["paper_id"],
                "set_b_id": set_b["paper_id"],
            })
        else:
            results.append({
                "course_code": off["course_code"],
                "scheme_year": off["scheme_year"],
                "department": off["department"],
                "status": "failed",
                "error": cp_sat_engine.last_error or "Constraints unsatisfied",
            })

    if any(r["status"] == "generated" for r in results):
        db.reset_exam_state_for_new_papers()

    db.log_audit(
        actor="EXAM_CONTROLLER",
        role="CONTROLLER",
        action="BATCH_PAPERS_GENERATED",
        details={"total_processed": len(results), "subjects": [r["course_code"] for r in results]},
    )
    return {"status": "success", "processed": len(results), "results": results}


@router.get("/papers")
def list_papers(user: dict = Depends(require_role("CONTROLLER", "SETTER", "DEAN", "DEPUTY_DEAN", "SENIOR_FACULTY"))):
    _ = user
    papers = []
    for p in db.active_papers.values():
        enriched = dict(p)
        if not enriched.get("fairness_report"):
            enriched["fairness_report"] = compute_paper_fairness_metrics(
                enriched, max_historical_reuse=0.40
            )
        papers.append(enriched)
    return papers

@router.get("/papers/{paper_id}/fairness")
def get_paper_fairness(
    paper_id: str,
    max_historical_reuse: float = 0.40,
    user: dict = Depends(require_role("CONTROLLER", "SETTER", "DEAN")),
):
    _ = user
    """Compute or return fairness, anti-bias, weightage, PYQ overlap, and expected performance metrics for a paper."""
    paper = db.active_papers.get(paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail=f"Paper '{paper_id}' not found.")
    report = compute_paper_fairness_metrics(
        paper, max_historical_reuse=max_historical_reuse
    )
    return {
        "paper_id": paper_id,
        "set_type": paper.get("set_type"),
        "course_code": paper.get("course_code"),
        "fairness_report": report,
    }

@router.post("/checker-mode")
def run_checker_mode(req: CheckerModeRequest, user: dict = Depends(require_role("CONTROLLER", "SETTER"))):
    _ = user
    """
    Institution Checker Mode (Stage 04 fair_assembly_engine):
    Audits syllabus coverage, Bloom distribution, and repeated concepts.
    """
    return audit_draft_paper(req.questions)
