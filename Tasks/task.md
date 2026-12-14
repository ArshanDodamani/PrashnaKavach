# PrashnaKavach — 4-Person Module Task Split & Master Spec

> **Project:** PrashnaKavach (5th Sem CSE Mini Project · KLS GIT, Belagavi · Guide: Prof. Pavan Korlahalli)  
> **Pilot Subject:** `21CS51` — Software Project Management (5 Modules, `CO1–CO5`, `PO1–PO12`)  
> **Scope:** Stages **01–04** *(Stage 05: Just-in-time release is excluded from this split)*.  
> **Workflow:** Each member develops in their own **separate folder** using the exact DB schemas and Python interfaces below so all 4 folders merge cleanly.

---

## Team Assignment

| Stage | Module | Owner | Task File | Core Tech |
| :--- | :--- | :--- | :--- | :--- |
| **01** | **Ingest & Encrypt** | **Arshan** | [Arshan.md](./Arshan.md) | AES-256-GCM (DEK/KEK), SQLite/SQLAlchemy, Text Normalization |
| **02** | **Quality Gate** | **Taha** | [Taha.md](./Taha.md) | `pyspellchecker` NLP, Syllabus Versioning, Bloom (L1–L6), CO/PO Tags |
| **03** | **Dedup & Calibrate** | **Arsh** | [Arsh.md](./Arsh.md) | TF-IDF / SBERT Cosine Paraphrase Clustering, Per-Setter Z-Score |
| **04** | **Fair Assembly** | **Maaz** | [Maaz.md](./Maaz.md) | Google OR-Tools CP-SAT, VTU 3-Part Schema, Set A & Disjoint Set B, Checker Mode |

---

## Target Design Metrics (Slide 8)

- **0** repeated concepts per paper ($\sum_{i \in \text{Cluster}_c} x_i \le 1$)
- **$\le 20\%$** questions reused from past 5 years
- **$\text{Set A} \cap \text{Set B} = \emptyset$** (zero shared concepts)
- **$\ge 0.85$** paraphrase detection F1
- **$< 60\text{ s}$** assembly latency per paper set
- **None** (zero plaintext) visible to DB admins on disk

---

## Complete SQLite / SQLAlchemy Database Schema

All 4 modules share these exact table definitions (from `backend/app/db/models.py`):

### 1. `questions` Table (Zero Plaintext on Disk)
| Column | Type | Constraints / Default | Description |
| :--- | :--- | :--- | :--- |
| `id` | `String` | `PRIMARY KEY` | e.g. `SPM-Q001` |
| `module_no` | `Integer` | `NOT NULL, INDEX` | `1` to `5` |
| `marks` | `Integer` | `NOT NULL` | `2`, `6`, `8`, `10`, `12`, `16`, `20` |
| `co` | `String` | `NOT NULL` | `CO1`–`CO5` |
| `bloom` | `String` | `NOT NULL` | `L1`–`L6` |
| `setter_id` | `String` | `NOT NULL` | e.g. `SETTER_SHARMA` |
| `concept_cluster_id` | `String` | `default=""` | e.g. `CONCEPT-101` (from Stage 03) |
| `cluster_size` | `Integer` | `default=1` | Count of paraphrases in cluster |
| `is_duplicate_cluster` | `Boolean` | `default=False` | `True` if `cluster_size > 1` |
| `raw_difficulty` | `Float` | `default=3.0` | `1.0`–`5.0` |
| `calibrated_difficulty` | `Float` | `default=3.0` | Per-setter normalized `1.0`–`5.0` |
| `z_score` | `Float` | `default=0.0` | Per-setter z-score |
| `difficulty_label` | `String` | `default="MEDIUM"` | `EASY` / `MEDIUM` / `HARD` |
| `in_past_5_years` | `Boolean` | `default=False` | Past 5-year exam flag |
| `past_years_appeared` | `JSON` | `default=[]` | e.g. `[2021, 2023]` |
| `encrypted_ciphertext` | `Text` | `NOT NULL` | Base64 AES-256-GCM ciphertext |
| `encrypted_nonce` | `Text` | `NOT NULL` | Base64 96-bit data nonce |
| `encrypted_wrapped_dek` | `Text` | `NOT NULL` | Base64 KEK-wrapped DEK |
| `encrypted_dek_nonce` | `Text` | `NOT NULL` | Base64 96-bit DEK wrap nonce |
| `created_at` | `DateTime` | `default=utcnow` | Ingestion timestamp |

