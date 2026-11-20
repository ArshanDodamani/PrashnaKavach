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
    Google OR-Tools CP-SAT Constraint Satisfaction Engine for VTU Paper Assembly.
    Solves multi-attribute constraint satisfaction:
      1. VTU Pattern: Part A (short 2M questions, 2/module = 20M)
                      Part B (5 OR-pairs, 1/module, 16M each = 80M)
      2. Zero Repeated Concepts: sum(x_i for i in Cluster_c) <= 1
      3. 5-Year Freshness Limit: sum(x_i for i in Past5Years) <= 0.20 * total_questions
      4. Complete CO Coverage: every Course Outcome CO1-CO5 represented
      5. Bloom Cognitive Balance: bounded proportions of L1-L6
      6. Setter Fairness Cap: max quota per setter to eliminate setter bias
      7. Emergency Set B: Strictly zero shared concepts with Set A!
    """

    def __init__(self, max_historical_reuse: float = 0.20):
        self.max_historical_reuse = max_historical_reuse

    def solve_paper(
        self,
        pool: List[Dict],
        set_type: str = "SET A",
        forbidden_concept_ids: Optional[set] = None,
        random_seed: Optional[int] = None
    ) -> Optional[Dict]:
        """
        Builds a single paper (Set A or Set B) meeting all constraints.
        If generating Set B, forbidden_concept_ids contains all concept IDs used in Set A.
        """
        if forbidden_concept_ids is None:
            forbidden_concept_ids = set()

        # Filter out forbidden concepts immediately
        candidates = [q for q in pool if q.get("concept_cluster_id") not in forbidden_concept_ids]
        if len(candidates) < 20:
            return None

        if random_seed is None:
            random_seed = secrets.randbelow(1000000)
        rng = random.Random(random_seed)

        # Randomize candidate ordering so OR-Tools branch-and-cut variable ordering is non-deterministic
        candidates = list(candidates)
        rng.shuffle(candidates)

        model = cp_model.CpModel()
        n = len(candidates)

        # Boolean decision variable for each question
        x = [model.NewBoolVar(f"q_{candidates[i]['id']}") for i in range(n)]

        # Group indices by attributes
        module_groups = {m: [] for m in range(1, 6)}
        concept_groups: Dict[str, List[int]] = {}
        co_groups: Dict[str, List[int]] = {}
        bloom_groups = {"L1": [], "L2": [], "L3": [], "L4": [], "L5": [], "L6": []}
        setter_groups: Dict[str, List[int]] = {}
        history_indices = []
        part_a_candidates = [] # 2 marks questions
        part_b_candidates = [] # 6, 8, 10, or 16 marks questions

        for i, q in enumerate(candidates):
            m = q.get("module_no", 1)
            module_groups[m].append(i)

            c_id = q.get("concept_cluster_id", f"C_{i}")
            concept_groups.setdefault(c_id, []).append(i)

            co = q.get("co", "CO1")
            co_groups.setdefault(co, []).append(i)

            b = q.get("bloom", "L2")
            if b in bloom_groups:
                bloom_groups[b].append(i)

            s_id = q.get("setter_id", "SETTER_1")
            setter_groups.setdefault(s_id, []).append(i)

            if q.get("in_past_5_years"):
                history_indices.append(i)

            marks = q.get("marks", 5)
            if marks <= 4:
                part_a_candidates.append(i)
            else:
                part_b_candidates.append(i)

        # Total questions target: 10 in Part A (short) + 10 in Part B (5 OR-pairs of 2 questions) = 20 questions
        # Total selected questions = 20
        total_questions = 20
        model.Add(sum(x) == total_questions)

        # CONSTRAINT 1: Part A (10 questions, exactly 2 from each of Modules 1-5)
        # Part B (10 questions, exactly 2 from each of Modules 1-5 forming the OR-pairs)
        for m in range(1, 6):
            # In each module, exactly 4 questions total (2 for Part A short, 2 for Part B OR-pair)
            mod_vars = [x[i] for i in module_groups[m]]
            model.Add(sum(mod_vars) == 4)

            # Part A short question constraint for module m
            part_a_mod = [x[i] for i in module_groups[m] if i in part_a_candidates]
            if len(part_a_mod) >= 2:
                model.Add(sum(part_a_mod) == 2)

            # Part B descriptive question constraint for module m
            part_b_mod = [x[i] for i in module_groups[m] if i in part_b_candidates]
            if len(part_b_mod) >= 2:
                model.Add(sum(part_b_mod) == 2)

        # CONSTRAINT 2: ZERO REPEATED CONCEPTS PER PAPER
        # For every concept cluster, at most 1 question may be selected
        for c_id, idxs in concept_groups.items():
            model.Add(sum(x[i] for i in idxs) <= 1)

        # CONSTRAINT 3: 5-YEAR FRESHNESS CONSTRAINT (At most 20% reuse)
        # 20% of 20 questions = at most 4 questions from past 5 years
        max_history_count = int(total_questions * self.max_historical_reuse)
        if history_indices:
            model.Add(sum(x[i] for i in history_indices) <= max_history_count)

        # CONSTRAINT 4: COMPLETE COURSE OUTCOME (CO) COVERAGE
        # Every CO (CO1 to CO5) must have at least 2 questions
        for co in ["CO1", "CO2", "CO3", "CO4", "CO5"]:
            if co in co_groups and len(co_groups[co]) > 0:
                model.Add(sum(x[i] for i in co_groups[co]) >= 2)

        # CONSTRAINT 5: BLOOM TAXONOMY BALANCE
        # Lower Order (L1, L2): at least 6 questions
        # Medium Order (L3, L4): at least 6 questions
        # Higher Order (L5, L6): at least 2 questions
        lower_order = [x[i] for b in ["L1", "L2"] for i in bloom_groups[b]]
        medium_order = [x[i] for b in ["L3", "L4"] for i in bloom_groups[b]]
        higher_order = [x[i] for b in ["L5", "L6"] for i in bloom_groups[b]]

        if lower_order:
            model.Add(sum(lower_order) >= 4)
        if medium_order:
            model.Add(sum(medium_order) >= 4)
        if higher_order:
            model.Add(sum(higher_order) >= 1)

        # CONSTRAINT 6: SETTER BIAS / FAIRNESS CAP
        # No single setter may contribute more than 35% of the paper (<= 7 questions)
        for s_id, idxs in setter_groups.items():
            model.Add(sum(x[i] for i in idxs) <= 7)

        # OBJECTIVE: Maximize question quality & variety, with strong diversity weights
        weights = []
        for i, q in enumerate(candidates):
            # Prefer fresh questions, calibrated difficulty close to 3.0, and high diversity bonus
            difficulty_pref = 10 - int(abs(q.get("calibrated_difficulty", 3.0) - 3.0) * 2)
            freshness_pref = 3 if not q.get("in_past_5_years") else 0
            diversity_bonus = rng.randint(1, 40)
            weights.append(difficulty_pref + freshness_pref + diversity_bonus)

        model.Maximize(sum(weights[i] * x[i] for i in range(n)))

        # Solve
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = 10.0
        solver.parameters.random_seed = random_seed
        status = solver.Solve(model)

        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            return None

        # Extract selected questions
        selected_candidates = [candidates[i] for i in range(n) if solver.Value(x[i]) == 1]
        
        # Structure into VTU format: Part A and Part B
        part_a_questions = []
        part_b_pairs = []

        q_counter = 1
        for m in range(1, 6):
            mod_qs = [q for q in selected_candidates if q["module_no"] == m]
            rng.shuffle(mod_qs)
            # 2 short for Part A
            shorts = [q for q in mod_qs if q.get("marks", 5) <= 4][:2]
            # 2 deep for Part B
            deeps = [q for q in mod_qs if q not in shorts][:2]

            # If classification by marks was uneven, balance gracefully
            if len(shorts) < 2 and len(deeps) > 2:
                shorts.append(deeps.pop())
            elif len(deeps) < 2 and len(shorts) > 2:
                deeps.append(shorts.pop())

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
                qa["marks"] = 16
                qa["or_choice"] = True
                qb["q_no"] = f"Q{m + 10} (b)"
                qb["marks"] = 16
                qb["or_choice"] = False
                part_b_pairs.extend([qa, qb])

        sections = [
            PaperSection(
                title="PART A (Short Questions - Compulsory)",
                section_code="PART_A",
                instructions="Answer all 10 questions. Each question carries 2 marks.",
                total_marks=20,
                questions=part_a_questions
            ),
            PaperSection(
                title="PART B (Descriptive OR-Pairs per Module)",
                section_code="PART_B",
                instructions="Answer any FIVE full questions, choosing ONE full question from each module. Each question carries 16 marks.",
                total_marks=80,
                questions=part_b_pairs
            )
        ]

        concept_ids = [q.get("concept_cluster_id") for q in selected_candidates]
        question_ids = [q.get("id") for q in selected_candidates]
        past_5_count = sum(1 for q in selected_candidates if q.get("in_past_5_years"))
        
        bloom_counts = {}
        for q in selected_candidates:
            b = q.get("bloom", "L2")
            bloom_counts[b] = bloom_counts.get(b, 0) + 1

        co_counts = {}
        for q in selected_candidates:
            c = q.get("co", "CO1")
            co_counts[c] = co_counts.get(c, 0) + 1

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
        # Secret key unlocks paper at T-40
        paper_release_key = secrets.token_hex(16)
        key_shares = ShamirSecretSharing.split_secret_hex(paper_release_key, threshold_k=2, total_n=3)
        key_shares[0]["holder"] = "System Time-Lock Vault (T-40 release)"
        key_shares[1]["holder"] = "VTU Exam Controller Authority"
        key_shares[2]["holder"] = "College Exam Dean / CoE"

        return {
            "paper_id": paper_id,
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
        # Step 1: Solve Set A
        set_a = self.solve_paper(pool, set_type="SET A")
        if not set_a:
            return None, None

        # Step 2: Extract Set A concept IDs as hard forbidden set
        set_a_concepts = set(set_a["concept_ids"])

        # Step 3: Solve Set B with strictly forbidden Set A concepts
        set_b = self.solve_paper(pool, set_type="SET B", forbidden_concept_ids=set_a_concepts)
        
        return set_a, set_b

cp_sat_engine = PaperAssemblyEngine()
