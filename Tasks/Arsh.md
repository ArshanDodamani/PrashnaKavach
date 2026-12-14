# Stage 03: Dedup & Calibrate — **Arsh**

> **Pipeline Stage:** `03 · Dedup & calibrate` — *Paraphrase clusters and per-setter difficulty (`SBERT / TF-IDF Cosine, z-score`)*  
> **Development Mode:** Build in your own separate folder `stage03_dedup_calibrate/` and verify with `pytest` before merging.

---

## 1. Folder Structure & Dependencies
```text
stage03_dedup_calibrate/
├── __init__.py
├── dedup_engine.py           # Paraphrase similarity & concept cluster assignment
├── difficulty_calibrator.py  # Raw difficulty + per-setter z-score normalization
└── test_stage03.py           # Unit tests
```
**Required Python packages:** `scikit-learn>=1.4.0`, `numpy>=1.26.0`, `pytest>=8.0.0` *(optional: `sentence-transformers` for SBERT)*

---

## 2. Database Columns Owned (`questions` Table)

Your module computes and populates these exact columns in `questions`:
| Column | Type | Meaning |
| :--- | :--- | :--- |
| `concept_cluster_id` | `String` | Shared cluster ID for paraphrases (e.g., `CONCEPT-101`) |
| `cluster_size` | `Integer` | Number of questions in this concept cluster |
| `is_duplicate_cluster` | `Boolean` | `True` if `cluster_size > 1` |
| `raw_difficulty` | `Float` | Text + Bloom + Marks score in `[1.0, 5.0]` |
| `calibrated_difficulty` | `Float` | Per-setter normalized score in `[1.0, 5.0]` |
| `z_score` | `Float` | `setter_z_score` (saved to DB) |
| `difficulty_label` | `String` | `EASY` (`< 2.3`), `MEDIUM` (`2.3–3.7`), `HARD` (`>= 3.7`) |

---

## 3. Step-by-Step Implementation Instructions

### Step 1: Semantic Paraphrase & Concept Clustering (`dedup_engine.py`)
1. Vectorize question texts within each `module_no` using hybrid word + character n-gram TF-IDF (`TfidfVectorizer(ngram_range=(1, 2))` or SBERT embeddings) and compute pairwise `cosine_similarity`.
2. Cluster questions whose similarity exceeds threshold (e.g., `>= 0.55` for clustering, `> 0.88` for blocking near-exact duplicates on ingest).
3. Assign each cluster a deterministic ID (`CONCEPT-{module_no}{cluster_idx:02d}`), `cluster_size`, and `is_duplicate_cluster`.
4. Implement:
   - `cluster_questions(question_bank: list[dict]) -> list[dict]`
   - `check_new_question_duplicates(new_question: str, module_no: int, existing_bank: list[dict]) -> dict` returning:
     ```python
     {
         "has_duplicate": bool,
         "max_similarity": float,
         "matches": [{"id": ..., "text": ..., "similarity": ..., "concept_cluster_id": ...}]
     }
     ```

### Step 2: Raw & Per-Setter Difficulty Calibration (`difficulty_calibrator.py`)
1. `estimate_raw_difficulty(text: str, bloom_level: str, marks: int) -> float`:
   - Combine `BLOOM_BASE_DIFFICULTY` (`L1: 1.5, L2: 2.5, L3: 3.5, L4: 4.0, L5: 4.5, L6: 4.8`), word length factor, and marks factor, clipped to `[1.0, 5.0]`.
2. `calibrate_bank(question_bank: list[dict]) -> list[dict]`:
   - Compute `global_mean` and `global_std` across the bank.
   - Group questions by `setter_id`.
   - **Small-sample shrinkage:** If a setter has `n < 3` questions, shrink their mean/std toward global stats (`weight = n / 3.0`) so 1–2 question setters never divide by zero or get extreme z-scores.
   - Compute both:
     - `raw_z_score = (raw - global_mean) / global_std` and `raw_difficulty_label`
     - `setter_z_score = (raw - setter_mean) / setter_std`
     - `calibrated_difficulty = clip(3.0 + setter_z_score * 0.8, 1.0, 5.0)` and `difficulty_label`
3. `calibrate_single_question(text, bloom_level, marks, setter_id, existing_bank) -> dict`:
   - Used during live authoring (`POST /api/questions/validate`) to return both raw and per-setter normalized metrics.

---

## 4. Verification Checklist (`test_stage03.py`)
- [ ] Paraphrased questions in the same module share the same `concept_cluster_id`.
- [ ] Distinct topics get distinct `concept_cluster_id`s.
- [ ] `check_new_question_duplicates` flags high similarity (`> 0.88`) so Stage 02/ingest can block it.
- [ ] `calibrate_bank` returns `raw_z_score`, `setter_z_score`, and `calibrated_difficulty` in `[1.0, 5.0]` even for setters with only 1 question.
