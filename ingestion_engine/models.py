"""SQLAlchemy ORM models and SQLite database setup for PrashnaKavach."""

from datetime import datetime, timezone
import os
from pathlib import Path

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import declarative_base, sessionmaker

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = REPO_ROOT / "prashnakavach.db"


def get_default_db_url() -> str:
    """Return the configured DB URL or the repo-root-anchored SQLite URL."""
    env_url = os.getenv("PRASHNAKAVACH_DB_URL")
    if env_url and env_url.strip():
        return env_url.strip()
    return f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"


DATABASE_URL = get_default_db_url()

Base = declarative_base()


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def create_db_engine(db_url: str | None = None):
    """Create a SQLAlchemy engine configured for SQLite."""
    resolved_url = db_url or get_default_db_url()
    connect_args = {"check_same_thread": False} if resolved_url.startswith("sqlite") else {}
    return create_engine(resolved_url, connect_args=connect_args)


engine = create_db_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class QuestionModel(Base):
    """Persisted question record with Stage 03 metadata and sealing columns."""

    __tablename__ = "questions"

    id = Column(String, primary_key=True)  # e.g. "SPM-Q001"
    module_no = Column(Integer, nullable=False, index=True)  # 1..5
    marks = Column(Integer, nullable=False)  # 2, 6, 8, 10, 12, 16, 20
    co = Column(String, nullable=False)  # "CO1".."CO5"
    bloom = Column(String, nullable=False)  # "L1".."L6"
    setter_id = Column(String, nullable=False)  # e.g. "SETTER_SHARMA"

    # Stage 03 placeholder columns
    concept_cluster_id = Column(String, default="")
    cluster_size = Column(Integer, default=1)
    is_duplicate_cluster = Column(Boolean, default=False)
    raw_difficulty = Column(Float, default=3.0)
    calibrated_difficulty = Column(Float, default=3.0)
    z_score = Column(Float, default=0.0)
    difficulty_label = Column(String, default="MEDIUM")

    in_past_5_years = Column(Boolean, default=False)
    past_years_appeared = Column(JSON, default=list)

    # Encryption / sealing columns (passthrough strings until encryption is wired in)
    encrypted_ciphertext = Column(Text, nullable=False)
    encrypted_nonce = Column(Text, nullable=False)
    encrypted_wrapped_dek = Column(Text, nullable=False)
    encrypted_dek_nonce = Column(Text, nullable=False)

    created_at = Column(DateTime, default=_utc_now)


class UserModel(Base):
    """System user record for Controllers, Setters, and Deans."""

    __tablename__ = "users"

    id = Column(String, primary_key=True)
    email = Column(String, unique=True, nullable=False, index=True)
    name = Column(String, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False)  # CONTROLLER / SETTER / DEAN
    institution = Column(String, default="")
    college_code = Column(String, default="")
    college_name = Column(String, default="")
    totp_secret = Column(String, default="")
    created_at = Column(DateTime, default=_utc_now)


class AuditLogModel(Base):
    """Tamper-evident audit log entry."""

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


def init_db(target_engine=None) -> None:
    """Create all database tables if they do not exist."""
    Base.metadata.create_all(bind=target_engine or engine)
