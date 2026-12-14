# Stage 02: Quality Gate — **Taha**

> **Pipeline Stage:** `02 · Quality gate` — *Spelling, syllabus version, Bloom and CO tags (`pyspellchecker, Classifier`)*  
> **Development Mode:** Build in your own separate folder `stage02_quality_gate/` and verify with `pytest` before merging.

---

## 1. Folder Structure & Dependencies
```text
stage02_quality_gate/
├── __init__.py
├── syllabus_data.py       # 21CS51 (SPM) 5-module syllabus + keywords + PO map
├── bloom_classifier.py    # Bloom's taxonomy L1–L6 classifier
├── quality_gate.py        # pyspellchecker NLP + syllabus boundary + CO/PO tags
├── syllabus_versioning.py # Syllabus version tracking & re-validation queue
└── test_stage02.py        # Unit tests
```
**Required Python packages:** `pyspellchecker>=0.9.0`, `pytest>=8.0.0`

---

## 2. Domain Data & Database Fields Touched

### `21CS51` Syllabus Structure (`syllabus_data.py`)
5 Modules (`module_no: 1..5`), each with `title`, `co` (`CO1..CO5`), `description`, and `keywords`:
- **Module 1 (`CO1`):** Introduction to SPM & Project Evaluation (`project management`, `npv`, `irr`, `payback period`, `cost-benefit`, `cash flow`, `step wise planning`)
- **Module 2 (`CO2`):** Project Life Cycles & Effort Estimation (`waterfall`, `spiral`, `agile`, `scrum`, `cocomo`, `function point`, `fpa`, `albrecht`, `loc`)
- **Module 3 (`CO3`):** Activity Planning & Sequencing (`wbs`, `cpm`, `critical path`, `pert`, `precedence`, `forward pass`, `backward pass`, `slack`, `float`)
- **Module 4 (`CO4`):** Risk Management & Resource Allocation (`risk management`, `risk mitigation`, `disaster recovery`, `risk`, `rrl`, `resource allocation`, `resource smoothing`, `resource leveling`)
- **Module 5 (`CO5`):** Monitoring, Control & Managing People (`earned value analysis`, `eva`, `cpi`, `spi`, `oldham-hackman`, `maslow`, `herzberg`, `team structure`)

### Fields Supplied to `questions` Table
Your module produces/validates these fields before Stage 01 seals the question:
- `co` (`CO1`–`CO5`), `po_tags` (`PO1`–`PO12`), `bloom` (`L1`–`L6`), `clean_text`
- `needs_revalidation` (boolean flag when `syllabus_version` changes)

---

## 3. Step-by-Step Implementation Instructions

### Step 1: Statistical NLP Spellchecker (`quality_gate.py`)
- Initialize `SpellChecker(language="en")` from `pyspellchecker`.
- Dynamically load technical/domain words from `SPM_SYLLABUS` keywords + standard CS acronyms (`cocomo`, `wbs`, `cpm`, `pert`, `fpa`, `npv`, `irr`, `eva`, `cpi`, `spi`, `rrl`, `sdlc`, `vtu`, `albrecht`, `boehm`, `oldham`, `hackman`).
- In `check_spelling_and_grammar(text: str) -> dict`:
  1. Extract alphabetic tokens (`len >= 2`), skipping all-caps acronyms (e.g., `WBS`, `NPV`).
  2. Run `spell.unknown(candidate_tokens)` and get `spell.correction(t)` for each misspelled word. **Do not hardcode typo lists.**
  3. Validate grammar/format: length `>= 15` chars, ends with `?` or `.`, no repeated punctuation (`??`, `!!`), no consecutive duplicate words (`the the`).
  4. Return `{"passed": bool, "typos": [{"typo": ..., "suggestion": ...}], "warnings": [...], "clean_text": ...}`.

### Step 2: Syllabus Boundary & Versioning (`syllabus_versioning.py`)
- `validate_syllabus_match(text, syllabus_modules, target_module)`: match keywords per module, rank by `match_score`, verify `in_syllabus` and `is_target_consistent = (target_module == matched_module)`.
- `update_syllabus_version(version: str, modules: list[dict] | None)`: bump `syllabus_version` (e.g. `"2026.2"`), mark all existing bank question IDs as `needs_revalidation = True`.
- `revalidate_question_bank(questions: list[dict])`: re-run syllabus check on all questions, clear `needs_revalidation` for passing questions, and return `{total_checked, passed_count, flagged_count, flagged_question_ids}`.

### Step 3: Bloom Classifier & CO/PO Mapping (`bloom_classifier.py`)
- Classify into `L1` (Remember), `L2` (Understand), `L3` (Apply), `L4` (Analyze), `L5` (Evaluate), `L6` (Create) using action-verb matching + confidence score.
- Map default `CO` (`f"CO{module_no}"`) and `PO` tags (`MODULE_PO_MAP[module_no]`), allowing setter overrides.
- Expose `run_full_quality_check(text, module_no, syllabus_modules, co=None, po_tags=None) -> dict` and gate ingestion on `can_ingest = quality_gate["passed"] and max_similarity <= 0.88` (combining with Stage 03).

---

## 4. Verification Checklist (`test_stage02.py`)
- [ ] `pyspellchecker` catches arbitrary typos (`teh`, `fet`, `softare`, `managment`) and generates `clean_text`.
- [ ] Off-topic or wrong-module questions return `in_syllabus: False` or `is_target_consistent: False`.
- [ ] Bloom classifier correctly distinguishes `L1` ("Define..."), `L2` ("Explain..."), `L3` ("Calculate..."), `L4–L6` ("Compare...", "Formulate...").
- [ ] `update_syllabus_version` marks all questions pending; `revalidate_question_bank` clears valid ones.
