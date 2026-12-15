"""Pytest suite for PrashnaKavach Ingestion Engine."""

import csv
import json
from pathlib import Path
import sys

import pytest
from sqlalchemy.orm import sessionmaker

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ingestion_engine import (
    DEFAULT_DB_PATH,
    PASSTHROUGH_MARKER,
    QuestionModel,
    SAMPLE_QUESTIONS,
    add_question,
    create_db_engine,
    get_default_db_url,
    get_ingestion_summary,
    ingest_batch,
    ingest_batch_with_report,
    init_db,
    list_questions,
    load_questions_from_csv,
    load_questions_from_json,
    normalize_question_text,
    validate_question_payload,
)


@pytest.fixture()
def isolated_db(tmp_path):
    """Provide an isolated SQLite session factory and engine per test."""
    db_file = tmp_path / "test_prashnakavach.db"
    test_engine = create_db_engine(f"sqlite:///{db_file}")
    init_db(test_engine)
    SessionFactory = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    try:
        yield SessionFactory
    finally:
        test_engine.dispose()


def test_normalize_question_text_cleans_unicode_and_whitespace():
    raw = "  \u201cAgile\u201d\u00a0vs.\t\u2018Waterfall\u2019\u2014explain\n  key   differences\u2013briefly\u22121.  \uff21\uff22\uff23  "
    expected = '"Agile" vs. \'Waterfall\'-explain key differences-briefly-1. ABC'
    assert normalize_question_text(raw) == expected


@pytest.mark.parametrize("bad_input", ["", "   \n\t\u00a0  ", None, 123, ["text"]])
def test_normalize_question_text_rejects_empty_or_non_string(bad_input):
    with pytest.raises(ValueError):
        normalize_question_text(bad_input)


def test_validate_question_payload_success_and_defaults():
    cleaned = validate_question_payload(
        {
            "text": "  Define   SPM\u2014briefly. ",
            "module_no": 1,
            "marks": 6,
            "co": "co1",
            "bloom": "l2",
            "setter_id": "  SETTER_SHARMA ",
        }
    )
    assert cleaned == {
        "text": "Define SPM-briefly.",
        "module_no": 1,
        "marks": 6,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": [],
    }


@pytest.mark.parametrize(
    "overrides",
    [
        {"module_no": 0},
        {"module_no": 6},
        {"module_no": True},
        {"marks": 5},
        {"marks": "10"},
        {"co": "CO6"},
        {"bloom": "L7"},
        {"setter_id": ""},
        {"setter_id": "   "},
        {"in_past_5_years": "yes"},
        {"past_years_appeared": [2022, "2023"]},
        {"text": "   "},
    ],
)
def test_validate_question_payload_errors(overrides):
    base = {
        "text": "Valid SPM question",
        "module_no": 2,
        "marks": 10,
        "co": "CO2",
        "bloom": "L3",
        "setter_id": "SETTER_PATEL",
    }
    base.update(overrides)
    with pytest.raises(ValueError):
        validate_question_payload(base)


def test_sequential_ids_and_sqlite_persistence(isolated_db):
    with isolated_db() as session:
        q1 = add_question(
            {
                "text": "  Explain   WBS. ",
                "module_no": 2,
                "marks": 8,
                "co": "CO2",
                "bloom": "L2",
                "setter_id": "SETTER_PATEL",
            },
            session=session,
        )
        q2 = add_question(
            {
                "text": "Compute\u00a0CPM\u2014critical path.",
                "module_no": 2,
                "marks": 16,
                "co": "CO2",
                "bloom": "L3",
                "setter_id": "SETTER_PATEL",
                "in_past_5_years": True,
                "past_years_appeared": [2023],
            },
            session=session,
        )

    assert q1["id"] == "SPM-Q001"
    assert q2["id"] == "SPM-Q002"
    assert q1["encrypted_nonce"] == PASSTHROUGH_MARKER
    assert q1["encrypted_wrapped_dek"] == PASSTHROUGH_MARKER
    assert q1["encrypted_dek_nonce"] == PASSTHROUGH_MARKER

    # Verify persistence in a fresh session
    with isolated_db() as fresh_session:
        fetched = list_questions(session=fresh_session)
        assert [q["id"] for q in fetched] == ["SPM-Q001", "SPM-Q002"]
        assert fetched[0]["text"] == "Explain WBS."
        assert fetched[1]["text"] == "Compute CPM-critical path."
        assert fetched[1]["past_years_appeared"] == [2023]
        assert fresh_session.query(QuestionModel).count() == 2


def test_ingest_batch_with_sample_data(isolated_db):
    with isolated_db() as session:
        results = ingest_batch(SAMPLE_QUESTIONS, session=session)

    assert len(results) == len(SAMPLE_QUESTIONS)
    assert results[0]["id"] == "SPM-Q001"
    assert results[-1]["id"] == f"SPM-Q{len(SAMPLE_QUESTIONS):03d}"
    assert results[0]["text"] == 'Define "Software Project Management" - and list any four key objectives of SPM.'

    with isolated_db() as fresh_session:
        assert len(list_questions(session=fresh_session)) == len(SAMPLE_QUESTIONS)


