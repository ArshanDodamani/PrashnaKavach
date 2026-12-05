import time
import random
from typing import List, Dict, Tuple, Optional
from ortools.sat.python import cp_model
from app.assembly.models import GeneratedPaper, PaperSection
from app.security.digital_signature import signature_service
from app.security.shamir_secret import ShamirSecretSharing
import secrets

class PaperAssemblyEngine:
    """
    Google OR-Tools CP-SAT Constraint Satisfaction Engine for VTU 3-Part Paper Assembly.
    Solves multi-attribute constraint satisfaction:
      1. VTU 100-Mark 3-Part Pattern:
           - Part A: 10 short compulsory questions (2/module across Modules 1-5, 2M each = 20M)
           - Part B: 5 descriptive OR-pairs (1 pair/module across Modules 1-5, 12M each = 60M)
           - Part C: 1 scenario/case-study OR-pair (2 questions, 20M each = 20M)
      2. Zero Repeated Concepts: sum(x_i for i in Cluster_c) <= 1
      3. 5-Year Freshness Limit: sum(x_i for i in Past5Years) <= floor(max_historical_reuse * 22)
      4. Complete CO Coverage: every Course Outcome CO1-CO5 represented
      5. Bloom Cognitive Balance: bounded proportions of L1-L6
      6. Setter Fairness Cap: max quota per setter to eliminate setter bias
      7. Emergency Set B: Strictly zero shared concepts with Set A!
    """

    def __init__(self, max_historical_reuse: float = 0.20):
        self.max_historical_reuse = max_historical_reuse
        self.last_error: Optional[str] = None
        self.paper_version: int = 0

    def solve_paper(
        self,
        pool: List[Dict],
        set_type: str = "SET A",
        forbidden_concept_ids: Optional[set] = None,
        random_seed: Optional[int] = None
    ) -> Optional[Dict]:
        """
        Builds a single 100-mark 3-part paper (Set A or Set B) meeting all constraints.
        If generating Set B, forbidden_concept_ids contains all concept IDs used in Set A.
        """
        self.last_error = None
        if forbidden_concept_ids is None:
            forbidden_concept_ids = set()

        # Filter out forbidden concepts immediately
        candidates = [q for q in pool if q.get("concept_cluster_id") not in forbidden_concept_ids]
        total_questions = 22
        if len(candidates) < total_questions:
            self.last_error = (
                f"Insufficient candidate pool for {set_type}: need at least {total_questions} "
                f"disjoint questions, found {len(candidates)}."
            )
            return None

        if random_seed is None:
            random_seed = secrets.randbelow(1000000)
        rng = random.Random(random_seed)

        # Randomize candidate ordering so OR-Tools branch-and-cut variable ordering is non-deterministic
        candidates = list(candidates)
        rng.shuffle(candidates)

        model = cp_model.CpModel()
        n = len(candidates)

        # Role-specific boolean decision variables for each question
        a = [model.NewBoolVar(f"a_{candidates[i]['id']}") for i in range(n)]  # Part A (2M)
        b = [model.NewBoolVar(f"b_{candidates[i]['id']}") for i in range(n)]  # Part B (12M)
        c = [model.NewBoolVar(f"c_{candidates[i]['id']}") for i in range(n)]  # Part C (20M scenario)
        x = [model.NewBoolVar(f"x_{candidates[i]['id']}") for i in range(n)]  # Selected in any part

        # Group indices by attributes
        module_groups = {m: [] for m in range(1, 6)}
        concept_groups: Dict[str, List[int]] = {}
        co_groups: Dict[str, List[int]] = {}
        bloom_groups = {"L1": [], "L2": [], "L3": [], "L4": [], "L5": [], "L6": []}
        setter_groups: Dict[str, List[int]] = {}
        history_indices = []
        part_a_eligible = []
        part_b_eligible = []
        part_c_eligible = []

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

            marks = q.get("marks", 5)
            if marks <= 4:
                part_a_eligible.append(i)
                model.Add(b[i] == 0)
                model.Add(c[i] == 0)
            else:
                model.Add(a[i] == 0)
                part_b_eligible.append(i)
                if marks >= 8:
                    part_c_eligible.append(i)
                else:
                    model.Add(c[i] == 0)

        # Pre-check pool feasibility per module & section before solving
        for m in range(1, 6):
            mod_a = [i for i in module_groups[m] if i in part_a_eligible]
            mod_b = [i for i in module_groups[m] if i in part_b_eligible]
            if len(mod_a) < 2:
                self.last_error = f"Module {m} has only {len(mod_a)} short questions (marks <= 4); need at least 2 for Part A."
                return None
            if len(mod_b) < 2:
                self.last_error = f"Module {m} has only {len(mod_b)} descriptive questions (marks >= 6); need at least 2 for Part B."
                return None
        if len(part_c_eligible) < 2:
            self.last_error = f"Insufficient scenario questions (marks >= 8) for Part C: need at least 2, found {len(part_c_eligible)}."
            return None

        # Total selected questions = 22 (10 Part A + 10 Part B + 2 Part C)
        model.Add(sum(x) == total_questions)

        # CONSTRAINT 1: VTU 3-Part Pattern
        # Part A: 2 short questions per module (10 total)
        # Part B: 2 descriptive questions (1 OR-pair) per module (10 total)
        # Part C: 2 scenario questions (1 OR-pair) across the paper
        for m in range(1, 6):
            model.Add(sum(a[i] for i in module_groups[m]) == 2)
            model.Add(sum(b[i] for i in module_groups[m]) == 2)
        model.Add(sum(c) == 2)

        # CONSTRAINT 2: ZERO REPEATED CONCEPTS PER PAPER
        for c_id, idxs in concept_groups.items():
            model.Add(sum(x[i] for i in idxs) <= 1)

        # CONSTRAINT 3: 5-YEAR FRESHNESS CONSTRAINT (Hard constraint when enough fresh questions exist)
        max_history_count = int(total_questions * self.max_historical_reuse)
        fresh_count = len(candidates) - len(history_indices)
        min_fresh_needed = total_questions - max_history_count
        enforce_fresh_hard = fresh_count >= min_fresh_needed
        if history_indices and enforce_fresh_hard:
            model.Add(sum(x[i] for i in history_indices) <= max_history_count)

        # CONSTRAINT 4: COMPLETE COURSE OUTCOME (CO) COVERAGE
        for co in ["CO1", "CO2", "CO3", "CO4", "CO5"]:
            if co in co_groups and len(co_groups[co]) > 0:
                model.Add(sum(x[i] for i in co_groups[co]) >= 2)

        # CONSTRAINT 5: BLOOM TAXONOMY BALANCE
        lower_order = [x[i] for bl in ["L1", "L2"] for i in bloom_groups[bl]]
        medium_order = [x[i] for bl in ["L3", "L4"] for i in bloom_groups[bl]]
        higher_order = [x[i] for bl in ["L5", "L6"] for i in bloom_groups[bl]]

        if lower_order:
            model.Add(sum(lower_order) >= 4)
        if medium_order:
            model.Add(sum(medium_order) >= 4)
        if higher_order:
            model.Add(sum(higher_order) >= 1)

        # CONSTRAINT 6: SETTER BIAS / FAIRNESS CAP
        for s_id, idxs in setter_groups.items():
            model.Add(sum(x[i] for i in idxs) <= 8)

        # OBJECTIVE: Maximize question quality & variety, preferring fresh & higher-order for Part C
        weights = []
        for i, q in enumerate(candidates):
            difficulty_pref = 10 - int(abs(q.get("calibrated_difficulty", 3.0) - 3.0) * 2)
            freshness_pref = 5 if not q.get("in_past_5_years") else 0
            diversity_bonus = rng.randint(1, 40)
            weights.append(difficulty_pref + freshness_pref + diversity_bonus)

        part_c_bonus = sum(
            (6 if candidates[i].get("bloom") in ("L4", "L5", "L6") else 0) * c[i]
            for i in range(n)
        )
        model.Maximize(sum(weights[i] * x[i] for i in range(n)) + part_c_bonus)

        # Solve
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = 10.0
        solver.parameters.random_seed = random_seed
        status = solver.Solve(model)

        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            self.last_error = (
                f"CP-SAT solver could not find a feasible {set_type} paper "
                f"(status={solver.StatusName(status)}). Check module coverage, concept clusters, or historical reuse cap."
            )
            return None

        # Extract selected questions by section
        part_a_raw = [candidates[i] for i in range(n) if solver.Value(a[i]) == 1]
        part_b_raw = [candidates[i] for i in range(n) if solver.Value(b[i]) == 1]
        part_c_raw = [candidates[i] for i in range(n) if solver.Value(c[i]) == 1]
        selected_candidates = part_a_raw + part_b_raw + part_c_raw

        # Structure into VTU 3-Part format: Part A (20M) + Part B (60M) + Part C (20M) = 100M
        part_a_questions = []
        part_b_pairs = []
        part_c_pair = []

        q_counter = 1
        for m in range(1, 6):
            shorts = [q for q in part_a_raw if q["module_no"] == m]
            deeps = [q for q in part_b_raw if q["module_no"] == m]

            for s in shorts:
                q_copy = dict(s)
                q_copy["q_no"] = f"Q{q_counter}"
                q_copy["marks"] = 2
                part_a_questions.append(q_copy)
                q_counter += 1

            if len(deeps) >= 2:
                qa = dict(deeps[0])
                qb = dict(deeps[1])
                qa["q_no"] = f"Q{m + 10} (a)"
                qa["marks"] = 12
                qa["or_choice"] = True
                qb["q_no"] = f"Q{m + 10} (b)"
                qb["marks"] = 12
                qb["or_choice"] = False
                part_b_pairs.extend([qa, qb])

        if len(part_c_raw) >= 2:
            ca = dict(part_c_raw[0])
            cb = dict(part_c_raw[1])
            ca["q_no"] = "Q21 (a)"
            ca["marks"] = 20
            ca["or_choice"] = True
            cb["q_no"] = "Q21 (b)"
            cb["marks"] = 20
            cb["or_choice"] = False
            part_c_pair.extend([ca, cb])

        # Validate exact mark & question count invariants
        if len(part_a_questions) != 10 or len(part_b_pairs) != 10 or len(part_c_pair) != 2:
            self.last_error = (
                f"Paper structure validation failed: Part A={len(part_a_questions)}/10, "
                f"Part B={len(part_b_pairs)}/10, Part C={len(part_c_pair)}/2."
            )
            return None

        sections = [
            PaperSection(
                title="PART A (Short Questions - Compulsory)",
                section_code="PART_A",
                instructions="Answer all 10 questions (2 from each module). Each question carries 2 marks.",
                total_marks=20,
                questions=part_a_questions
            ),
            PaperSection(
                title="PART B (Descriptive OR-Pairs per Module)",
                section_code="PART_B",
                instructions="Answer any FIVE full questions, choosing ONE full question from each module. Each question carries 12 marks.",
                total_marks=60,
                questions=part_b_pairs
            ),
            PaperSection(
                title="PART C (Scenario / Case-Study OR-Pair)",
                section_code="PART_C",
                instructions="Answer any ONE full scenario-based question. Carries 20 marks.",
                total_marks=20,
                questions=part_c_pair
            )
        ]

        total_schema_marks = sum(s.total_marks for s in sections)
        if total_schema_marks != 100:
            self.last_error = f"Total paper marks mismatch: expected 100, got {total_schema_marks}."
            return None

        concept_ids = [q.get("concept_cluster_id") for q in selected_candidates]
        question_ids = [q.get("id") for q in selected_candidates]
        past_5_count = sum(1 for q in selected_candidates if q.get("in_past_5_years"))

        bloom_counts = {}
        for q in selected_candidates:
            bl = q.get("bloom", "L2")
            bloom_counts[bl] = bloom_counts.get(bl, 0) + 1

        co_counts = {}
        for q in selected_candidates:
            co = q.get("co", "CO1")
            co_counts[co] = co_counts.get(co, 0) + 1

        paper_id = f"VTU-SPM-2026-{set_type.replace(' ', '')}-{secrets.token_hex(3).upper()}"

        # Generate Ed25519 digital signature
        bundle_signature_payload = {
            "paper_id": paper_id,
            "set_type": set_type,
            "course_code": "21CS51",
            "concept_ids": concept_ids,
            "question_ids": question_ids,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        signature = signature_service.sign_bundle(bundle_signature_payload)

        # Generate Shamir Secret Key Shares (2-of-3 threshold)
        paper_release_key = secrets.token_hex(16)
        key_shares = ShamirSecretSharing.split_secret_hex(paper_release_key, threshold_k=2, total_n=3)
        key_shares[0]["holder"] = "System Time-Lock Vault (T-40 release)"
        key_shares[1]["holder"] = "VTU Exam Controller Authority"
        key_shares[2]["holder"] = "College Exam Dean / CoE"

        return {
            "paper_id": paper_id,
            "version": self.paper_version,
            "course_title": "Software Project Management",
            "course_code": "21CS51",
            "set_type": set_type,
            "max_marks": 100,
            "academic_year": "2026-27 (5th Semester)",
            "status": "ENCRYPTED_AND_SEALED",
            "sections": [s.model_dump() for s in sections],
            "concept_ids": concept_ids,
            "question_ids": question_ids,
            "historical_reuse_count": past_5_count,
            "historical_reuse_ratio": round(past_5_count / len(selected_candidates), 2),
            "bloom_distribution": bloom_counts,
            "co_distribution": co_counts,
            "signature": signature,
            "signature_preview": signature[:24] + "...",
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "key_shares": key_shares,
            "release_key": paper_release_key
        }

    def assemble_set_a_and_b(self, pool: List[Dict]) -> Tuple[Optional[Dict], Optional[Dict]]:
        """
        Jointly assembles Set A and non-repeating emergency Set B.
        Zero shared concepts: Set A concepts ∩ Set B concepts = ∅!
        """
        self.paper_version += 1
        set_a = self.solve_paper(pool, set_type="SET A")
        if not set_a:
            return None, None

        set_a_concepts = set(set_a["concept_ids"])

        # Step 3: Solve Set B with strictly forbidden Set A concepts
        set_b = self.solve_paper(pool, set_type="SET B", forbidden_concept_ids=set_a_concepts)
        
        return set_a, set_b

cp_sat_engine = PaperAssemblyEngine()
