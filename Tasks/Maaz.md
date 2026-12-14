# Stage 04: Fair Assembly — **Maaz**

> **Pipeline Stage:** `04 · Fair assembly` — *Pattern, CO coverage and 5-year freshness (`OR-Tools CP-SAT`)*  
> **Development Mode:** Build in your own separate folder `stage04_fair_assembly/` and verify with `pytest` before merging.

---

## 1. Folder Structure & Dependencies
```text
stage04_fair_assembly/
├── __init__.py
├── models.py          # Pydantic schemas (PaperSection, GeneratedPaper, AssemblyRequest)
├── cp_sat_solver.py   # OR-Tools CP-SAT solver for Set A & disjoint Set B
├── checker_mode.py    # Institution Checker Mode (draft paper audit)
└── test_stage04.py    # Unit tests
```
**Required Python packages:** `ortools>=9.8.0`, `pydantic>=2.6.0`, `pytest>=8.0.0`

---

## 2. Database Table Owned (`papers` Table) & VTU 3-Part Schema

### `papers` Table (`models.py`)
| Column | Type | Notes |
| :--- | :--- | :--- |
| `paper_id` | `String` (PK) | `VTU-SPM-2026-SETA-{HEX}` / `SETB-{HEX}` |
| `set_type` | `String` | `"SET A"` or `"SET B"` |
| `course_code` | `String` | `"21CS51"` |
| `course_title` | `String` | `"Software Project Management"` |
| `max_marks` | `Integer` | `100` |
| `academic_year` | `String` | `"2026-27"` |
| `status` | `String` | `"ENCRYPTED_AND_SEALED"` |
| `payload_json` | `Text` | Serialized `GeneratedPaper` JSON (3 sections, 22 questions) |
| `created_at` | `DateTime` | Timestamp |

### VTU 3-Part 100-Mark Paper Pattern (Slide 2)
| Section | `section_code` | Question Count | Marks per Q | Total Marks |
| :--- | :--- | :--- | :--- | :--- |
| **Part A** | `PART_A` | 10 compulsory (2 per module, M1–M5) | 2M | **20M** |
| **Part B** | `PART_B` | 10 questions = 5 OR-pairs (1 pair/module, M1–M5) | 12M | **60M** |
| **Part C** | `PART_C` | 2 questions = 1 scenario OR-pair | 20M | **20M** |
| **Total** | — | **22 questions** | — | **100M** |

---

## 3. Step-by-Step Implementation Instructions

### Step 1: CP-SAT Constraint Model (`cp_sat_solver.py`)
For each candidate question `i` in the pool (excluding `forbidden_concept_ids`):
- Create 4 boolean decision variables:
  - `a[i]` (Part A, allowed only if `marks <= 4`)
  - `b[i]` (Part B, allowed only if `marks >= 6`)
  - `c[i]` (Part C, allowed only if `marks >= 8`)
  - `x[i]` with `x[i] == a[i] + b[i] + c[i]` and `a[i] + b[i] + c[i] <= 1`
- Enforce hard constraints:
  1. **Module & Section Counts:** For `m in 1..5`: `sum(a[i] for i in mod[m]) == 2`, `sum(b[i] for i in mod[m]) == 2`; and `sum(c) == 2`; `sum(x) == 22`.
  2. **Zero Repeated Concepts:** `sum(x[i] for i in concept_groups[cid]) <= 1` for every `concept_cluster_id`.
  3. **5-Year Freshness Cap:** `sum(x[i] for i in history_indices) <= int(22 * max_historical_reuse)` (default `0.20` -> max `4` reused questions) as a hard constraint when enough fresh questions exist.
  4. **CO Coverage & Bloom Balance:** At least 2 questions per `CO1–CO5`; balanced L1–L2 (`>= 4`), L3–L4 (`>= 4`), L5–L6 (`>= 1`).
  5. **Setter Fairness Cap:** Max 8 questions per `setter_id`.
- Pre-check per-module counts before solving and set `self.last_error` with a clear message if the pool lacks feasible combinations.
- Validate final assembled sections sum to `100` marks across `22` questions.

### Step 2: Joint Set A + Disjoint Set B (`assemble_set_a_and_b`)
1. Increment `paper_version`.
2. Solve **Set A** (`solve_paper(pool, set_type="SET A")`).
3. Extract `set_a_concepts = set(set_a["concept_ids"])` and solve **Set B** with `forbidden_concept_ids=set_a_concepts` so $\text{Set A} \cap \text{Set B} = \emptyset$.

### Step 3: Institution Checker Mode (`checker_mode.py`)
- Implement `audit_draft_paper(questions: list[dict]) -> dict` returning:
  - `total_questions`, `module_distribution`, `bloom_distribution`
  - `all_modules_covered` (True iff Modules 1–5 each have `>= 1` question)
  - `has_repeated_concepts`, `repeated_concepts`
  - `passed_vtu_audit` (`all_modules_covered and not has_repeated_concepts`)

---

## 4. Verification Checklist (`test_stage04.py`)
- [ ] Set A and Set B each have 3 sections (`20M + 60M + 20M = 100M`) and `22` questions.
- [ ] Zero duplicate `concept_cluster_id` inside Set A or Set B.
- [ ] `set(set_a["concept_ids"]).intersection(set(set_b["concept_ids"])) == set()`.
- [ ] `historical_reuse_ratio <= 0.20` when fresh pool is sufficient.
- [ ] `last_error` is populated cleanly when pool is intentionally too small.
- [ ] Checker Mode detects missing modules and repeated concepts.
