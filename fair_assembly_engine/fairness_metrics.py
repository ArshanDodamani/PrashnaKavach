"""Fairness, Anti-Bias, Weightage, and Expected Performance Analytics for PrashnaKavach.

Pure computation module used both when assembling papers (Stage 04 CP-SAT)
and when auditing existing papers stored in the database.
"""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Any, Dict, List, Optional


IDEAL_BLOOM_TIERS = {
    "lower": ("L1", "L2"),   # Recall & Understand
    "medium": ("L3", "L4"),  # Apply & Analyze
    "higher": ("L5", "L6"),  # Evaluate & Create
}

IDEAL_BLOOM_TARGETS = {
    "lower": 0.30,   # ~30%
    "medium": 0.50,  # ~50%
    "higher": 0.20,  # ~20%
}

IDEAL_DIFFICULTY_MEAN = 3.0
IDEAL_DIFFICULTY_LOW = 2.6
IDEAL_DIFFICULTY_HIGH = 3.4


def _clamp(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, value))


def _flatten_questions(paper: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Flatten all sections of a paper into a list of question dicts with section code."""
    questions: List[Dict[str, Any]] = []
    for section in paper.get("sections", []) or []:
        section_code = section.get("section_code", "UNKNOWN")
        for q in section.get("questions", []) or []:
            q_copy = dict(q)
            q_copy.setdefault("section_code", section_code)
            questions.append(q_copy)
    return questions


def _classify_label(score: float) -> str:
    if score < 2.5:
        return "EASY"
    if score <= 3.5:
        return "MEDIUM"
    return "HARD"


def _compute_shannon_evenness(counts: List[int]) -> float:
    """Normalized Shannon entropy in [0, 1]. 1.0 = perfectly even distribution."""
    positive = [c for c in counts if c > 0]
    if len(positive) <= 1:
        return 1.0 if len(positive) == 1 and sum(positive) == 1 else 0.0
    total = float(sum(positive))
    entropy = -sum((c / total) * math.log(c / total) for c in positive)
    max_entropy = math.log(len(positive))
    return entropy / max_entropy if max_entropy > 0 else 1.0


def _compute_hhi(counts: List[int]) -> float:
    """Herfindahl-Hirschman Index in [0, 1]. Lower = less concentrated / less biased."""
    total = float(sum(counts))
    if total <= 0:
        return 0.0
    return sum((c / total) ** 2 for c in counts)


def _normal_cdf(x: float, mean: float, std: float) -> float:
    if std <= 1e-6:
        return 1.0 if x >= mean else 0.0
    z = (x - mean) / (std * math.sqrt(2.0))
    return 0.5 * (1.0 + math.erf(z))


def _estimate_expected_performance(
    avg_difficulty: float,
    bloom_tier_pcts: Dict[str, float],
    pyq_overlap_pct: float,
) -> Dict[str, Any]:
    """Heuristic modeled estimate of student score distribution on the generated paper.

    Clearly labeled in the UI as an analytical estimate derived from calibrated
    difficulty (1-5), Bloom cognitive mix, and PYQ familiarity — not actual exam marks.
    """
    # Baseline expected mean around 64% for a perfectly balanced 3.0 paper
    diff_shift = (IDEAL_DIFFICULTY_MEAN - avg_difficulty) * 10.5
    higher_order_shift = (bloom_tier_pcts.get("higher", 20.0) - 20.0) * -0.18
    lower_order_shift = (bloom_tier_pcts.get("lower", 30.0) - 30.0) * 0.12
    # Moderate familiarity with PYQ syllabus slightly raises expected mean
    pyq_shift = min(6.0, max(-2.0, (pyq_overlap_pct - 15.0) * 0.10))

    expected_mean = round(_clamp(64.0 + diff_shift + higher_order_shift + lower_order_shift + pyq_shift, 35.0, 88.0), 1)
    expected_std = round(14.5 + (0.5 if avg_difficulty > 3.3 else 0.0), 1)

    pass_rate = round(_clamp((1.0 - _normal_cdf(35.0, expected_mean, expected_std)) * 100.0, 5.0, 99.5), 1)
    first_class_rate = round(_clamp((1.0 - _normal_cdf(60.0, expected_mean, expected_std)) * 100.0, 5.0, 98.0), 1)
    distinction_rate = round(_clamp((1.0 - _normal_cdf(70.0, expected_mean, expected_std)) * 100.0, 2.0, 92.0), 1)

    buckets = [
        ("<40%", 0.0, 40.0),
        ("40-55%", 40.0, 55.0),
        ("55-70%", 55.0, 70.0),
        ("70-85%", 70.0, 85.0),
        ("85-100%", 85.0, 100.0),
    ]
    score_histogram = []
    for label, lo, hi in buckets:
        prob = _normal_cdf(hi, expected_mean, expected_std) - (
            0.0 if lo == 0.0 else _normal_cdf(lo, expected_mean, expected_std)
        )
        score_histogram.append({
            "range": label,
            "percent": round(_clamp(prob * 100.0, 0.0, 100.0), 1),
        })

    if avg_difficulty < IDEAL_DIFFICULTY_LOW:
        level_verdict = "Too Easy"
        level_summary = "Mean calibrated difficulty is below the balanced target band (2.6-3.4)."
    elif avg_difficulty > IDEAL_DIFFICULTY_HIGH:
        level_verdict = "Too Tough"
        level_summary = "Mean calibrated difficulty exceeds the balanced target band (2.6-3.4)."
    else:
        level_verdict = "Optimal / Balanced"
        level_summary = "Neither too tough nor too easy — calibrated difficulty sits in the target band (2.6-3.4)."

    return {
        "is_modeled_estimate": True,
        "methodology": "Derived from mean calibrated difficulty (1-5), Bloom cognitive mix, and PYQ familiarity using a normal score model.",
        "expected_average_percent": expected_mean,
        "expected_std_dev": expected_std,
        "expected_pass_rate": pass_rate,
        "expected_first_class_rate": first_class_rate,
        "expected_distinction_rate": distinction_rate,
        "difficulty_level_verdict": level_verdict,
        "difficulty_level_summary": level_summary,
        "score_histogram": score_histogram,
    }


def compute_paper_fairness_metrics(
    paper: Dict[str, Any],
    max_historical_reuse: float = 0.40,
) -> Dict[str, Any]:
    """Compute comprehensive anti-bias, balance, weightage, PYQ overlap, and expected performance metrics."""
    questions = _flatten_questions(paper)
    total_q = len(questions)
    if total_q == 0:
        return {
            "anti_bias_score": 0.0,
            "bias_index": 100.0,
            "bias_verdict": "Insufficient Data",
            "total_questions": 0,
            "total_pool_marks": 0,
            "effective_max_marks": int(paper.get("max_marks", 100)),
            "max_historical_reuse_target_pct": round(max_historical_reuse * 100.0, 1),
        }

    total_pool_marks = sum(int(q.get("marks", 0)) for q in questions) or 1

    # ------------------------------------------------------------------
    # 1. Module / Chapter Weightage & Marks Distribution
    # ------------------------------------------------------------------
    module_stats: Dict[int, Dict[str, Any]] = {
        m: {"module_no": m, "question_count": 0, "pool_marks": 0, "part_a": 0, "part_b": 0, "part_c": 0, "pyq_count": 0}
        for m in range(1, 6)
    }
    for q in questions:
        m = int(q.get("module_no", 1))
        if m not in module_stats:
            module_stats[m] = {"module_no": m, "question_count": 0, "pool_marks": 0, "part_a": 0, "part_b": 0, "part_c": 0, "pyq_count": 0}
        st = module_stats[m]
        st["question_count"] += 1
        st["pool_marks"] += int(q.get("marks", 0))
        sec = q.get("section_code", "")
        if sec == "PART_A":
            st["part_a"] += 1
        elif sec == "PART_B":
            st["part_b"] += 1
        elif sec == "PART_C":
            st["part_c"] += 1
        if q.get("in_past_5_years"):
            st["pyq_count"] += 1

    module_breakdown = []
    module_marks_list = []
    for m in sorted(module_stats.keys()):
        st = module_stats[m]
        pct = round((st["pool_marks"] / total_pool_marks) * 100.0, 1)
        module_marks_list.append(st["pool_marks"])
        module_breakdown.append({
            **st,
            "marks_percent": pct,
            "target_percent": 20.0,
            "deviation_pct": round(pct - 20.0, 1),
        })

    # Module balance score: reward covering all 5 modules evenly
    covered_modules = sum(1 for m in range(1, 6) if module_stats[m]["question_count"] > 0)
    module_evenness = _compute_shannon_evenness([module_stats[m]["pool_marks"] for m in range(1, 6)])
    module_balance_score = round(_clamp((covered_modules / 5.0) * 50.0 + module_evenness * 50.0), 1)

    # ------------------------------------------------------------------
    # 2. Setter Bias & Calibration Analysis
    # ------------------------------------------------------------------
    setter_buckets: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    raw_diffs: List[float] = []
    cal_diffs: List[float] = []

    raw_tier_counts = {"EASY": 0, "MEDIUM": 0, "HARD": 0}
    cal_tier_counts = {"EASY": 0, "MEDIUM": 0, "HARD": 0}

    for q in questions:
        setter_id = str(q.get("setter_id") or "UNKNOWN")
        setter_buckets[setter_id].append(q)

        cal_d = float(q.get("calibrated_difficulty", 3.0))
        raw_d = float(q.get("raw_difficulty", cal_d))
        raw_diffs.append(raw_d)
        cal_diffs.append(cal_d)

        raw_lbl = str(q.get("raw_difficulty_label") or _classify_label(raw_d)).upper()
        cal_lbl = str(q.get("difficulty_label") or _classify_label(cal_d)).upper()
        if raw_lbl in raw_tier_counts:
            raw_tier_counts[raw_lbl] += 1
        if cal_lbl in cal_tier_counts:
            cal_tier_counts[cal_lbl] += 1

    setter_counts = [len(qs) for qs in setter_buckets.values()]
    setter_hhi = _compute_hhi(setter_counts)
    setter_evenness = _compute_shannon_evenness(setter_counts)
    max_setter_share = round((max(setter_counts) / total_q) * 100.0, 1) if setter_counts else 0.0
    unique_setters = len(setter_buckets)

    # Penalize dominance > 45% by a single setter; reward multiple setters & high evenness
    dominance_penalty = max(0.0, max_setter_share - 42.0) * 1.4
    setter_diversity_bonus = min(1.0, unique_setters / 4.0) * 20.0
    setter_fairness_score = round(_clamp(setter_evenness * 80.0 + setter_diversity_bonus - dominance_penalty), 1)

    setter_breakdown = []
    for s_id, qs in sorted(setter_buckets.items(), key=lambda kv: -len(kv[1])):
        avg_raw = sum(float(x.get("raw_difficulty", x.get("calibrated_difficulty", 3.0))) for x in qs) / len(qs)
        avg_cal = sum(float(x.get("calibrated_difficulty", 3.0)) for x in qs) / len(qs)
        marks_sum = sum(int(x.get("marks", 0)) for x in qs)
        setter_breakdown.append({
            "setter_id": s_id,
            "question_count": len(qs),
            "share_percent": round((len(qs) / total_q) * 100.0, 1),
            "pool_marks": marks_sum,
            "avg_raw_difficulty": round(avg_raw, 2),
            "avg_calibrated_difficulty": round(avg_cal, 2),
            "bias_correction_delta": round(avg_cal - avg_raw, 2),
        })

    avg_raw_diff = round(sum(raw_diffs) / total_q, 2)
    avg_cal_diff = round(sum(cal_diffs) / total_q, 2)
    max_bias_shift = round(max(abs(c - r) for r, c in zip(raw_diffs, cal_diffs)), 2)

    # Difficulty balance score: reward mean near 3.0 and non-degenerate Easy/Medium/Hard spread
    mean_distance = abs(avg_cal_diff - IDEAL_DIFFICULTY_MEAN)
    mean_score = _clamp(100.0 - mean_distance * 45.0)
    medium_pct = (cal_tier_counts["MEDIUM"] / total_q) * 100.0
    spread_score = _clamp(100.0 - abs(medium_pct - 55.0) * 1.1)
    difficulty_balance_score = round(_clamp(0.65 * mean_score + 0.35 * spread_score), 1)

    # ------------------------------------------------------------------
    # 3. Bloom's Taxonomy Balance
    # ------------------------------------------------------------------
    bloom_counts: Dict[str, int] = {f"L{i}": 0 for i in range(1, 7)}
    for q in questions:
        bl = str(q.get("bloom", "L2")).upper()
        if bl in bloom_counts:
            bloom_counts[bl] += 1

    tier_counts = {
        "lower": bloom_counts["L1"] + bloom_counts["L2"],
        "medium": bloom_counts["L3"] + bloom_counts["L4"],
        "higher": bloom_counts["L5"] + bloom_counts["L6"],
    }
    bloom_tier_pcts = {
        k: round((v / total_q) * 100.0, 1) for k, v in tier_counts.items()
    }
    bloom_l1_err = sum(abs((tier_counts[k] / total_q) - IDEAL_BLOOM_TARGETS[k]) for k in IDEAL_BLOOM_TARGETS)
    bloom_balance_score = round(_clamp(100.0 - bloom_l1_err * 95.0), 1)

    # ------------------------------------------------------------------
    # 4. Course Outcome (CO) Coverage Balance
    # ------------------------------------------------------------------
    co_counts: Dict[str, int] = {}
    co_marks: Dict[str, int] = {}
    for q in questions:
        co = str(q.get("co", "CO1")).upper()
        co_counts[co] = co_counts.get(co, 0) + 1
        co_marks[co] = co_marks.get(co, 0) + int(q.get("marks", 0))

    covered_cos = sum(1 for co in ("CO1", "CO2", "CO3", "CO4", "CO5") if co_counts.get(co, 0) > 0)
    co_evenness = _compute_shannon_evenness([co_counts.get(co, 0) for co in ("CO1", "CO2", "CO3", "CO4", "CO5")])
    co_balance_score = round(_clamp((covered_cos / 5.0) * 55.0 + co_evenness * 45.0), 1)

    # ------------------------------------------------------------------
    # 5. Repeated Syllabus / PYQ Overlap Analysis
    # ------------------------------------------------------------------
    pyq_questions = [q for q in questions if q.get("in_past_5_years")]
    pyq_count = len(pyq_questions)
    pyq_marks = sum(int(q.get("marks", 0)) for q in pyq_questions)
    pyq_overlap_pct = round((pyq_count / total_q) * 100.0, 1)
    pyq_marks_pct = round((pyq_marks / total_pool_marks) * 100.0, 1)
    target_pyq_pct = round(max_historical_reuse * 100.0, 1)
    pyq_within_limit = pyq_overlap_pct <= target_pyq_pct + 0.01

    year_counts: Dict[int, int] = defaultdict(int)
    reused_items = []
    for q in pyq_questions:
        years = q.get("past_years_appeared") or []
        for y in years:
            try:
                year_counts[int(y)] += 1
            except (TypeError, ValueError):
                pass
        reused_items.append({
            "q_no": q.get("q_no", ""),
            "module_no": q.get("module_no", 1),
            "marks": q.get("marks", 0),
            "co": q.get("co", ""),
            "concept_cluster_id": q.get("concept_cluster_id", ""),
            "years": years,
            "text_preview": str(q.get("text", ""))[:90] + ("…" if len(str(q.get("text", ""))) > 90 else ""),
        })

    if pyq_within_limit:
        # Reward staying well within the configured cap
        pyq_score = round(_clamp(100.0 - max(0.0, pyq_overlap_pct - target_pyq_pct * 0.5) * 0.4), 1)
    else:
        pyq_score = round(_clamp(75.0 - (pyq_overlap_pct - target_pyq_pct) * 2.5), 1)

    # ------------------------------------------------------------------
    # 6. Concept Uniqueness
    # ------------------------------------------------------------------
    concepts = [q.get("concept_cluster_id") for q in questions if q.get("concept_cluster_id")]
    repeated_concept_count = len(concepts) - len(set(concepts))

    # ------------------------------------------------------------------
    # 7. Composite Anti-Bias / Fairness Score & Bias Index
    # ------------------------------------------------------------------
    weights = {
        "setter_fairness": 0.25,
        "difficulty_balance": 0.25,
        "module_weightage": 0.18,
        "bloom_balance": 0.14,
        "co_coverage": 0.10,
        "pyq_freshness": 0.08,
    }
    component_scores = {
        "setter_fairness": setter_fairness_score,
        "difficulty_balance": difficulty_balance_score,
        "module_weightage": module_balance_score,
        "bloom_balance": bloom_balance_score,
        "co_coverage": co_balance_score,
        "pyq_freshness": pyq_score,
    }

    anti_bias_score = round(
        sum(component_scores[k] * weights[k] for k in weights)
        - repeated_concept_count * 10.0,
        1,
    )
    anti_bias_score = _clamp(anti_bias_score)
    bias_index = round(_clamp(100.0 - anti_bias_score), 1)

    if anti_bias_score >= 82.0:
        bias_verdict = "Low Bias · Highly Fair"
    elif anti_bias_score >= 68.0:
        bias_verdict = "Balanced · Acceptable"
    elif anti_bias_score >= 50.0:
        bias_verdict = "Moderate Bias · Review"
    else:
        bias_verdict = "High Bias · Regenerate"

    expected_performance = _estimate_expected_performance(
        avg_difficulty=avg_cal_diff,
        bloom_tier_pcts=bloom_tier_pcts,
        pyq_overlap_pct=pyq_overlap_pct,
    )

    return {
        "anti_bias_score": anti_bias_score,
        "bias_index": bias_index,
        "bias_verdict": bias_verdict,
        "total_questions": total_q,
        "total_pool_marks": total_pool_marks,
        "effective_max_marks": int(paper.get("max_marks", 100)),
        "repeated_concepts_count": repeated_concept_count,
        "component_scores": component_scores,
        "module_weightage": module_breakdown,
        "difficulty": {
            "avg_raw_difficulty": avg_raw_diff,
            "avg_calibrated_difficulty": avg_cal_diff,
            "target_band": [IDEAL_DIFFICULTY_LOW, IDEAL_DIFFICULTY_HIGH],
            "max_bias_shift_corrected": max_bias_shift,
            "raw_tiers": raw_tier_counts,
            "calibrated_tiers": cal_tier_counts,
        },
        "bloom": {
            "counts": bloom_counts,
            "tier_counts": tier_counts,
            "tier_percentages": bloom_tier_pcts,
            "target_percentages": {k: round(v * 100.0, 1) for k, v in IDEAL_BLOOM_TARGETS.items()},
        },
        "co_coverage": [
            {
                "co": co,
                "question_count": co_counts.get(co, 0),
                "pool_marks": co_marks.get(co, 0),
                "marks_percent": round((co_marks.get(co, 0) / total_pool_marks) * 100.0, 1),
            }
            for co in ("CO1", "CO2", "CO3", "CO4", "CO5")
        ],
        "setter_fairness": {
            "unique_setters": unique_setters,
            "max_setter_share_pct": max_setter_share,
            "concentration_hhi": round(setter_hhi, 3),
            "evenness_ratio": round(setter_evenness, 3),
            "setters": setter_breakdown,
        },
        "pyq_overlap": {
            "reused_count": pyq_count,
            "total_questions": total_q,
            "reused_percent": pyq_overlap_pct,
            "reused_marks": pyq_marks,
            "reused_marks_percent": pyq_marks_pct,
            "fresh_percent": round(100.0 - pyq_overlap_pct, 1),
            "target_cap_percent": target_pyq_pct,
            "previous_repo_cap_percent": 20.0,
            "within_target_cap": pyq_within_limit,
            "year_breakdown": [
                {"year": y, "count": year_counts[y]} for y in sorted(year_counts.keys())
            ],
            "reused_items": reused_items,
        },
        "expected_performance": expected_performance,
    }
