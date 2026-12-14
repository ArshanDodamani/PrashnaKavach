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
