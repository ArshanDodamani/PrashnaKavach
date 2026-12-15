"""PrashnaKavach Ingestion Engine package."""

from .ingest_store import (
    PASSTHROUGH_MARKER,
    add_question,
    get_ingestion_summary,
    ingest_batch,
    ingest_batch_with_report,
    list_questions,
    load_questions_from_csv,
    load_questions_from_json,
    passthrough_seal,
)
from .models import (
    DATABASE_URL,
    DEFAULT_DB_PATH,
    AuditLogModel,
    Base,
    QuestionModel,
    SessionLocal,
    UserModel,
    create_db_engine,
    engine,
    get_default_db_url,
    init_db,
)
from .normalizer import normalize_question_text
from .sample_data import SAMPLE_QUESTIONS
from .validator import (
    VALID_BLOOMS,
    VALID_COS,
    VALID_MARKS,
    VALID_MODULES,
    validate_question_payload,
)

__all__ = [
    "AuditLogModel",
    "Base",
    "DATABASE_URL",
    "DEFAULT_DB_PATH",
    "PASSTHROUGH_MARKER",
    "QuestionModel",
    "SAMPLE_QUESTIONS",
    "SessionLocal",
    "UserModel",
    "VALID_BLOOMS",
    "VALID_COS",
    "VALID_MARKS",
    "VALID_MODULES",
    "add_question",
    "create_db_engine",
    "engine",
    "get_default_db_url",
    "get_ingestion_summary",
    "ingest_batch",
    "ingest_batch_with_report",
    "init_db",
    "list_questions",
    "load_questions_from_csv",
    "load_questions_from_json",
    "normalize_question_text",
    "passthrough_seal",
    "validate_question_payload",
]