def test_pluggable_seal_fn_hook(isolated_db):
    calls = []

    def fake_seal(plaintext: str, associated_data: str) -> dict[str, str]:
        calls.append((plaintext, associated_data))
        return {
            "ciphertext": f"SEALED({plaintext})",
            "nonce": "nonce-123",
            "wrapped_dek": "dek-456",
            "dek_nonce": "deknonce-789",
        }

    with isolated_db() as session:
        stored = add_question(
            {
                "text": "  Discuss   risk mitigation. ",
                "module_no": 3,
                "marks": 10,
                "co": "CO3",
                "bloom": "L4",
                "setter_id": "SETTER_NAIR",
            },
            seal_fn=fake_seal,
            session=session,
        )

    assert calls == [("Discuss risk mitigation.", "q_SPM-Q001_3")]
    assert stored["encrypted_ciphertext"] == "SEALED(Discuss risk mitigation.)"
    assert stored["encrypted_nonce"] == "nonce-123"
    assert stored["encrypted_wrapped_dek"] == "dek-456"
    assert stored["encrypted_dek_nonce"] == "deknonce-789"


def test_load_questions_from_json_and_csv(isolated_db, tmp_path):
    json_path = tmp_path / "questions.json"
    json_path.write_text(
        json.dumps(
            [
                {
                    "text": "Explain   COCOMO   II.",
                    "module_no": 2,
                    "marks": 12,
                    "co": "CO2",
                    "bloom": "L2",
                    "setter_id": "SETTER_PATEL",
                }
            ]
        ),
        encoding="utf-8",
    )

    csv_path = tmp_path / "questions.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "text",
                "module_no",
                "marks",
                "co",
                "bloom",
                "setter_id",
                "in_past_5_years",
                "past_years_appeared",
            ],
        )
        writer.writeheader()
        writer.writerow(
            {
                "text": "Define\u00a0SCM\u2014auditing.",
                "module_no": "5",
                "marks": "6",
                "co": "CO5",
                "bloom": "L1",
                "setter_id": "SETTER_RAO",
                "in_past_5_years": "true",
                "past_years_appeared": "2022;2024",
            }
        )

    with isolated_db() as session:
        json_rows = load_questions_from_json(json_path, session=session)
        csv_rows = load_questions_from_csv(csv_path, session=session)

    assert json_rows[0]["id"] == "SPM-Q001"
    assert csv_rows[0]["id"] == "SPM-Q002"
    assert csv_rows[0]["text"] == "Define SCM-auditing."
    assert csv_rows[0]["in_past_5_years"] is True
    assert csv_rows[0]["past_years_appeared"] == [2022, 2024]


def test_default_db_path_anchored_to_repo_root(monkeypatch, tmp_path):
    monkeypatch.delenv("PRASHNAKAVACH_DB_URL", raising=False)
    monkeypatch.chdir(tmp_path)
    expected_path = ROOT_DIR / "prashnakavach.db"
    assert DEFAULT_DB_PATH == expected_path
    assert get_default_db_url() == f"sqlite:///{expected_path.as_posix()}"

    monkeypatch.setenv("PRASHNAKAVACH_DB_URL", "sqlite:///custom_override.db")
    assert get_default_db_url() == "sqlite:///custom_override.db"


def test_ingest_spm_questions_json_and_summary(isolated_db):
    spm_json = Path(__file__).resolve().parent / "data" / "spm_questions.json"
    with isolated_db() as session:
        loaded = load_questions_from_json(spm_json, session=session)
        listed = list_questions(session=session)
        summary = get_ingestion_summary(session=session)

    assert len(loaded) == 115
    assert len(listed) == 105
    assert listed[0]["id"] == "SPM-Q001"
    assert listed[-1]["id"] == "SPM-Q105"
    assert listed[0]["encrypted_nonce"] == PASSTHROUGH_MARKER
    assert listed[0]["encrypted_ciphertext"] == listed[0]["text"]
    assert "concept_cluster_id" in listed[0]
    assert "calibrated_difficulty" in listed[0]
    assert summary["total"] == 105
    assert sum(summary["by_module_no"].values()) == 105
    assert sum(summary["by_co"].values()) == 105
    assert sum(summary["by_marks"].values()) == 105
    assert summary["by_in_past_5_years"]["true"] + summary["by_in_past_5_years"]["false"] == 105


def test_ingest_batch_is_idempotent(isolated_db):
    with isolated_db() as session:
        first = ingest_batch(SAMPLE_QUESTIONS, session=session)
        count_after_first = session.query(QuestionModel).count()
        second = ingest_batch(SAMPLE_QUESTIONS, session=session)
        count_after_second = session.query(QuestionModel).count()

    assert count_after_first == len(SAMPLE_QUESTIONS)
    assert count_after_second == len(SAMPLE_QUESTIONS)
    assert [q["id"] for q in first] == [q["id"] for q in second]


def test_ingest_batch_with_report_handles_invalid_rows(isolated_db):
    records = [
        {
            "text": "Explain   Risk   Management.",
            "module_no": 1,
            "marks": 6,
            "co": "CO1",
            "bloom": "L2",
            "setter_id": "SETTER_SHARMA",
        },
        {
            "text": "Invalid marks row",
            "module_no": 1,
            "marks": 99,
            "co": "CO1",
            "bloom": "L2",
            "setter_id": "SETTER_SHARMA",
        },
    ]
    with isolated_db() as session:
        report = ingest_batch_with_report(records, session=session)

    assert len(report["ingested"]) == 1
    assert report["ingested"][0]["id"] == "SPM-Q001"
    assert len(report["errors"]) == 1
    assert report["errors"][0]["index"] == 1
    assert "marks" in report["errors"][0]["error"]
