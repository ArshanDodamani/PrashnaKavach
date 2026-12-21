# Stage 01: Ingest & Encrypt — **Arshan**

> **Pipeline Stage:** `01 · Ingest & encrypt` — *Clean, normalise and seal every question (`AES-256-GCM`)*  
> **Development Mode:** Build in your own separate folder `stage01_ingest_encrypt/` and verify with `pytest` before merging.

---

## 1. Folder Structure & Dependencies
```text
stage01_ingest_encrypt/
├── __init__.py
├── normalizer.py           # Text cleaning & unicode/whitespace normalization
├── envelope_encryption.py  # AES-256-GCM DEK + KEK wrapping (NIST SP 800-38D)
├── models.py               # SQLAlchemy ORM tables (SQLite)
├── data_store.py           # Ingest, decrypt-in-RAM, and DB Admin masked view
└── test_stage01.py         # Unit & integration tests
```
**Required Python packages:** `cryptography>=42.0.0`, `sqlalchemy>=2.0.0`, `pytest>=8.0.0`

---

## 2. Exact Database Table Structures (`models.py`)

Create SQLite engine (`sqlite:///./prashnakavach.db` with `check_same_thread=False`) and these exact ORM tables:

### `questions` Table (Zero Plaintext on Disk)
```python
class QuestionModel(Base):
    __tablename__ = "questions"

    id = Column(String, primary_key=True)                    # e.g. "SPM-Q001"
    module_no = Column(Integer, nullable=False, index=True)  # 1..5
    marks = Column(Integer, nullable=False)                  # 2, 6, 8, 10, 12, 16, 20
    co = Column(String, nullable=False)                      # "CO1".."CO5"
    bloom = Column(String, nullable=False)                   # "L1".."L6"
    setter_id = Column(String, nullable=False)               # e.g. "SETTER_SHARMA"
    concept_cluster_id = Column(String, default="")          # Filled by Stage 03
    cluster_size = Column(Integer, default=1)                # Filled by Stage 03
    is_duplicate_cluster = Column(Boolean, default=False)    # Filled by Stage 03
    raw_difficulty = Column(Float, default=3.0)              # Filled by Stage 03
    calibrated_difficulty = Column(Float, default=3.0)       # Filled by Stage 03
    z_score = Column(Float, default=0.0)                     # Filled by Stage 03
    difficulty_label = Column(String, default="MEDIUM")      # EASY / MEDIUM / HARD
    in_past_5_years = Column(Boolean, default=False)
    past_years_appeared = Column(JSON, default=list)         # e.g. [2021, 2023]
    # AES-256-GCM Envelope Encryption (NIST SP 800-38D)
    encrypted_ciphertext = Column(Text, nullable=False)
    encrypted_nonce = Column(Text, nullable=False)
    encrypted_wrapped_dek = Column(Text, nullable=False)
    encrypted_dek_nonce = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
```

### `users` & `audit_log` Tables (Used by Ingest & Auth)
- `users`: `id` (PK), `email` (unique), `name`, `password_hash`, `role` (`CONTROLLER`/`SETTER`/`DEAN`), `institution`, `college_code`, `college_name`, `totp_secret`, `created_at`
- `audit_log`: `id` (PK auto), `block_index`, `timestamp`, `actor`, `role`, `action`, `details_json`, `prev_hash`, `block_hash`

---

## 3. Step-by-Step Implementation Instructions

### Step 1: Text Normalization (`normalizer.py`)
Implement `normalize_question_text(text: str) -> str`:
1. Normalize Unicode (`unicodedata.normalize("NFKC", text)`).
2. Replace smart quotes/dashes with standard ASCII equivalents.
3. Collapse repeated whitespace/newlines (`re.sub(r"\s+", " ", text).strip()`).

### Step 2: AES-256-GCM Envelope Encryption (`envelope_encryption.py`)
Implement `EnvelopeEncryptionService`:
- Hold a 32-byte Master **Key Encryption Key (KEK)** (from env `PRASHNAKAVACH_MASTER_KEK` or generated 256-bit key in dev).
- `encrypt_question(plaintext: str, associated_data: str = "") -> dict`:
  1. Generate a fresh 32-byte **Data Encryption Key (DEK)** (`AESGCM.generate_key(bit_length=256)`).
  2. Generate random 12-byte `data_nonce = os.urandom(12)` and encrypt `plaintext.encode("utf-8")` with `AESGCM(dek).encrypt(data_nonce, ..., associated_data.encode("utf-8"))`.
  3. Generate random 12-byte `dek_nonce = os.urandom(12)` and wrap `dek` using `AESGCM(self.master_kek).encrypt(dek_nonce, dek, b"DEK_WRAP")`.
  4. Return base64 strings: `{"ciphertext": ..., "nonce": ..., "wrapped_dek": ..., "dek_nonce": ...}`.
- `decrypt_question(enc_payload: dict, associated_data: str = "") -> str`:
  1. Unwrap `dek` using `AESGCM(self.master_kek)`.
  2. Decrypt `ciphertext` using `AESGCM(dek)` and `associated_data` (`f"q_{q_id}_{module_no}"`).
  3. Return UTF-8 plaintext string (in RAM only; never write to disk).

### Step 3: DataStore & Ingest API (`data_store.py`)
- `add_question(new_q_data: dict) -> dict`:
  1. Normalize `new_q_data["text"]`.
  2. Assign `id = f"SPM-Q{count + 1:03d}"`.
  3. Encrypt with `envelope_crypto.encrypt_question(text, f"q_{new_id}_{module_no}")`.
  4. Persist `QuestionModel` to SQLite and return the question dict.
