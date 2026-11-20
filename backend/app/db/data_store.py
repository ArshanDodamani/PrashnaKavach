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
    UserModel, QuestionModel, PaperModel, AuditModel, ExamStateModel
)
from app.db.seed_data import SPM_SYLLABUS, RAW_QUESTIONS_DATA
from app.core.auth import hash_password, generate_totp_secret, get_current_totp, get_totp_uri
from app.security.envelope_encryption import envelope_crypto
from app.nlp.dedup_engine import dedup_engine
from app.nlp.difficulty_calibrator import difficulty_calibrator
from app.security.audit_logger import audit_logger

class DataStore:
    def __init__(self):
        self.syllabus = SPM_SYLLABUS
        self._t_minus_override: Optional[int] = 38
        init_db()
        self._seed_if_empty()

    # ------------------------------------------------------------------
    # Seeding
    # ------------------------------------------------------------------

    def _seed_if_empty(self):
        db = SessionLocal()
        try:
            if db.query(UserModel).count() > 0:
                return  # Already seeded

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

            # Seed questions: cluster, calibrate, encrypt, persist
            clustered = dedup_engine.cluster_questions(RAW_QUESTIONS_DATA)
            calibrated = difficulty_calibrator.calibrate_bank(clustered)

            for q in calibrated:
                enc = envelope_crypto.encrypt_question(q["text"], f"q_{q['id']}_{q['module_no']}")
                qm = QuestionModel(
                    id=q["id"], module_no=q["module_no"],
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
                db.add(qm)

            # Seed exam state
            db.add(ExamStateModel(id=1))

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
        finally:
            db.close()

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
                "password_hash": u.password_hash
            }
        finally:
            db.close()

    # ------------------------------------------------------------------
    # Syllabus
    # ------------------------------------------------------------------

    def get_syllabus(self) -> List[Dict]:
        return self.syllabus

    # ------------------------------------------------------------------
    # Questions
    # ------------------------------------------------------------------

    def get_questions(self, decrypt_for_display: bool = True) -> List[Dict]:
        db = SessionLocal()
        try:
            rows = db.query(QuestionModel).all()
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
                    "encrypted_payload": enc_payload
                })
            return results
        finally:
            db.close()

    def add_question(self, new_q_data: Dict) -> Dict:
        db = SessionLocal()
        try:
            count = db.query(QuestionModel).count()
            new_id = f"SPM-Q{count + 1:03d}"
            new_q_data["id"] = new_id
            new_q_data["in_past_5_years"] = False
            new_q_data["past_years_appeared"] = []

            # Dedup + calibrate
            existing = self.get_questions(decrypt_for_display=True)
            clustered = dedup_engine.cluster_questions(existing + [new_q_data])
            calibrated = difficulty_calibrator.calibrate_bank(clustered)
            final = next(item for item in calibrated if item["id"] == new_id)

            # Encrypt with fresh DEK and wrap with Master KEK
            enc = envelope_crypto.encrypt_question(final["text"], f"q_{new_id}_{final['module_no']}")

            qm = QuestionModel(
                id=new_id, module_no=final["module_no"],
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
            # Delete any previous paper with this set_type so active papers are always current
            db.query(PaperModel).filter(PaperModel.set_type == paper["set_type"]).delete()
            pm = PaperModel(
                paper_id=paper["paper_id"], set_type=paper["set_type"],
                course_code=paper.get("course_code", "21CS51"),
                course_title=paper.get("course_title", "SPM"),
                max_marks=paper.get("max_marks", 100),
                status=paper.get("status", "ENCRYPTED_AND_SEALED"),
                payload_json=json.dumps(paper)
            )
            db.add(pm)
            db.commit()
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
            by_type = {}
            for pm in papers:
                by_type[pm.set_type] = json.loads(pm.payload_json)
            return list(by_type.values())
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
        finally:
            db.close()

    def set_t_minus_override(self, minutes: int):
        """For demo: set active T-minus simulation value."""
        self._t_minus_override = minutes

    def trigger_leak(self, reporter: str, details: str) -> Dict:
        db = SessionLocal()
        try:
            es = db.query(ExamStateModel).first()
            if es:
                es.leak_alert_active = True
                es.is_set_a_revoked = True
                es.active_released_set = "SET B"
                es.leak_report_json = json.dumps({
                    "reported_by": reporter,
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "details": details,
                    "status": "SET_A_REVOKED_SET_B_ACTIVATED"
                })

            # Revoke Set A papers
            for pm in db.query(PaperModel).all():
                data = json.loads(pm.payload_json)
                if data.get("set_type") == "SET A":
                    data["status"] = "REVOKED_DUE_TO_LEAK"
                elif data.get("set_type") == "SET B":
                    data["status"] = "ACTIVATED_EMERGENCY_RELEASE"
                pm.payload_json = json.dumps(data)
                pm.status = data["status"]

            self._persist_audit(db, reporter, "CONTROLLER",
                                "EMERGENCY_SET_B_ACTIVATED", {"reason": details})
            db.commit()
            return self.get_exam_state()
        finally:
            db.close()

    # ------------------------------------------------------------------
    # Audit persistence helper
    # ------------------------------------------------------------------

    def _persist_audit(self, db: Session, actor: str, role: str, action: str, details: Dict):
        entry = audit_logger.log(actor, role, action, details)
        db.add(AuditModel(
            block_index=entry["index"], timestamp=entry["timestamp"],
            actor=entry["actor"], role=entry["role"], action=entry["action"],
            details_json=json.dumps(entry["details"]),
            prev_hash=entry["prev_hash"], block_hash=entry["hash"]
        ))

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