### 2. `papers` Table
| Column | Type | Constraints / Default | Description |
| :--- | :--- | :--- | :--- |
| `paper_id` | `String` | `PRIMARY KEY` | e.g. `VTU-SPM-2026-SETA-A1B2C3` |
| `set_type` | `String` | `NOT NULL` | `SET A` or `SET B` |
| `course_code` | `String` | `default="21CS51"` | Course code |
| `course_title` | `String` | `default="Software Project Management"` | Course title |
| `max_marks` | `Integer` | `default=100` | Total marks (`20 + 60 + 20`) |
| `academic_year` | `String` | `default="2026-27"` | Academic year |
| `status` | `String` | `default="ENCRYPTED_AND_SEALED"` | Paper lifecycle status |
| `payload_json` | `Text` | `NOT NULL` | Full 3-part paper JSON |
| `created_at` | `DateTime` | `default=utcnow` | Generation timestamp |

### 3. `users` Table
| Column | Type | Constraints / Default | Description |
| :--- | :--- | :--- | :--- |
| `id` | `String` | `PRIMARY KEY` | `USR-001`, `USR-002`, `USR-003` |
| `email` | `String` | `UNIQUE, NOT NULL, INDEX` | Login email |
| `name` | `String` | `NOT NULL` | Display name |
| `password_hash` | `String` | `NOT NULL` | Bcrypt hash |
| `role` | `String` | `NOT NULL` | `CONTROLLER`, `SETTER`, `DEAN` |
| `institution` | `String` | `default=""` | University / College |
| `college_code` | `String` | `default=""` | e.g. `2GI` |
| `college_name` | `String` | `default=""` | Center name |
| `totp_secret` | `String` | `NOT NULL` | Base32 TOTP secret |
| `created_at` | `DateTime` | `default=utcnow` | Creation timestamp |

### 4. `audit_log` Table
| Column | Type | Constraints / Default | Description |
| :--- | :--- | :--- | :--- |
| `id` | `Integer` | `PRIMARY KEY, AUTOINCREMENT` | Row ID |
| `block_index` | `Integer` | `NOT NULL` | Chain index (`0, 1, 2...`) |
| `timestamp` | `String` | `NOT NULL` | UTC ISO-8601 |
| `actor` | `String` | `NOT NULL` | User / System ID |
| `role` | `String` | `NOT NULL` | `CONTROLLER`, `SETTER`, `DEAN`, `SYSTEM` |
| `action` | `String` | `NOT NULL` | Event action name |
| `details_json` | `Text` | `default="{}"` | Canonical JSON (`sort_keys=True, separators=(",", ":")`) |
| `prev_hash` | `String` | `NOT NULL` | Previous SHA-256 hex |
| `block_hash` | `String` | `NOT NULL` | Current SHA-256 hex |

### 5. `exam_state` Table
| Column | Type | Constraints / Default | Description |
| :--- | :--- | :--- | :--- |
| `id` | `Integer` | `PRIMARY KEY, default=1` | Singleton row |
| `course_code` | `String` | `default="21CS51"` | Course code |
| `exam_date` | `String` | `default="2026-12-18"` | Exam date |
| `exam_time` | `String` | `default="14:00:00"` | Exam time |
| `active_released_set` | `String` | `default="SET A"` | `SET A` or `SET B` |
| `is_set_a_revoked` | `Boolean` | `default=False` | Set A revocation flag |
| `leak_alert_active` | `Boolean` | `default=False` | Emergency banner flag |
| `leak_report_json` | `Text` | `default="null"` | Two-person leak report JSON |

---

## Merge Instructions
1. Each member creates their own folder (`stage01_ingest_encrypt/`, `stage02_quality_gate/`, `stage03_dedup_calibrate/`, `stage04_fair_assembly/`) and implements the exact Python class/method signatures and DB columns listed in their `.md` file.
2. Each member writes and passes their own `pytest` file (`test_stage01.py` .. `test_stage04.py`).
3. At merge time, Maaz wires the 4 packages into `backend/app/` (`db/`, `security/`, `nlp/`, `assembly/`) with zero schema mismatches.
