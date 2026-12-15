"""Ingestion store helpers with pluggable sealing hook and SQLite persistence."""

from collections import Counter
from contextlib import contextmanager
import csv
import json
from pathlib import Path
from typing import Any, Callable, Iterator

from sqlalchemy.orm import Session

from .models import QuestionModel, SessionLocal, init_db
from .validator import validate_question_payload

SealFn = Callable[[str, str], dict[str, str]]

PASSTHROUGH_MARKER = "PLAINTEXT_PASSTHROUGH"


def passthrough_seal(plaintext: str, associated_data: str = "") -> dict[str, str]:
    """Default no-op sealer storing normalized plaintext until AES-256-GCM is wired in."""
    _ = associated_data  # Preserved in signature for Stage 01 AES-256-GCM AAD compatibility.
    return {
        "ciphertext": plaintext,
        "nonce": PASSTHROUGH_MARKER,
        "wrapped_dek": PASSTHROUGH_MARKER,
        "dek_nonce": PASSTHROUGH_MARKER,
    }


@contextmanager
def _session_scope(session: Session | None) -> Iterator[Session]:
    """Use an existing SQLAlchemy session or open a managed local session."""
    if session is not None:
        yield session
        return

    init_db()
    local_session = SessionLocal()
    try:
        yield local_session
    finally:
        local_session.close()