- `get_questions(decrypt_for_display: bool = True) -> list[dict]`:
  - If `decrypt_for_display=True`: decrypt in RAM for Stage 03/04.
  - If `decrypt_for_display=False`: return `f"[CIPHERTEXT: {q.encrypted_ciphertext[:28]}... (AES-256-GCM)]"` (DB Admin zero-plaintext view).

---

## 4. Verification Checklist (`test_stage01.py`)
- [ ] `test_normalization`: collapses extra spaces and smart quotes cleanly.
- [ ] `test_aes_envelope_encryption`: `ciphertext != plaintext`, round-trip decryption matches exact input.
- [ ] `test_aad_tamper_fails`: decrypting with wrong `associated_data` raises `InvalidTag`.
- [ ] `test_db_zero_plaintext`: querying `QuestionModel` directly from SQLite shows no plaintext on disk; `get_questions(decrypt_for_display=False)` masks text.

---

## 5. Completed Work Log & Verification

### Isolated PaddleOCR Ingestion Pipeline (committed `d0c09f1`, pushed to `origin/main`)
- [x] Built the isolated Python 3.11 OCR sidecar (`ocr_service/app.py`, `ocr_service/ocr_extractor.py`, `ocr_service/vtu_question_parser.py`, `ocr_service/requirements-ocr.txt`) pinned to `paddlepaddle==3.2.2` to avoid PIR-to-oneDNN crashes on Windows CPU.
- [x] Tuned CPU inference (`PPStructureV3` + `PP-OCRv5_mobile_det/rec`, `enable_mkldnn=True`, disabled unused formula/table/chart/unwarp passes), cutting warm page scan time from over 3 minutes to ~3.3s per page.
- [x] Added backend proxy and confirmation routes (`backend/app/api/routes_ocr.py`, mounted in `backend/app/main.py`) with offline unit tests (`backend/tests/test_routes_ocr.py`, `ocr_service/test_ocr_service.py`).
- [x] Built the upload and review UI (`frontend/src/components/OcrUploadTab.tsx`, wired through `Header.tsx`, `App.tsx`, `api.ts`, and `types.ts`) with click-to-zoom crop preview, editing, merge/delete, marks validation, and failed-row retry.
- [x] Updated `start.ps1` for one-command multi-service launch (with non-blocking fallback if `.venv-ocr` is missing), `.gitignore`, and `README.md` (`Local OCR Ingestion Setup (Optional)`).

### Phase 1 Gap Closure: Security, RBAC & Missing UI Panels
- [x] **Real TOTP & Ed25519 verification (`backend/app/api/routes_release.py`):** Enforced `verify_totp(...)` on `POST /api/release/unlock` (HTTP `401` on invalid OTP; keeps `"123456"` demo fallback) and replaced hardcoded `"signature_verified": True` with real `signature_service.verify_signature(...)`.
- [x] **Backend RBAC guards across routers:** Enforced `Depends(require_role(...))` across `routes_assembly.py`, `routes_questions.py`, `routes_release.py`, `routes_syllabus.py`, and `routes_audit.py` (keeping `routes_ocr.py` on `SETTER`, `CONTROLLER`).
- [x] **Authenticated frontend API calls (`frontend/src/api.ts`, `App.tsx`, `ReleaseTab.tsx`):** Switched watermarked PDF download to `fetch` + `Authorization: Bearer` + Blob URL, and skipped pre-login calls when no token is stored.
- [x] **Automated Leak Webhook UI (`frontend/src/components/EmergencyTab.tsx`):** Wired `POST /api/release/leak-webhook` with returned status and `incident_id`.
- [x] **Institution Checker Mode UI (`frontend/src/components/AssemblyTab.tsx`):** Wired `POST /api/assembly/checker-mode` showing compliance status, audited question count, and duplicate concepts.

### Verification & Tests
- [x] Backend `pytest tests/ -v`: 22 passed (including `test_rbac_blocks_unauthenticated_requests` and `test_unlock_rejects_invalid_totp`).
- [x] Frontend `npx tsc --noEmit && npm run build`: 0 errors.
- [x] Note: a whole-frontend UI redesign experiment was tested on `backup/pre-ui-polish` (`559d48a`) and intentionally reverted to keep the original UI clean for the December 22 demo.

### Guarded T-40 Simulation & Startup Gate (committed `d597d40`)
- [x] **Guarded T-40 Countdown Simulation (`frontend/src/components/AssemblyTab.tsx`):** Added `Simulate T-40 Countdown`, `Cancel`, and `Reset Simulation` controls (`T-45 → T-40`, ~1s/tick) with ordered safety guards: one-shot ref guard (`hasTriggeredRef`), active leak / Set B failover guard, existing Set A & B pair idempotency guard, offering readiness check, and single `setTMinus(40)` sync.
- [x] **Startup Auto-Assembly Gate (`backend/app/main.py`):** Gated `startup_event()` paper auto-assembly behind `AUTO_ASSEMBLE_ON_STARTUP=true` (defaults to `"false"`), so fresh DB startups seed users (4) and questions (225) with 0 pre-generated papers until manual generation or T-40 simulation runs.
- [x] **Verification:** `npx tsc --noEmit && npm run build` passed (0 errors), backend `pytest tests/ -v` passed (22/22).
- [x] **Windows `.exe` Assessment:** Completed read-only packaging feasibility audit; deferred `.exe` bundling until after the December 22 demo in favor of pre-warmed `.\start.ps1`.
