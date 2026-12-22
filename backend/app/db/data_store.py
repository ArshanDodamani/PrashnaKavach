"""
Data store that persists everything to SQLite via SQLAlchemy.
Seed data is inserted on first run; subsequent starts read from DB.
"""

import json
import time
from typing import List, Dict, Optional

from sqlalchemy.orm import Session

from app.db.models import (
    SessionLocal, init_db,
    UserModel, QuestionModel, PaperModel, AuditModel, ExamStateModel,
    FacultyAssignmentModel, PaperSubmissionModel
)
from app.db.seed_data import SPM_SYLLABUS, RAW_QUESTIONS_DATA
from app.core.auth import hash_password, generate_totp_secret, get_current_totp, get_totp_uri
from app.security.envelope_encryption import envelope_crypto
from app.nlp.dedup_engine import dedup_engine
from app.nlp.difficulty_calibrator import difficulty_calibrator
from app.security.audit_logger import audit_logger

COURSE_OFFERINGS: List[Dict] = [
    {"department": "CSE", "scheme_year": 2022, "semester": 5, "course_code": "22CS51", "course_title": "Software Project Management"},
    {"department": "CSE", "scheme_year": 2025, "semester": 5, "course_code": "25CS51", "course_title": "Software Project Management & Agile Engineering"},
    {"department": "CSE", "scheme_year": 2022, "semester": 3, "course_code": "22CS32", "course_title": "Data Structures & Applications"},
    {"department": "ME", "scheme_year": 2022, "semester": 5, "course_code": "22ME51", "course_title": "Design of Machine Elements"},
    {"department": "ECE", "scheme_year": 2025, "semester": 5, "course_code": "25EC51", "course_title": "Digital Signal Processing"},
]


