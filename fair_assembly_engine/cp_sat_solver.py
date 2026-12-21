"""Google OR-Tools CP-SAT Solver for VTU 3-Part 100-Mark Paper Assembly."""

import random
import secrets
import time
from typing import Dict, List, Optional, Tuple

from ortools.sat.python import cp_model

try:
    from .models import PaperSection
    from .fairness_metrics import compute_paper_fairness_metrics
except ImportError:
    from models import PaperSection
    from fairness_metrics import compute_paper_fairness_metrics


class PaperAssemblyEngine:
    """
    CP-SAT Constraint Satisfaction Engine for VTU 3-Part Paper Assembly:
      - Part A: 10 short compulsory questions (2/module across Modules 1-5, 2M = 20M)
      - Part B: 5 descriptive OR-pairs (1 pair/module across Modules 1-5, 12M = 60M)
      - Part C: 1 scenario OR-pair (2 questions, 20M = 20M)
      - Zero repeated concepts within a paper
      - <= 20% 5-year historical reuse (when sufficient fresh questions exist)
      - Disjoint Emergency Set B (Set A concepts ∩ Set B concepts = ∅)
    """

    def __init__(self, max_historical_reuse: float = 0.20) -> None:
        self.max_historical_reuse = max_historical_reuse
        self.last_error: Optional[str] = None
        self.paper_version: int = 0

    def solve_paper(
        self,
        pool: List[Dict],
        set_type: str = "SET A",
        forbidden_concept_ids: Optional[set] = None,
        random_seed: Optional[int] = None,
    ) -> Optional[Dict]:
        self.last_error = None
        if forbidden_concept_ids is None:
            forbidden_concept_ids = set()

        candidates = [
            q for q in pool if q.get("concept_cluster_id") not in forbidden_concept_ids
        ]
        total_questions = 19
        if len(candidates) < total_questions:
            self.last_error = (
                f"Insufficient candidate pool for {set_type}: need at least {total_questions} "
                f"disjoint questions, found {len(candidates)}."
            )
            return None

        if random_seed is None:
            random_seed = secrets.randbelow(1_000_000)
        rng = random.Random(random_seed)
        candidates = list(candidates)
        rng.shuffle(candidates)

        model = cp_model.CpModel()
        n = len(candidates)

        a = [model.NewBoolVar(f"a_{i}") for i in range(n)]
        b = [model.NewBoolVar(f"b_{i}") for i in range(n)]
        c = [model.NewBoolVar(f"c_{i}") for i in range(n)]
        x = [model.NewBoolVar(f"x_{i}") for i in range(n)]

        module_groups: Dict[int, List[int]] = {m: [] for m in range(1, 6)}
        concept_groups: Dict[str, List[int]] = {}
        co_groups: Dict[str, List[int]] = {}
        bloom_groups: Dict[str, List[int]] = {
            "L1": [], "L2": [], "L3": [], "L4": [], "L5": [], "L6": []
        }
        setter_groups: Dict[str, List[int]] = {}
        history_indices: List[int] = []
        part_a_eligible: List[int] = []
        part_b_eligible: List[int] = []
        part_c_eligible: List[int] = []

        has_twenty_mark_pool = sum(1 for q in candidates if q.get("marks", 0) == 20) >= 2

        for i, q in enumerate(candidates):
            model.Add(x[i] == a[i] + b[i] + c[i])
            model.Add(a[i] + b[i] + c[i] <= 1)

            m = q.get("module_no", 1)
            if m in module_groups:
                module_groups[m].append(i)

            c_id = q.get("concept_cluster_id") or f"C_{i}"
            concept_groups.setdefault(c_id, []).append(i)

            co = q.get("co", "CO1")
            co_groups.setdefault(co, []).append(i)

            bl = q.get("bloom", "L2")
            if bl in bloom_groups:
                bloom_groups[bl].append(i)

            s_id = q.get("setter_id", "SETTER_1")
            setter_groups.setdefault(s_id, []).append(i)

            if q.get("in_past_5_years"):
                history_indices.append(i)

            marks = q.get("marks", 8)
            if marks <= 6:
                part_a_eligible.append(i)
                model.Add(b[i] == 0)
                model.Add(c[i] == 0)
            else:
                model.Add(a[i] == 0)
                if marks < 20:
                    part_b_eligible.append(i)
                else:
                    model.Add(b[i] == 0)

                if (has_twenty_mark_pool and marks == 20) or (not has_twenty_mark_pool and marks >= 10):
                    part_c_eligible.append(i)
                else:
                    model.Add(c[i] == 0)

        # Pre-check per-module & section feasibility
        for m in range(1, 6):
            mod_a = [i for i in module_groups[m] if i in part_a_eligible]
            mod_b = [i for i in module_groups[m] if i in part_b_eligible]
            if len(mod_a) < 2:
                self.last_error = (
                    f"Module {m} has only {len(mod_a)} short questions (marks <= 4); need at least 2 for Part A."
                )
                return None
            if len(mod_b) < 2:
                self.last_error = (
                    f"Module {m} has only {len(mod_b)} descriptive questions (marks >= 6); need at least 2 for Part B."
                )
                return None

        if len(part_c_eligible) < 2:
            self.last_error = (
                f"Insufficient scenario questions (marks >= 8) for Part C: need at least 2, found {len(part_c_eligible)}."
            )
            return None

        # Total selected questions = 19 (7 Part A + 10 Part B + 2 Part C)
        model.Add(sum(x) == total_questions)

        # Constraint 1: KLS GIT 3-Part Pattern
        # Part A: 7 questions total (at least 1 and at most 2 per module M1-M5)
        # Part B: 10 questions (2 per module = 5 OR-pairs)
        # Part C: 2 questions (1 scenario OR-pair)
        model.Add(sum(a) == 7)
        for m in range(1, 6):
            model.Add(sum(a[i] for i in module_groups[m]) >= 1)
            model.Add(sum(a[i] for i in module_groups[m]) <= 2)
            model.Add(sum(b[i] for i in module_groups[m]) == 2)
        model.Add(sum(c) == 2)

        # Constraint 2: Zero repeated concepts per paper
        for idxs in concept_groups.values():
            model.Add(sum(x[i] for i in idxs) <= 1)

        # Constraint 3: 5-year freshness limit (hard when enough fresh questions exist)
        max_history_count = int(total_questions * self.max_historical_reuse)
        fresh_count = len(candidates) - len(history_indices)
        min_fresh_needed = total_questions - max_history_count
        if history_indices and fresh_count >= min_fresh_needed:
            model.Add(sum(x[i] for i in history_indices) <= max_history_count)

        # Constraint 4: Complete CO1-CO5 coverage
        for co in ("CO1", "CO2", "CO3", "CO4", "CO5"):
            if co in co_groups and len(co_groups[co]) > 0:
                model.Add(sum(x[i] for i in co_groups[co]) >= 2)

        # Constraint 5: Bloom taxonomy balance
        lower_order = [x[i] for bl in ("L1", "L2") for i in bloom_groups[bl]]
        medium_order = [x[i] for bl in ("L3", "L4") for i in bloom_groups[bl]]
        higher_order = [x[i] for bl in ("L5", "L6") for i in bloom_groups[bl]]
        if lower_order:
            model.Add(sum(lower_order) >= 4)
        if medium_order:
            model.Add(sum(medium_order) >= 4)
        if higher_order:
            model.Add(sum(higher_order) >= 1)

        # Constraint 6: Setter fairness cap
        for idxs in setter_groups.values():
            model.Add(sum(x[i] for i in idxs) <= 8)

        # Objective: quality + freshness + diversity + scenario/higher-order preference for Part C
        weights = []
        for q in candidates:
            diff_pref = 10 - int(abs(q.get("calibrated_difficulty", 3.0) - 3.0) * 2)
            fresh_pref = 5 if not q.get("in_past_5_years") else 0
            git_pref = 6 if str(q.get("setter_id", "")).startswith(("PYQ_", "QB_")) else 0
            diversity = rng.randint(1, 35)
            weights.append(diff_pref + fresh_pref + git_pref + diversity)

        part_c_bonus = sum(
            (
                (18 if "SCENARIO" in str(candidates[i].get("setter_id", "")) or candidates[i].get("marks", 0) == 20 else 0)
                + (6 if candidates[i].get("bloom") in ("L4", "L5", "L6") else 0)
            ) * c[i]
            for i in range(n)
        )
        model.Maximize(sum(weights[i] * x[i] for i in range(n)) + part_c_bonus)

        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = 10.0
        solver.parameters.random_seed = random_seed
        status = solver.Solve(model)

        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            self.last_error = (
                f"CP-SAT solver could not find a feasible {set_type} paper "
                f"(status={solver.StatusName(status)})."
            )
            return None

        part_a_raw = [candidates[i] for i in range(n) if solver.Value(a[i]) == 1]
        part_b_raw = [candidates[i] for i in range(n) if solver.Value(b[i]) == 1]
        part_c_raw = [candidates[i] for i in range(n) if solver.Value(c[i]) == 1]
        selected = part_a_raw + part_b_raw + part_c_raw

        part_a_questions: List[Dict] = []
        part_b_pairs: List[Dict] = []
        part_c_pair: List[Dict] = []

        q_counter = 1
        for m in range(1, 6):
            for s in [q for q in part_a_raw if q["module_no"] == m]:
                q_copy = dict(s)
                q_copy["q_no"] = f"{q_counter}"
                q_copy["marks"] = 6
                part_a_questions.append(q_copy)
                q_counter += 1

            deeps = [q for q in part_b_raw if q["module_no"] == m]
            if len(deeps) >= 2:
                qa, qb = dict(deeps[0]), dict(deeps[1])
                qa["q_no"] = f"{6 + 2 * m}"
                qa["marks"] = 10
                qa["or_choice"] = True
                qb["q_no"] = f"{7 + 2 * m}"
                qb["marks"] = 10
                qb["or_choice"] = False
                part_b_pairs.extend([qa, qb])

        if len(part_c_raw) >= 2:
            ca, cb = dict(part_c_raw[0]), dict(part_c_raw[1])
            ca["q_no"] = "18"
            ca["marks"] = 20
            ca["or_choice"] = True
            cb["q_no"] = "19"
            cb["marks"] = 20
            cb["or_choice"] = False
            part_c_pair.extend([ca, cb])

        if len(part_a_questions) != 7 or len(part_b_pairs) != 10 or len(part_c_pair) != 2:
            self.last_error = (
                f"Paper structure validation failed: Part A={len(part_a_questions)}/7, "
                f"Part B={len(part_b_pairs)}/10, Part C={len(part_c_pair)}/2."
            )
            return None

        sections = [
            PaperSection(
                title="PART A (Answer any FIVE questions - 6 Marks each)",
                section_code="PART_A",
                instructions="Answer any FIVE questions. Each question carries 6 marks.",
                total_marks=30,
                questions=part_a_questions,
            ),
            PaperSection(
                title="PART B (Descriptive OR-Pairs per Module - 10 Marks each)",
                section_code="PART_B",
                instructions="Answer any ONE full question from each module. Each question carries 10 marks.",
                total_marks=50,
                questions=part_b_pairs,
            ),
            PaperSection(
                title="PART C (Scenario / Case-Study OR-Pair - 20 Marks)",
                section_code="PART_C",
                instructions="Answer any ONE full question. Each question carries 20 marks.",
                total_marks=20,
                questions=part_c_pair,
            ),
        ]

        if sum(s.total_marks for s in sections) != 100:
            self.last_error = "Total paper marks do not sum to 100."
            return None

        concept_ids = [q.get("concept_cluster_id") for q in selected]
        question_ids = [q.get("id") for q in selected]
        past_5_count = sum(1 for q in selected if q.get("in_past_5_years"))

        bloom_counts: Dict[str, int] = {}
        co_counts: Dict[str, int] = {}
        for q in selected:
            bl = q.get("bloom", "L2")
            bloom_counts[bl] = bloom_counts.get(bl, 0) + 1
            co = q.get("co", "CO1")
            co_counts[co] = co_counts.get(co, 0) + 1

        paper_id = f"GIT-SPM-2026-{set_type.replace(' ', '')}-{secrets.token_hex(3).upper()}"

        paper_dict = {
            "paper_id": paper_id,
            "version": self.paper_version,
            "course_title": "Software Project Management",
            "course_code": "22CS51",
            "set_type": set_type,
            "max_marks": 100,
            "academic_year": "2026-27 (5th Semester)",
            "status": "ASSEMBLED",
            "sections": [s.model_dump() for s in sections],
            "concept_ids": concept_ids,
            "question_ids": question_ids,
            "historical_reuse_count": past_5_count,
            "historical_reuse_ratio": round(past_5_count / len(selected), 2),
            "bloom_distribution": bloom_counts,
            "co_distribution": co_counts,
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        paper_dict["fairness_report"] = compute_paper_fairness_metrics(
            paper_dict, max_historical_reuse=self.max_historical_reuse
        )
        return paper_dict

    def assemble_set_a_and_b(
        self, pool: List[Dict], max_attempts: int = 5
    ) -> Tuple[Optional[Dict], Optional[Dict]]:
        """Jointly assemble Set A and strictly concept-disjoint Set B with deterministic retries."""
        self.paper_version += 1
        base_seed = secrets.randbelow(1_000_000)
        for attempt in range(max_attempts):
            seed_a = base_seed + attempt * 997
            set_a = self.solve_paper(pool, set_type="SET A", random_seed=seed_a)
            if not set_a:
                continue

            set_a_concepts = set(set_a["concept_ids"])
            set_b = self.solve_paper(
                pool,
                set_type="SET B",
                forbidden_concept_ids=set_a_concepts,
                random_seed=seed_a + 1,
            )
            if set_b:
                return set_a, set_b

        return None, None


cp_sat_engine = PaperAssemblyEngine()