def _question_to_dict(row: QuestionModel) -> dict[str, Any]:
    """Serialize a QuestionModel row to a plain dictionary."""
    return {
        "id": row.id,
        "text": row.encrypted_ciphertext,
        "module_no": row.module_no,
        "marks": row.marks,
        "co": row.co,
        "bloom": row.bloom,
        "setter_id": row.setter_id,
        "concept_cluster_id": row.concept_cluster_id,
        "cluster_size": row.cluster_size,
        "is_duplicate_cluster": row.is_duplicate_cluster,
        "raw_difficulty": row.raw_difficulty,
        "calibrated_difficulty": row.calibrated_difficulty,
        "z_score": row.z_score,
        "difficulty_label": row.difficulty_label,
        "in_past_5_years": row.in_past_5_years,
        "past_years_appeared": list(row.past_years_appeared or []),
        "encrypted_ciphertext": row.encrypted_ciphertext,
        "encrypted_nonce": row.encrypted_nonce,
        "encrypted_wrapped_dek": row.encrypted_wrapped_dek,
        "encrypted_dek_nonce": row.encrypted_dek_nonce,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def _next_question_id(db: Session) -> str:
    """Generate sequential question ID in the form SPM-Q001."""
    count = db.query(QuestionModel).count()
    return f"SPM-Q{count + 1:03d}"


def _find_existing_question(db: Session, normalized_text: str) -> QuestionModel | None:
    """Return an existing QuestionModel row matching the normalized text, if any."""
    return (
        db.query(QuestionModel)
        .filter(QuestionModel.encrypted_ciphertext == normalized_text)
        .first()
    )


def add_question(
    new_q_data: dict[str, Any],
    seal_fn: SealFn | None = None,
    session: Session | None = None,
) -> dict[str, Any]:
    """Validate, normalize, optionally seal, and persist a single question idempotently."""
    cleaned = validate_question_payload(new_q_data)
    sealer = seal_fn or passthrough_seal

    with _session_scope(session) as db:
        if sealer is passthrough_seal:
            existing = _find_existing_question(db, cleaned["text"])
            if existing is not None:
                return _question_to_dict(existing)

        new_id = _next_question_id(db)
        associated_data = f"q_{new_id}_{cleaned['module_no']}"
        sealed = sealer(cleaned["text"], associated_data)

        record = QuestionModel(
            id=new_id,
            module_no=cleaned["module_no"],
            marks=cleaned["marks"],
            co=cleaned["co"],
            bloom=cleaned["bloom"],
            setter_id=cleaned["setter_id"],
            in_past_5_years=cleaned["in_past_5_years"],
            past_years_appeared=cleaned["past_years_appeared"],
            encrypted_ciphertext=sealed["ciphertext"],
            encrypted_nonce=sealed["nonce"],
            encrypted_wrapped_dek=sealed["wrapped_dek"],
            encrypted_dek_nonce=sealed["dek_nonce"],
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return _question_to_dict(record)


def ingest_batch(
    records: list[dict[str, Any]],
    seal_fn: SealFn | None = None,
    session: Session | None = None,
) -> list[dict[str, Any]]:
    """Validate and ingest a list of question dictionaries in order."""
    if not isinstance(records, list):
        raise ValueError("'records' must be a list of question dictionaries.")

    stored: list[dict[str, Any]] = []
    with _session_scope(session) as db:
        for idx, item in enumerate(records):
            try:
                stored.append(add_question(item, seal_fn=seal_fn, session=db))
            except ValueError as exc:
                raise ValueError(f"Record at index {idx} failed validation: {exc}") from exc
    return stored


def ingest_batch_with_report(
    records: list[dict[str, Any]],
    seal_fn: SealFn | None = None,
    session: Session | None = None,
) -> dict[str, Any]:
    """Ingest valid records, skip duplicates, and collect validation errors."""
    if not isinstance(records, list):
        raise ValueError("'records' must be a list of question dictionaries.")

    sealer = seal_fn or passthrough_seal
    ingested: list[dict[str, Any]] = []
    duplicates: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    with _session_scope(session) as db:
        for idx, item in enumerate(records):
            try:
                cleaned = validate_question_payload(item)
                if sealer is passthrough_seal:
                    existing = _find_existing_question(db, cleaned["text"])
                    if existing is not None:
                        duplicates.append({"index": idx, "existing": _question_to_dict(existing)})
                        continue
                ingested.append(add_question(item, seal_fn=seal_fn, session=db))
            except ValueError as exc:
                errors.append({"index": idx, "error": str(exc), "record": item})
    return {"ingested": ingested, "duplicates": duplicates, "errors": errors}


def _parse_csv_years(raw: str | None) -> list[int]:
    if not raw or not raw.strip():
        return []
    stripped = raw.strip()
    if stripped.startswith("["):
        parsed = json.loads(stripped)
        return [int(y) for y in parsed]
    sep = ";" if ";" in stripped else ","
    return [int(part.strip()) for part in stripped.split(sep) if part.strip()]


def load_questions_from_json(
    file_path: str | Path,
    seal_fn: SealFn | None = None,
    session: Session | None = None,
) -> list[dict[str, Any]]:
    """Load and ingest questions from a JSON file containing a list of records."""
    path = Path(file_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("JSON file must contain a top-level list of question objects.")
    return ingest_batch(data, seal_fn=seal_fn, session=session)


def load_questions_from_csv(
    file_path: str | Path,
    seal_fn: SealFn | None = None,
    session: Session | None = None,
) -> list[dict[str, Any]]:
    """Load and ingest questions from a CSV file."""
    path = Path(file_path)
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            records.append(
                {
                    "text": row.get("text"),
                    "module_no": int(row["module_no"]),
                    "marks": int(row["marks"]),
                    "co": row.get("co"),
                    "bloom": row.get("bloom"),
                    "setter_id": row.get("setter_id"),
                    "in_past_5_years": (row.get("in_past_5_years") or "").strip().lower()
                    in {"true", "1", "yes"},
                    "past_years_appeared": _parse_csv_years(row.get("past_years_appeared")),
                }
            )
    return ingest_batch(records, seal_fn=seal_fn, session=session)


def list_questions(session: Session | None = None) -> list[dict[str, Any]]:
    """Fetch all persisted questions ordered by ID."""
    with _session_scope(session) as db:
        rows = db.query(QuestionModel).order_by(QuestionModel.id.asc()).all()
        return [_question_to_dict(row) for row in rows]


def get_ingestion_summary(session: Session | None = None) -> dict[str, Any]:
    """Return distribution counts for all stored questions."""
    questions = list_questions(session=session)
    return {
        "total": len(questions),
        "by_module_no": dict(sorted(Counter(q["module_no"] for q in questions).items())),
        "by_co": dict(sorted(Counter(q["co"] for q in questions).items())),
        "by_marks": dict(sorted(Counter(q["marks"] for q in questions).items())),
        "by_in_past_5_years": {
            "true": sum(1 for q in questions if q["in_past_5_years"]),
            "false": sum(1 for q in questions if not q["in_past_5_years"]),
        },
    }
