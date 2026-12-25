# PrashnaKavach (प्रश्नकवच)
> **Secure, AI-Assisted, Just-In-Time Question Paper Generation System**  
> *5th Semester Mini Project · Department of Computer Science & Engineering*  
> *KLS Gogte Institute of Technology, Belagavi*

---

## 👥 Project Team & Roles

## 👥 Project Team & Roles

| Member | USN | Role & Module Responsibilities |
| :--- | :--- | :--- |
| **Mohammed Arsh Kotwal** | `2GI24CS079` | **M1: NLP & ML Pipeline** (Quality gate, Bloom classifier, CO tagger, SBERT paraphrase clustering, setter difficulty calibration & z-score) |
| **Mohd Arshan Dodamani** | `2GI24CS080` | **M2: Local OCR, Security Hardening & Launch Simulation** (Offline Python 3.11 PaddleOCR sidecar & human-in-the-loop ingestion UI, RBAC route lockdown, TOTP & Ed25519 release enforcement, Checker Mode & Leak Webhook UI, guarded T-40 countdown simulation & startup auto-assembly gate) |
| **Mohmed Taha Khan** | `2GI24CS081` | **M3: Security & Release** (AES-256-GCM envelope encryption, Ed25519 digital signatures, Shamir's Secret Sharing 2-of-3 key split, hash-chained audit log) |
| **MuhammadMaaz Kole** | `2GI24CS082` | **M4: Full-Stack & Deployment** (FastAPI backend, React 19 + TypeScript + Tailwind CSS portals, forensic watermarking, emergency leak trigger) |
**Project Guide:** Prof. Pavan Korlahalli, Department of CSE, KLS GIT, Belagavi

---

## 🎯 Target Design Metrics (Slide 8 Targets)

- **0 Repeated Concepts per Paper:** Guaranteed by hard constraint $\sum_{i \in \text{Cluster}_c} x_i \le 1$.
- **$\le 20\%$ Questions Reused from Past 5 Years:** Enforced via 5-year paper history repository fingerprints.
- **$\text{Set A} \cap \text{Set B} = \emptyset$:** Emergency Set B shares **zero concepts** with Set A.
- **$\ge 0.85$ Paraphrase Detection F1:** Hybrid sublinear n-gram embeddings & cosine similarity clustering.
- **$< 60$ s Assembly Latency:** CP-SAT engine solves the paper in **$< 1.0$ second**.
- **$< 5$ min Set B Release:** Emergency webhook revokes Set A and switches to pre-built Set B in **$< 2$ seconds**.
- **Zero Plaintext Visible to DB Admins:** All questions sealed with individual Data Encryption Keys (DEKs) wrapped by Master KEK using AES-256-GCM.

---

## 🏗️ System Architecture & Five-Stage Pipeline

```mermaid
flowchart LR
    A["01. Ingest & Encrypt<br/>(AES-256-GCM, DEK/KEK)"] --> B["02. Quality Gate<br/>(Spelling, Syllabus, Bloom L1-L6)"]
    B --> C["03. Dedup & Calibrate<br/>(SBERT clusters, Setter Z-scores)"]
    C --> D["04. CP-SAT Assembly<br/>(VTU Pattern, Freshness, Set A + Set B)"]
    D --> E["05. Just-in-Time Release<br/>(T-40 Unlock, Shamir 2-of-3, Ed25519, Watermark)"]
```

---

## 🚀 Quick Start Guide

### 1. Prerequisites
- Python $\ge$ 3.12 (managed via `uv` or system Python)
- Node.js $\ge$ 20 and npm

### 2. Launch with One Command
**Linux / macOS (Bash):**
```bash
./start.sh
```
**Windows (PowerShell):**
```powershell
.\start.ps1
```
This automatically installs any missing frontend (`npm install`) and backend (`.venv` + `requirements.txt`) dependencies, builds the React frontend, and starts the FastAPI server (serving both API and UI) at:
👉 **[http://127.0.0.1:8080](http://127.0.0.1:8080)**

---

## 🔐 Role-Based Access Control (RBAC) Accounts

PrashnaKavach features dedicated role portals matching your Phase 1 PPT architecture:

| Role | Name & Center | Login Email | Demo Password | Assigned Permissions |
| :--- | :--- | :--- | :--- | :--- |
| **Exam Controller** | Prof. Exam Controller<br/>*(VTU Belagavi)* | `controller@vtu.ac.in` | `controller123` | **CP-SAT Dual Assembly**, Emergency Leak Revocation, Audit Log Verification |
| **Faculty Setter** | Dr. Sharma<br/>*(KLS GIT, Belagavi)* | `setter.sharma@git.edu` | `setter123` | **Question Authoring**, Live NLP Quality Gate (Spelling & Language), Bloom L1–L6 Classifier, Paraphrase Dedup |
| **Exam Dean / CoE** | Dean Examinations<br/>*(Center 2GI - KLS GIT)* | `dean.git@git.edu` | `dean123` | **T-40 Timelocked Release**, Shamir 2-of-3 Secret Key Recovery, TOTP MFA, **Watermarked PDF Export** |

### 3. Run Backend Automated Test Suite
```bash
cd backend
PYTHONPATH=. .venv/bin/python -m pytest tests/ -v
```
*(On Windows PowerShell: `$env:PYTHONPATH="."; .venv\Scripts\python.exe -m pytest tests/ -v`)*

All 14 core cryptographic, optimization, NLP, two-person leak approval, and syllabus versioning tests pass!

---

## 🧪 Interactive Walkthrough for Project Review & Guide Demo

1. **CP-SAT Dual Paper Assembly Tab:**
   - Click **"Generate Set A & Emergency Set B"**.
   - Inspect the VTU 100-mark 3-part paper structure: Part A (10 short questions, 2/module, 20M), Part B (5 OR-pairs, 1/module, 60M), and Part C (1 scenario OR-pair, 20M).
   - View the mathematical verification proving **0 concept overlap** between Set A and Set B, and use **Institution Checker Mode** to audit draft papers.
2. **Quality Gate & Authoring Tab:**
   - Test typing a question with typos (e.g., `softare project managment`).
   - Observe real-time `pyspellchecker` NLP spelling detection with 1-click auto-fix, Bloom's level categorization (L1–L6), CO/PO tagging, per-setter difficulty normalization, and duplicate concept warnings.
   - Click **"Seal with AES-256-GCM"** to add it to the bank.
3. **T-40 Just-In-Time Release Tab (T-24h Pre-Cached Ciphertext):**
   - Encrypted papers are pre-cached from VTU a day before the exam (`T-24h`) and remain time-locked until the `T-40` release window opens (shown in the top header and release status badge).
   - Within `T-40`, enter each key holder's 6-digit TOTP code (`123456` for demo) and approve from any **2 of 3** institutional key holders (`DEAN`, `DEPUTY_DEAN`, `SENIOR_FACULTY`).
   - Click **"Download Watermarked PDF"** to export a paper stamped with Center Code (`2GI`), UTC timestamp, and a unique forensic trace ID (`WM-...`), or click **"Print"** to print only the clean Question Paper.
4. **Emergency Leak Simulation Tab (Two-Person Approval):**
   - Stage 1: Initiate a leak alert (or send a payload to `POST /api/release/leak-webhook`).
   - Stage 2: Co-approve with a distinct second authority to revoke Set A and activate non-repeating Set B in under 2 seconds.
5. **Hash-Chained Audit Trail Tab:**
   - Inspect the SHA-256 blockchain-style audit log.
   - Click **"Verify Cryptographic Integrity"** to validate that zero logs have been tampered with.
6. **Encrypted Bank Inspector (AES-256 Modal):**
   - Toggle between **"DB Admin View (Ciphertext only)"** and **"Authorized Authority (Decrypted)"** to prove that raw database administrators cannot read any exam question.

---

## 📄 Local OCR Ingestion Setup (Optional)

The **Exam Controller** portal includes a **Scan / OCR Import** tab powered by PaddleOCR 3.x and PP-StructureV3 (100% local, no external API calls).

- **Why Python 3.11 is separate:** The OCR sidecar runs in its own isolated `.venv-ocr` (Python 3.11.x) because `backend/.venv` runs Python 3.14.6, which PaddlePaddle does not support cleanly. **Do NOT install `ocr_service/requirements-ocr.txt` into `backend/.venv`.**
- **If `.venv-ocr` is not installed:** `.\start.ps1` still starts the main backend and frontend normally, and the **Scan / OCR Import** tab simply shows `OCR Offline`.

### One-Time Teammate Setup (Windows PowerShell, from Repo Root)
```powershell
py -3.11 -m venv .venv-ocr
.\.venv-ocr\Scripts\python.exe -m pip install -r ocr_service\requirements-ocr.txt
```

### Running the OCR Sidecar
- **Automatic (Recommended):** Run `.\start.ps1`. It detects `.venv-ocr`, starts the OCR sidecar on `http://127.0.0.1:8090`, and stops it cleanly on `Ctrl+C`.
- **Manual:**
  ```powershell
  .\.venv-ocr\Scripts\uvicorn.exe ocr_service.app:app --host 127.0.0.1 --port 8090
  ```