class DataStore:
    def __init__(self):
        self.syllabus = SPM_SYLLABUS
        self.syllabus_version: str = "2026.1"
        self._revalidation_pending_ids: set = set()
        # Demo default is 38 min (inside the T-40 release window) so live walkthroughs
        # can authorize & export immediately without manually adjusting the clock.
        # Isolated unit tests in jit_release_engine/release_manager.py default to 60 (locked)
        # to verify HTTP/PermissionError enforcement above settings.T_MINUS_RELEASE_MINUTES.
        self._t_minus_override: Optional[int] = 38
        init_db()
        self._seed_if_empty()

    # ------------------------------------------------------------------
    # Seeding
    # ------------------------------------------------------------------

    def _seed_if_empty(self):
        db = SessionLocal()
        try:
            es = db.query(ExamStateModel).first()
            if es and es.course_code == "21CS51":
                db.query(QuestionModel).delete()
                db.query(PaperModel).delete()
                db.query(UserModel).delete()
                db.query(ExamStateModel).delete()
                db.commit()

            if db.query(UserModel).count() > 0:
                existing_audit = db.query(AuditModel).order_by(AuditModel.block_index.asc()).all()
                if existing_audit:
                    audit_logger.chain = [
                        {
                            "index": row.block_index,
                            "timestamp": row.timestamp,
                            "actor": row.actor,
                            "role": row.role,
                            "action": row.action,
                            "details": json.loads(row.details_json) if row.details_json else {},
                            "prev_hash": row.prev_hash,
                            "hash": row.block_hash,
                        }
                        for row in existing_audit
                    ]
                self._seed_multi_scheme_if_missing(db)
                self._ensure_second_controller(db)
                self._ensure_college_quorum_users(db)
                self._ensure_faculty_assignments(db)
                return  # Already seeded with 22CS51

            # Seed users with real bcrypt hashes and TOTP secrets
            users_data = [
                {
                    "id": "USR-001", "email": "controller@vtu.ac.in",
                    "name": "Prof. Exam Controller", "role": "CONTROLLER",
                    "password": "controller123",
                    "institution": "Visvesvaraya Technological University",
                    "college_code": "", "college_name": ""
                },
                {
                    "id": "USR-004", "email": "registrar.eval@vtu.ac.in",
                    "name": "Registrar Evaluation (Co-Controller)", "role": "CONTROLLER",
                    "password": "controller123",
                    "institution": "Visvesvaraya Technological University",
                    "college_code": "", "college_name": ""
                },
                {
                    "id": "USR-002", "email": "setter.sharma@git.edu",
                    "name": "Dr. Sharma (Senior Setter)", "role": "SETTER",
                    "password": "setter123",
                    "institution": "KLS GIT Belagavi",
                    "college_code": "", "college_name": ""
                },
                {
                    "id": "USR-003", "email": "dean.git@git.edu",
                    "name": "Dean Examinations / CoE", "role": "DEAN",
                    "password": "dean123",
                    "institution": "",
                    "college_code": "2GI",
                    "college_name": "KLS Gogte Institute of Technology, Belagavi"
                },
                {
                    "id": "USR-005", "email": "deputy.dean@git.edu",
                    "name": "Deputy Exam Dean (KLS GIT)", "role": "DEPUTY_DEAN",
                    "password": "deputy123",
                    "institution": "",
                    "college_code": "2GI",
                    "college_name": "KLS Gogte Institute of Technology, Belagavi"
                },
                {
                    "id": "USR-006", "email": "senior.faculty@git.edu",
                    "name": "Senior Faculty Representative (KLS GIT)", "role": "SENIOR_FACULTY",
                    "password": "faculty123",
                    "institution": "",
                    "college_code": "2GI",
                    "college_name": "KLS Gogte Institute of Technology, Belagavi"
                },
            ]

            for u in users_data:
                totp_secret = generate_totp_secret()
                user = UserModel(
                    id=u["id"], email=u["email"], name=u["name"],
                    password_hash=hash_password(u["password"]),
                    role=u["role"], institution=u["institution"],
                    college_code=u["college_code"], college_name=u["college_name"],
                    totp_secret=totp_secret
                )
                db.add(user)

            # Seed questions: combine KLS GIT spm_questions.json + RAW_QUESTIONS_DATA
            from pathlib import Path
            git_json = Path(__file__).resolve().parents[3] / "ingestion_engine" / "data" / "spm_questions.json"
            combined_questions = []
            if git_json.exists():
                with open(git_json, "r", encoding="utf-8") as f:
                    git_qs = json.load(f)
                for idx, item in enumerate(git_qs, start=1):
                    q_item = dict(item)
                    q_item.setdefault("id", f"GIT-Q{idx:03d}")
                    combined_questions.append(q_item)
            combined_questions.extend(RAW_QUESTIONS_DATA)

            clustered = dedup_engine.cluster_questions(combined_questions)
            calibrated = difficulty_calibrator.calibrate_bank(clustered)

            for q in calibrated:
                enc = envelope_crypto.encrypt_question(q["text"], f"q_{q['id']}_{q['module_no']}")
                qm = QuestionModel(
                    id=q["id"],
                    department=q.get("department", "CSE"),
                    scheme_year=q.get("scheme_year", 2022),
                    semester=q.get("semester", 5),
                    course_code=q.get("course_code", "22CS51"),
                    module_no=q["module_no"],
                    marks=q["marks"], co=q["co"], bloom=q["bloom"],
                    setter_id=q["setter_id"],
                    concept_cluster_id=q.get("concept_cluster_id", ""),
                    cluster_size=q.get("cluster_size", 1),
                    is_duplicate_cluster=q.get("is_duplicate_cluster", False),
                    raw_difficulty=q.get("raw_difficulty", 3.0),
                    calibrated_difficulty=q.get("calibrated_difficulty", 3.0),
                    z_score=q.get("z_score", 0.0),
                    difficulty_label=q.get("difficulty_label", "MEDIUM"),
                    in_past_5_years=q.get("in_past_5_years", False),
                    past_years_appeared=q.get("past_years_appeared", []),
                    encrypted_ciphertext=enc["ciphertext"],
                    encrypted_nonce=enc["nonce"],
                    encrypted_wrapped_dek=enc["wrapped_dek"],
                    encrypted_dek_nonce=enc["dek_nonce"],
                )
                db.merge(qm)

            # Seed exam state
            if db.query(ExamStateModel).count() == 0:
                db.add(ExamStateModel(id=1, course_code="22CS51"))

            # Seed genesis audit block
            genesis = audit_logger.chain[0]
            db.add(AuditModel(
                block_index=genesis["index"], timestamp=genesis["timestamp"],
                actor=genesis["actor"], role=genesis["role"], action=genesis["action"],
                details_json=json.dumps(genesis["details"]),
                prev_hash=genesis["prev_hash"], block_hash=genesis["hash"]
            ))

            audit_entry = audit_logger.log(
                "SYSTEM_INIT", "SYSTEM", "QUESTION_BANK_SEEDED",
                {"total_questions": len(calibrated), "encryption": "AES-256-GCM"}
            )
            db.add(AuditModel(
                block_index=audit_entry["index"], timestamp=audit_entry["timestamp"],
                actor=audit_entry["actor"], role=audit_entry["role"], action=audit_entry["action"],
                details_json=json.dumps(audit_entry["details"]),
                prev_hash=audit_entry["prev_hash"], block_hash=audit_entry["hash"]
            ))

            db.commit()
            self._seed_multi_scheme_if_missing(db)
        finally:
            db.close()

    def _seed_multi_scheme_if_missing(self, db: Session):
        from app.db.multi_scheme_seed import get_multi_scheme_seed_questions
        seed_qs = get_multi_scheme_seed_questions()
        missing_codes = {
            q["course_code"]
            for q in seed_qs
            if db.query(QuestionModel).filter(QuestionModel.course_code == q["course_code"]).count() == 0
        }
        if not missing_codes:
            return
        to_insert = [q for q in seed_qs if q["course_code"] in missing_codes]
        clustered = dedup_engine.cluster_questions(to_insert)
        calibrated = difficulty_calibrator.calibrate_bank(clustered)
        for q in calibrated:
            enc = envelope_crypto.encrypt_question(q["text"], f"q_{q['id']}_{q['module_no']}")
            qm = QuestionModel(
                id=q["id"],
                department=q["department"],
                scheme_year=q["scheme_year"],
                semester=q["semester"],
                course_code=q["course_code"],
                module_no=q["module_no"],
                marks=q["marks"], co=q["co"], bloom=q["bloom"],
                setter_id=q["setter_id"],
                concept_cluster_id=q.get("concept_cluster_id", ""),
                cluster_size=q.get("cluster_size", 1),
                is_duplicate_cluster=q.get("is_duplicate_cluster", False),
                raw_difficulty=q.get("raw_difficulty", 3.0),
                calibrated_difficulty=q.get("calibrated_difficulty", 3.0),
                z_score=q.get("z_score", 0.0),
                difficulty_label=q.get("difficulty_label", "MEDIUM"),
                in_past_5_years=q.get("in_past_5_years", False),
                past_years_appeared=q.get("past_years_appeared", []),
                encrypted_ciphertext=enc["ciphertext"],
                encrypted_nonce=enc["nonce"],
                encrypted_wrapped_dek=enc["wrapped_dek"],
                encrypted_dek_nonce=enc["dek_nonce"],
            )
            db.merge(qm)
        db.commit()

    # ------------------------------------------------------------------
    # Users
    # ------------------------------------------------------------------

    def get_users(self) -> List[Dict]:
        db = SessionLocal()
        try:
            users = db.query(UserModel).all()
            return [{
                "id": u.id, "email": u.email, "name": u.name, "role": u.role,
                "institution": u.institution, "college_code": u.college_code,
                "college_name": u.college_name, "totp_secret": u.totp_secret,
                "current_totp": get_current_totp(u.totp_secret),
                "totp_uri": get_totp_uri(u.totp_secret, u.email)
            } for u in users]
        finally:
            db.close()

    def get_user_by_email(self, email: str) -> Optional[Dict]:
        db = SessionLocal()
        try:
            u = db.query(UserModel).filter(UserModel.email == email).first()
            if not u:
                return None
            return {
                "id": u.id, "email": u.email, "name": u.name, "role": u.role,
                "institution": u.institution, "college_code": u.college_code,
                "college_name": u.college_name, "totp_secret": u.totp_secret,
                "password_hash": u.password_hash,
                "must_reset_password": bool(getattr(u, "must_reset_password", False)),
            }
        finally:
            db.close()

    # ------------------------------------------------------------------
    # Syllabus
    # ------------------------------------------------------------------

    def get_syllabus(self) -> List[Dict]:
        return self.syllabus

    def update_syllabus_version(self, version: str, modules: Optional[List[Dict]] = None, actor: str = "EXAM_CONTROLLER") -> Dict:
        if modules:
            self.syllabus = modules
        self.syllabus_version = version

        all_qs = self.get_questions(decrypt_for_display=False)
        self._revalidation_pending_ids = {q["id"] for q in all_qs}

        self.log_audit(
            actor=actor,
            role="CONTROLLER",
            action="SYLLABUS_VERSION_UPDATED",
            details={
                "syllabus_version": self.syllabus_version,
                "questions_marked_for_revalidation": len(self._revalidation_pending_ids)
            }
        )
        return {
            "syllabus_version": self.syllabus_version,
            "questions_marked_for_revalidation": len(self._revalidation_pending_ids),
            "modules": self.syllabus
        }

    def revalidate_question_bank(self, actor: str = "EXAM_CONTROLLER") -> Dict:
        from app.nlp.quality_gate import quality_gate
        decrypted_qs = self.get_questions(decrypt_for_display=True)
        passed_ids = []
        flagged_ids = []

        for q in decrypted_qs:
            res = quality_gate.run_full_quality_check(
                text=q["text"],
                module_no=q["module_no"],
                syllabus_modules=self.syllabus,
                co=q.get("co"),
                require_duplicate_check=False,
            )
            if res["syllabus"]["in_syllabus"] and res["syllabus"]["is_target_consistent"]:
                passed_ids.append(q["id"])
                self._revalidation_pending_ids.discard(q["id"])
            else:
                flagged_ids.append(q["id"])

        self.log_audit(
            actor=actor,
            role="CONTROLLER",
            action="QUESTION_BANK_REVALIDATED",
            details={
                "syllabus_version": self.syllabus_version,
                "total_checked": len(decrypted_qs),
                "passed_count": len(passed_ids),
                "flagged_count": len(flagged_ids)
            }
        )
        return {
            "status": "completed",
            "syllabus_version": self.syllabus_version,
            "total_checked": len(decrypted_qs),
            "passed_count": len(passed_ids),
            "flagged_count": len(flagged_ids),
            "flagged_question_ids": flagged_ids,
            "remaining_revalidation_count": len(self._revalidation_pending_ids)
        }

    # ------------------------------------------------------------------
    # Questions
    # ------------------------------------------------------------------

    def get_questions(
        self,
        decrypt_for_display: bool = True,
        department: Optional[str] = None,
        scheme_year: Optional[int] = None,
        semester: Optional[int] = None,
        course_code: Optional[str] = None,
    ) -> List[Dict]:
        db = SessionLocal()
        try:
            query = db.query(QuestionModel)
            if department:
                query = query.filter(QuestionModel.department == department)
            if scheme_year is not None:
                query = query.filter(QuestionModel.scheme_year == scheme_year)
            if semester is not None:
                query = query.filter(QuestionModel.semester == semester)
            if course_code:
                query = query.filter(QuestionModel.course_code == course_code)
            rows = query.all()
            results = []
            for q in rows:
                enc_payload = {
                    "ciphertext": q.encrypted_ciphertext,
                    "nonce": q.encrypted_nonce,
                    "wrapped_dek": q.encrypted_wrapped_dek,
                    "dek_nonce": q.encrypted_dek_nonce
                }
                if decrypt_for_display:
                    try:
                        text = envelope_crypto.decrypt_question(enc_payload, associated_data=f"q_{q.id}_{q.module_no}")
                    except Exception:
                        text = f"[CIPHERTEXT: {q.encrypted_ciphertext[:28]}...]"
                else:
                    text = f"[CIPHERTEXT: {q.encrypted_ciphertext[:28]}... (AES-256-GCM)]"

                results.append({
                    "id": q.id, "text": text, "module_no": q.module_no,
                    "department": getattr(q, "department", "CSE") or "CSE",
                    "scheme_year": getattr(q, "scheme_year", 2022) or 2022,
                    "semester": getattr(q, "semester", 5) or 5,
                    "course_code": getattr(q, "course_code", "22CS51") or "22CS51",
                    "marks": q.marks, "co": q.co, "bloom": q.bloom,
                    "setter_id": q.setter_id,
                    "concept_cluster_id": q.concept_cluster_id,
                    "cluster_size": q.cluster_size,
                    "is_duplicate_cluster": q.is_duplicate_cluster,
                    "raw_difficulty": q.raw_difficulty,
                    "calibrated_difficulty": q.calibrated_difficulty,
                    "z_score": q.z_score,
                    "difficulty_label": q.difficulty_label,
                    "in_past_5_years": q.in_past_5_years,
                    "past_years_appeared": q.past_years_appeared or [],
                    "needs_revalidation": q.id in self._revalidation_pending_ids,
                    "syllabus_version": self.syllabus_version,
                    "encrypted_payload": enc_payload
                })
            return results
        finally:
            db.close()

    def add_question(self, new_q_data: Dict) -> Dict:
        from ingestion_engine.normalizer import normalize_question_text
        db = SessionLocal()
        try:
            count = db.query(QuestionModel).count()
            new_id = f"SPM-Q{count + 1:03d}"
            new_q_data = dict(new_q_data)
            new_q_data["text"] = normalize_question_text(new_q_data["text"])
            new_q_data["id"] = new_id
            new_q_data.setdefault("department", "CSE")
            new_q_data.setdefault("scheme_year", 2022)
            new_q_data.setdefault("semester", 5)
            new_q_data.setdefault("course_code", "22CS51")
            new_q_data["in_past_5_years"] = False
            new_q_data["past_years_appeared"] = []

            # Dedup + calibrate strictly within this (department, scheme_year, semester, course_code)
            existing = self.get_questions(
                decrypt_for_display=True,
                department=new_q_data["department"],
                scheme_year=new_q_data["scheme_year"],
                semester=new_q_data["semester"],
                course_code=new_q_data["course_code"],
            )
            clustered = dedup_engine.cluster_questions(existing + [new_q_data])
            calibrated = difficulty_calibrator.calibrate_bank(clustered)
            final = next(item for item in calibrated if item["id"] == new_id)

            # Encrypt with fresh DEK and wrap with Master KEK
            enc = envelope_crypto.encrypt_question(final["text"], f"q_{new_id}_{final['module_no']}")

            qm = QuestionModel(
                id=new_id,
                department=final["department"],
                scheme_year=final["scheme_year"],
                semester=final["semester"],
                course_code=final["course_code"],
                module_no=final["module_no"],
                marks=final["marks"], co=final["co"], bloom=final["bloom"],
                setter_id=final.get("setter_id", "SETTER"),
                concept_cluster_id=final.get("concept_cluster_id", ""),
                cluster_size=final.get("cluster_size", 1),
                is_duplicate_cluster=final.get("is_duplicate_cluster", False),
                raw_difficulty=final.get("raw_difficulty", 3.0),
                calibrated_difficulty=final.get("calibrated_difficulty", 3.0),
                z_score=final.get("z_score", 0.0),
                difficulty_label=final.get("difficulty_label", "MEDIUM"),
                in_past_5_years=False, past_years_appeared=[],
                encrypted_ciphertext=enc["ciphertext"], encrypted_nonce=enc["nonce"],
                encrypted_wrapped_dek=enc["wrapped_dek"], encrypted_dek_nonce=enc["dek_nonce"],
            )
            db.add(qm)

            self._persist_audit(db, final.get("setter_id", "SETTER"), "SETTER",
                                "QUESTION_INGESTED", {"question_id": new_id, "module": final["module_no"]})
            db.commit()
            return final
        finally:
            db.close()

    # ------------------------------------------------------------------
    # Papers
    # ------------------------------------------------------------------

    def store_paper(self, paper: Dict):
        db = SessionLocal()
        try:
            c_code = paper.get("course_code", "22CS51")
            s_year = int(paper.get("scheme_year", 2022))
            dept = paper.get("department", "CSE")
            sem = int(paper.get("semester", 5))
            # Replace previous paper only for the same (set_type, course_code, scheme_year)
            db.query(PaperModel).filter(
                PaperModel.set_type == paper["set_type"],
                PaperModel.course_code == c_code,
                PaperModel.scheme_year == s_year,
            ).delete()
            pm = PaperModel(
                paper_id=paper["paper_id"], set_type=paper["set_type"],
                department=dept,
                scheme_year=s_year,
                semester=sem,
                course_code=c_code,
                course_title=paper.get("course_title", "Software Project Management"),
                max_marks=paper.get("max_marks", 100),
                status=paper.get("status", "ENCRYPTED_AND_SEALED"),
                payload_json=json.dumps(paper)
            )
            db.add(pm)
            db.commit()
            self._seed_multi_scheme_if_missing(db)
        finally:
            db.close()

    def _seed_multi_scheme_if_missing(self, db: Session):
        from app.db.multi_scheme_seed import get_multi_scheme_seed_questions
        seed_qs = get_multi_scheme_seed_questions()
        missing_codes = {
            q["course_code"]
            for q in seed_qs
            if db.query(QuestionModel).filter(QuestionModel.course_code == q["course_code"]).count() == 0
        }
        if not missing_codes:
            return
        to_insert = [q for q in seed_qs if q["course_code"] in missing_codes]
        clustered = dedup_engine.cluster_questions(to_insert)
        calibrated = difficulty_calibrator.calibrate_bank(clustered)
        for q in calibrated:
            enc = envelope_crypto.encrypt_question(q["text"], f"q_{q['id']}_{q['module_no']}")
            qm = QuestionModel(
                id=q["id"],
                department=q["department"],
                scheme_year=q["scheme_year"],
                semester=q["semester"],
                course_code=q["course_code"],
                module_no=q["module_no"],
                marks=q["marks"], co=q["co"], bloom=q["bloom"],
                setter_id=q["setter_id"],
                concept_cluster_id=q.get("concept_cluster_id", ""),
                cluster_size=q.get("cluster_size", 1),
                is_duplicate_cluster=q.get("is_duplicate_cluster", False),
                raw_difficulty=q.get("raw_difficulty", 3.0),
                calibrated_difficulty=q.get("calibrated_difficulty", 3.0),
                z_score=q.get("z_score", 0.0),
                difficulty_label=q.get("difficulty_label", "MEDIUM"),
                in_past_5_years=q.get("in_past_5_years", False),
                past_years_appeared=q.get("past_years_appeared", []),
                encrypted_ciphertext=enc["ciphertext"],
                encrypted_nonce=enc["nonce"],
                encrypted_wrapped_dek=enc["wrapped_dek"],
                encrypted_dek_nonce=enc["dek_nonce"],
            )
            db.merge(qm)
        db.commit()

    def get_offerings_readiness(self) -> List[Dict]:
        db = SessionLocal()
        try:
            q_rows = db.query(QuestionModel).all()
            p_rows = db.query(PaperModel).all()
            offerings = []
            for off in COURSE_OFFERINGS:
                matching_qs = [
                    q for q in q_rows
                    if (q.department or "CSE") == off["department"]
                    and (q.scheme_year or 2022) == off["scheme_year"]
                    and (q.semester or 5) == off["semester"]
                    and (q.course_code or "22CS51") == off["course_code"]
                ]
                modules = {q.module_no for q in matching_qs}
                matching_papers = [
                    p for p in p_rows
                    if (p.course_code or "22CS51") == off["course_code"]
                    and (p.scheme_year or 2022) == off["scheme_year"]
                ]
                offerings.append({
                    **off,
                    "question_count": len(matching_qs),
                    "modules_covered": len(modules),
                    "ready_for_assembly": len(modules) == 5 and len(matching_qs) >= 15,
                    "generated_papers": len(matching_papers),
                })
            return offerings
        finally:
            db.close()

    def get_paper(self, paper_id: str) -> Optional[Dict]:
        db = SessionLocal()
        try:
            pm = db.query(PaperModel).filter(PaperModel.paper_id == paper_id).first()
            return json.loads(pm.payload_json) if pm else None
        finally:
            db.close()

    def get_all_papers(self) -> List[Dict]:
        db = SessionLocal()
        try:
            papers = db.query(PaperModel).all()
            by_key = {}
            for pm in papers:
                key = (pm.course_code or "22CS51", pm.scheme_year or 2022, pm.set_type)
                by_key[key] = json.loads(pm.payload_json)
            return list(by_key.values())
        finally:
            db.close()

    # ------------------------------------------------------------------
    # Exam state
    # ------------------------------------------------------------------

    def get_exam_state(self) -> Dict:
        db = SessionLocal()
        try:
            es = db.query(ExamStateModel).first()
            if not es:
                return {"active_released_set": "SET A", "leak_alert_active": False}
            report = json.loads(es.leak_report_json) if es.leak_report_json and es.leak_report_json != "null" else None

            # Compute real T-minus from exam datetime or use demo override
            if getattr(self, "_t_minus_override", None) is not None:
                t_minus = self._t_minus_override
            else:
                from datetime import datetime
                try:
                    exam_dt = datetime.strptime(f"{es.exam_date} {es.exam_time}", "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    exam_dt = datetime.strptime(f"{es.exam_date} {es.exam_time}", "%Y-%m-%d %H:%M")
                now = datetime.now()
                diff_minutes = int((exam_dt - now).total_seconds() / 60)
                t_minus = max(0, diff_minutes)

            return {
                "course_code": es.course_code,
                "course_title": "Software Project Management",
                "exam_date": es.exam_date,
                "exam_time": es.exam_time,
                "t_minus_minutes_remaining": t_minus,
                "active_released_set": es.active_released_set,
                "is_set_a_revoked": es.is_set_a_revoked,
                "leak_alert_active": es.leak_alert_active,
                "leak_incident_report": report
            }
        finally:
            db.close()

    def set_exam_time(self, exam_date: str, exam_time: str):
        db = SessionLocal()
        try:
            es = db.query(ExamStateModel).first()
            if es:
                es.exam_date = exam_date
                es.exam_time = exam_time
            db.commit()
            self._seed_multi_scheme_if_missing(db)
        finally:
            db.close()

    def _seed_multi_scheme_if_missing(self, db: Session):
        from app.db.multi_scheme_seed import get_multi_scheme_seed_questions
        seed_qs = get_multi_scheme_seed_questions()
        missing_codes = {
            q["course_code"]
            for q in seed_qs
            if db.query(QuestionModel).filter(QuestionModel.course_code == q["course_code"]).count() == 0
        }
        if not missing_codes:
            return
        to_insert = [q for q in seed_qs if q["course_code"] in missing_codes]
        clustered = dedup_engine.cluster_questions(to_insert)
        calibrated = difficulty_calibrator.calibrate_bank(clustered)
        for q in calibrated:
            enc = envelope_crypto.encrypt_question(q["text"], f"q_{q['id']}_{q['module_no']}")
            qm = QuestionModel(
                id=q["id"],
                department=q["department"],
                scheme_year=q["scheme_year"],
                semester=q["semester"],
                course_code=q["course_code"],
                module_no=q["module_no"],
                marks=q["marks"], co=q["co"], bloom=q["bloom"],
                setter_id=q["setter_id"],
                concept_cluster_id=q.get("concept_cluster_id", ""),
                cluster_size=q.get("cluster_size", 1),
                is_duplicate_cluster=q.get("is_duplicate_cluster", False),
                raw_difficulty=q.get("raw_difficulty", 3.0),
                calibrated_difficulty=q.get("calibrated_difficulty", 3.0),
                z_score=q.get("z_score", 0.0),
                difficulty_label=q.get("difficulty_label", "MEDIUM"),
                in_past_5_years=q.get("in_past_5_years", False),
                past_years_appeared=q.get("past_years_appeared", []),
                encrypted_ciphertext=enc["ciphertext"],
                encrypted_nonce=enc["nonce"],
                encrypted_wrapped_dek=enc["wrapped_dek"],
                encrypted_dek_nonce=enc["dek_nonce"],
            )
            db.merge(qm)
        db.commit()

    def set_t_minus_override(self, minutes: int):
        """For demo: set active T-minus simulation value."""
        self._t_minus_override = minutes

    def reset_exam_state_for_new_papers(self, course_code: Optional[str] = None) -> Dict:
        """Reset leak/revocation state back to fresh SET A when new papers are generated."""
        db = SessionLocal()
        try:
            es = db.query(ExamStateModel).first()
            if es:
                if course_code:
                    es.course_code = course_code
                es.active_released_set = "SET A"
                es.is_set_a_revoked = False
                es.leak_alert_active = False
                es.leak_report_json = "null"
                self._persist_audit(
                    db,
                    "EXAM_CONTROLLER",
                    "CONTROLLER",
                    "EXAM_STATE_RESET_ON_REGENERATION",
                    {"course_code": es.course_code, "active_released_set": "SET A"},
                )
                db.commit()
            return self.get_exam_state()
        finally:
            db.close()

    def _ensure_faculty_assignments(self, db: Session):
        """Seed 3 faculty setters assigned to 22CS51 (Software Project Management)."""
        faculties = [
            {
                "id": "USR-002",
                "assign_id": "ASN-22CS51-01",
                "email": "setter.sharma@git.edu",
                "name": "Dr. Sharma",
                "blind_alias": "Author #1",
            },
            {
                "id": "USR-007",
                "assign_id": "ASN-22CS51-02",
                "email": "setter.kulkarni@git.edu",
                "name": "Prof. Kulkarni",
                "blind_alias": "Author #2",
            },
            {
                "id": "USR-008",
                "assign_id": "ASN-22CS51-03",
                "email": "setter.desai@git.edu",
                "name": "Dr. Desai",
                "blind_alias": "Author #3",
            },
        ]
        changed = False
        for f in faculties:
            if db.query(UserModel).filter(UserModel.email == f["email"]).count() == 0:
                db.add(UserModel(
                    id=f["id"],
                    email=f["email"],
                    name=f["name"],
                    password_hash=hash_password("setter123"),
                    role="SETTER",
                    institution="KLS GIT Belagavi",
                    college_code="",
                    college_name="",
                    totp_secret=generate_totp_secret(),
                    must_reset_password=False,
                ))
                changed = True
            if db.query(FacultyAssignmentModel).filter(
                FacultyAssignmentModel.setter_email == f["email"],
                FacultyAssignmentModel.course_code == "22CS51",
            ).count() == 0:
                db.add(FacultyAssignmentModel(
                    id=f["assign_id"],
                    setter_email=f["email"],
                    name=f["name"],
                    blind_alias=f["blind_alias"],
                    department="CSE",
                    scheme_year=2022,
                    semester=5,
                    course_code="22CS51",
                    course_title="Software Project Management",
                    status="ACTIVE",
                ))
                changed = True
        if changed:
            db.commit()

    def _ensure_college_quorum_users(self, db: Session):
        quorum_users = [
            {
                "id": "USR-005",
                "email": "deputy.dean@git.edu",
                "name": "Deputy Exam Dean (KLS GIT)",
                "password": "deputy123",
                "role": "DEPUTY_DEAN",
                "college_code": "2GI",
                "college_name": "KLS Gogte Institute of Technology, Belagavi",
            },
            {
                "id": "USR-006",
                "email": "senior.faculty@git.edu",
                "name": "Senior Faculty Representative (KLS GIT)",
                "password": "faculty123",
                "role": "SENIOR_FACULTY",
                "college_code": "2GI",
                "college_name": "KLS Gogte Institute of Technology, Belagavi",
            },
        ]
        changed = False
        for u in quorum_users:
            if db.query(UserModel).filter(UserModel.email == u["email"]).count() == 0:
                db.add(UserModel(
                    id=u["id"],
                    email=u["email"],
                    name=u["name"],
                    password_hash=hash_password(u["password"]),
                    role=u["role"],
                    institution="",
                    college_code=u["college_code"],
                    college_name=u["college_name"],
                    totp_secret=generate_totp_secret(),
                ))
                changed = True
        if changed:
            db.commit()

    def activate_set_b_central(
        self,
        controller_id: str,
        details: str,
        source: str = "VTU_CENTRAL_COMMAND",
    ) -> Dict:
        """
        Single-button VTU Central Command revocation:
        Immediately deprecates Set A and activates Emergency Set B across all institutions.
        """
        db = SessionLocal()
        try:
            es = db.query(ExamStateModel).first()
            if not es:
                raise ValueError("Exam state not initialized")

            es.leak_alert_active = True
            es.is_set_a_revoked = True
            es.active_released_set = "SET B"
            es.leak_report_json = json.dumps({
                "reported_by": controller_id,
                "first_approver": controller_id,
                "first_approver_id": controller_id,
                "second_approver": "VTU Central Command Authority",
                "second_approver_id": controller_id,
                "source": source,
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "approved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "approval_notes": "Central VTU revocation executed. All institutions must re-fetch Set B using 2-of-3 quorum.",
                "details": details,
                "status": "SET_A_REVOKED_SET_B_ACTIVATED",
            })

            for pm in db.query(PaperModel).all():
                data = json.loads(pm.payload_json)
                if data.get("set_type") == "SET A":
                    data["status"] = "REVOKED_DUE_TO_LEAK"
                elif data.get("set_type") == "SET B":
                    data["status"] = "ACTIVATED_EMERGENCY_RELEASE"
                pm.payload_json = json.dumps(data)
                pm.status = data["status"]

            self._persist_audit(
                db, controller_id, "CONTROLLER", "VTU_CENTRAL_SET_B_ACTIVATED",
                {"source": source, "details": details, "set_a_status": "DEPRECATED", "active_set": "SET B"}
            )
            db.commit()
            return self.get_exam_state()
        finally:
            db.close()

    def _ensure_second_controller(self, db: Session):
        if db.query(UserModel).filter(UserModel.email == "registrar.eval@vtu.ac.in").count() == 0:
            user = UserModel(
                id="USR-004",
                email="registrar.eval@vtu.ac.in",
                name="Registrar Evaluation (Co-Controller)",
                password_hash=hash_password("controller123"),
                role="CONTROLLER",
                institution="Visvesvaraya Technological University",
                college_code="",
                college_name="",
                totp_secret=generate_totp_secret(),
            )
            db.add(user)
            db.commit()

    def initiate_leak_alert(
        self,
        reporter: str,
        details: str,
        source: str = "CONTROLLER_CONSOLE",
        approver_id: Optional[str] = None,
    ) -> Dict:
        """
        Stage 1 of Two-Person Leak Response:
        Records a pending leak incident bound to the authenticated JWT identity
        without revoking Set A until a second independent authority co-approves.
        """
        auth_id = approver_id or reporter
        db = SessionLocal()
        try:
            es = db.query(ExamStateModel).first()
            if es:
                if es.leak_alert_active:
                    return self.get_exam_state()
                es.leak_report_json = json.dumps({
                    "reported_by": reporter,
                    "first_approver": reporter,
                    "first_approver_id": auth_id,
                    "second_approver": None,
                    "second_approver_id": None,
                    "source": source,
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "details": details,
                    "status": "PENDING_SECOND_APPROVAL"
                })
            self._persist_audit(
                db, auth_id, "CONTROLLER", "LEAK_ALERT_INITIATED_PENDING_APPROVAL",
                {"reported_by": reporter, "first_approver_id": auth_id, "source": source, "details": details}
            )
            db.commit()
            return self.get_exam_state()
        finally:
            db.close()

    def approve_leak_switch(
        self,
        approver: str,
        notes: str = "",
        approver_id: Optional[str] = None,
    ) -> Dict:
        """
        Stage 2 of Two-Person Leak Response:
        Requires a distinct second authenticated authority to revoke Set A and activate Emergency Set B.
        """
        auth_id = approver_id or approver
        db = SessionLocal()
        try:
            es = db.query(ExamStateModel).first()
            if not es:
                raise ValueError("Exam state not initialized")

            report = json.loads(es.leak_report_json) if es.leak_report_json and es.leak_report_json != "null" else None
            if not report or report.get("status") != "PENDING_SECOND_APPROVAL":
                raise ValueError("No pending leak alert awaiting second-person approval.")

            first_approver_id = report.get("first_approver_id") or report.get("first_approver") or report.get("reported_by")
            first_approver = report.get("first_approver") or report.get("reported_by")
            if (
                auth_id.strip().lower() == str(first_approver_id).strip().lower()
                or approver.strip().lower() == str(first_approver).strip().lower()
            ):
                raise PermissionError(
                    "Two-person rule violation: Stage 2 must be approved by a different authenticated authority."
                )

            es.leak_alert_active = True
            es.is_set_a_revoked = True
            es.active_released_set = "SET B"
            report["second_approver"] = approver
            report["second_approver_id"] = auth_id
            report["approved_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ")
            report["approval_notes"] = notes
            report["status"] = "SET_A_REVOKED_SET_B_ACTIVATED"
            es.leak_report_json = json.dumps(report)

            # Revoke Set A papers & activate Set B
            for pm in db.query(PaperModel).all():
                data = json.loads(pm.payload_json)
                if data.get("set_type") == "SET A":
                    data["status"] = "REVOKED_DUE_TO_LEAK"
                elif data.get("set_type") == "SET B":
                    data["status"] = "ACTIVATED_EMERGENCY_RELEASE"
                pm.payload_json = json.dumps(data)
                pm.status = data["status"]

            self._persist_audit(
                db, auth_id, "CONTROLLER", "EMERGENCY_SET_B_ACTIVATED",
                {
                    "first_approver": first_approver,
                    "first_approver_id": first_approver_id,
                    "second_approver": approver,
                    "second_approver_id": auth_id,
                    "reason": report.get("details", ""),
                    "notes": notes
                }
            )
            db.commit()
            return self.get_exam_state()
        finally:
            db.close()

    def record_leak_webhook(self, payload: Dict) -> Dict:
        """
        Records external leak-detection webhook payload for forensic tracing in the audit log.
        """
        db = SessionLocal()
        try:
            self._persist_audit(
                db,
                payload.get("source", "EXTERNAL_WEBHOOK"),
                "WEBHOOK",
                "LEAK_WEBHOOK_RECEIVED",
                payload
            )
            db.commit()
            return self.get_exam_state()
        finally:
            db.close()

    def trigger_leak(self, reporter: str, details: str) -> Dict:
        return self.initiate_leak_alert(reporter=reporter, details=details)

    # ------------------------------------------------------------------
    # Audit persistence helper
    # ------------------------------------------------------------------

    def _persist_audit(self, db: Session, actor: str, role: str, action: str, details: Dict):
        entry = audit_logger.log(actor, role, action, details)
        db.add(AuditModel(
            block_index=entry["index"], timestamp=entry["timestamp"],
            actor=entry["actor"], role=entry["role"], action=entry["action"],
            details_json=json.dumps(entry["details"], sort_keys=True, separators=(",", ":")),
            prev_hash=entry["prev_hash"], block_hash=entry["hash"]
        ))

    def log_audit(self, actor: str, role: str, action: str, details: Dict):
        db = SessionLocal()
        try:
            self._persist_audit(db, actor, role, action, details)
            db.commit()
            self._seed_multi_scheme_if_missing(db)
        finally:
            db.close()

    def _seed_multi_scheme_if_missing(self, db: Session):
        from app.db.multi_scheme_seed import get_multi_scheme_seed_questions
        seed_qs = get_multi_scheme_seed_questions()
        missing_codes = {
            q["course_code"]
            for q in seed_qs
            if db.query(QuestionModel).filter(QuestionModel.course_code == q["course_code"]).count() == 0
        }
        if not missing_codes:
            return
        to_insert = [q for q in seed_qs if q["course_code"] in missing_codes]
        clustered = dedup_engine.cluster_questions(to_insert)
        calibrated = difficulty_calibrator.calibrate_bank(clustered)
        for q in calibrated:
            enc = envelope_crypto.encrypt_question(q["text"], f"q_{q['id']}_{q['module_no']}")
            qm = QuestionModel(
                id=q["id"],
                department=q["department"],
                scheme_year=q["scheme_year"],
                semester=q["semester"],
                course_code=q["course_code"],
                module_no=q["module_no"],
                marks=q["marks"], co=q["co"], bloom=q["bloom"],
                setter_id=q["setter_id"],
                concept_cluster_id=q.get("concept_cluster_id", ""),
                cluster_size=q.get("cluster_size", 1),
                is_duplicate_cluster=q.get("is_duplicate_cluster", False),
                raw_difficulty=q.get("raw_difficulty", 3.0),
                calibrated_difficulty=q.get("calibrated_difficulty", 3.0),
                z_score=q.get("z_score", 0.0),
                difficulty_label=q.get("difficulty_label", "MEDIUM"),
                in_past_5_years=q.get("in_past_5_years", False),
                past_years_appeared=q.get("past_years_appeared", []),
                encrypted_ciphertext=enc["ciphertext"],
                encrypted_nonce=enc["nonce"],
                encrypted_wrapped_dek=enc["wrapped_dek"],
                encrypted_dek_nonce=enc["dek_nonce"],
            )
            db.merge(qm)
        db.commit()

    # Compatibility aliases
    @property
    def users(self) -> List[Dict]:
        return self.get_users()

    @property
    def active_papers(self) -> Dict[str, Dict]:
        return {p["paper_id"]: p for p in self.get_all_papers()}

    def get_active_exam_state(self) -> Dict:
        return self.get_exam_state()

    def trigger_leak_emergency_switch(self, reporter: str, details: str) -> Dict:
        return self.trigger_leak(reporter, details)

# Global instance
db = DataStore()
