# Stage 03: Dedup & Calibrate Engine (`Dedup-Calibrate-Engine`)

Standalone implementation of **Stage 03 (Dedup & Calibrate)** for **PrashnaKavach** (`21CS51` Software Project Management), built to match `Tasks/Arsh.md` and `Tasks/task.md`.

## Folder Structure
```text
Dedup-Calibrate-Engine/
├── README.md                 # Master plan & integration guide
├── schemas.py                # Owned `questions` DB column contracts & constants
├── dedup_engine.py           # Hybrid word+char TF-IDF cosine paraphrase clustering
├── difficulty_calibrator.py  # Raw difficulty + per-setter z-score with shrinkage
└── test_stage03.py           # Unit tests (pytest)
```

## Owned `questions` Table Columns
| Column | Type | Meaning |
| :--- | :--- | :--- |
| `concept_cluster_id` | `str` | Shared cluster ID for paraphrases (e.g. `CONCEPT-101`) |
| `cluster_size` | `int` | Number of questions in this concept cluster |
| `is_duplicate_cluster` | `bool` | `True` if `cluster_size > 1` |
| `raw_difficulty` | `float` | Text + Bloom + Marks score in `[1.0, 5.0]` |
| `calibrated_difficulty` | `float` | Per-setter normalized score in `[1.0, 5.0]` |
| `z_score` | `float` | Per-setter z-score (`setter_z_score`) |
| `difficulty_label` | `str` | `EASY` (`< 2.3`), `MEDIUM` (`2.3–3.7`), `HARD` (`>= 3.7`) |

## Running Tests
From the repository root:
```powershell
.\backend\.venv\Scripts\python.exe -m pytest Dedup-Calibrate-Engine\test_stage03.py -v
```
