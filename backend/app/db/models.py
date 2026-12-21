"""
SQLAlchemy ORM models and SQLite persistence layer.
Replaces in-memory dicts with a real relational database.
"""

import json
from datetime import datetime
from sqlalchemy import create_engine, Column, String, Integer, Float, Boolean, Text, DateTime, JSON
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from app.core.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False},  # SQLite needs this
    echo=False
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    pass

# ---------------------------------------------------------------------------
# ORM Models
# ---------------------------------------------------------------------------

class UserModel(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True)
    email = Column(String, unique=True, nullable=False, index=True)
    name = Column(String, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False)  # CONTROLLER, SETTER, DEAN
    institution = Column(String, default="")
    college_code = Column(String, default="")
    college_name = Column(String, default="")
    totp_secret = Column(String, nullable=False)
    must_reset_password = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class FacultyAssignmentModel(Base):
    __tablename__ = "faculty_assignments"

    id = Column(String, primary_key=True)
    setter_email = Column(String, nullable=False, index=True)
    name = Column(String, nullable=False)
    blind_alias = Column(String, nullable=False)  # Author #1, Author #2, Author #3
    department = Column(String, default="CSE")
    scheme_year = Column(Integer, default=2022)
    semester = Column(Integer, default=5)
    course_code = Column(String, default="22CS51", index=True)
    course_title = Column(String, default="Software Project Management")
    status = Column(String, default="ACTIVE")  # ACTIVE, INVITED, SUBMITTED, APPROVED
    last_invited_at = Column(String, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

class PaperSubmissionModel(Base):
    __tablename__ = "paper_submissions"

    submission_id = Column(String, primary_key=True)
    setter_email = Column(String, nullable=False, index=True)
    setter_name = Column(String, nullable=False)
    blind_alias = Column(String, nullable=False)
    department = Column(String, default="CSE")
    scheme_year = Column(Integer, default=2022)
    semester = Column(Integer, default=5)
    course_code = Column(String, default="22CS51", index=True)
    filename = Column(String, default="scanned_paper.pdf")
    questions_json = Column(Text, nullable=False)
    question_count = Column(Integer, default=0)
    status = Column(String, default="PENDING_REVIEW")  # PENDING_REVIEW, APPROVED, REJECTED
    review_notes = Column(Text, default="")
    submitted_at = Column(String, nullable=False)
    reviewed_at = Column(String, default="")
    reviewed_by = Column(String, default="")

class QuestionModel(Base):
    __tablename__ = "questions"

    id = Column(String, primary_key=True)
    # Hierarchical Course Offering Scope (prevents cross-branch/scheme/subject mixing)
    department = Column(String, default="CSE", index=True)
    scheme_year = Column(Integer, default=2022, index=True)
    semester = Column(Integer, default=5, index=True)
    course_code = Column(String, default="22CS51", index=True)
    # ZERO plaintext stored in DB - Plaintext is never written to disk!
    module_no = Column(Integer, nullable=False, index=True)
    marks = Column(Integer, nullable=False)
    co = Column(String, nullable=False)
    bloom = Column(String, nullable=False)
    setter_id = Column(String, nullable=False)
    concept_cluster_id = Column(String, default="")
    cluster_size = Column(Integer, default=1)
    is_duplicate_cluster = Column(Boolean, default=False)
    raw_difficulty = Column(Float, default=3.0)
    calibrated_difficulty = Column(Float, default=3.0)
    z_score = Column(Float, default=0.0)
    difficulty_label = Column(String, default="MEDIUM")
    in_past_5_years = Column(Boolean, default=False)
    past_years_appeared = Column(JSON, default=list)
    # AES-256-GCM Envelope Encryption (NIST SP 800-38D)
    encrypted_ciphertext = Column(Text, nullable=False)
    encrypted_nonce = Column(Text, nullable=False)
    encrypted_wrapped_dek = Column(Text, nullable=False)
    encrypted_dek_nonce = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class PaperModel(Base):
    __tablename__ = "papers"

    paper_id = Column(String, primary_key=True)
    set_type = Column(String, nullable=False)  # SET A / SET B
    department = Column(String, default="CSE", index=True)
    scheme_year = Column(Integer, default=2022, index=True)
    semester = Column(Integer, default=5, index=True)
    course_code = Column(String, default="22CS51")
    course_title = Column(String, default="Software Project Management")
    max_marks = Column(Integer, default=100)
    academic_year = Column(String, default="2026-27")
    status = Column(String, default="ENCRYPTED_AND_SEALED")
    payload_json = Column(Text, nullable=False)  # Full paper data as JSON
    created_at = Column(DateTime, default=datetime.utcnow)

class AuditModel(Base):
    __tablename__ = "audit_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    block_index = Column(Integer, nullable=False)
    timestamp = Column(String, nullable=False)
    actor = Column(String, nullable=False)
    role = Column(String, nullable=False)
    action = Column(String, nullable=False)
    details_json = Column(Text, default="{}")
    prev_hash = Column(String, nullable=False)
    block_hash = Column(String, nullable=False)

class ExamStateModel(Base):
    __tablename__ = "exam_state"

    id = Column(Integer, primary_key=True, default=1)
    course_code = Column(String, default="21CS51")
    exam_date = Column(String, default="2026-12-18")
    exam_time = Column(String, default="14:00:00")
    active_released_set = Column(String, default="SET A")
    is_set_a_revoked = Column(Boolean, default=False)
    leak_alert_active = Column(Boolean, default=False)
    leak_report_json = Column(Text, default="null")

# ---------------------------------------------------------------------------
# Create all tables
# ---------------------------------------------------------------------------

def init_db():
    Base.metadata.create_all(bind=engine)
    # Safe additive column migration for existing SQLite DBs
    migrations = [
        ("questions", "department", "TEXT DEFAULT 'CSE'"),
        ("questions", "scheme_year", "INTEGER DEFAULT 2022"),
        ("questions", "semester", "INTEGER DEFAULT 5"),
        ("questions", "course_code", "TEXT DEFAULT '22CS51'"),
        ("papers", "department", "TEXT DEFAULT 'CSE'"),
        ("papers", "scheme_year", "INTEGER DEFAULT 2022"),
        ("papers", "semester", "INTEGER DEFAULT 5"),
        ("users", "must_reset_password", "BOOLEAN DEFAULT 0"),
    ]
    from sqlalchemy import text
    with engine.begin() as conn:
        for table, col, col_def in migrations:
            existing = {
                row[1] for row in conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
            }
            if col not in existing:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {col_def}"))

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
