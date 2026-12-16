"""
Stage 02: Syllabus Versioning & Question Bank Revalidation.

Tracks syllabus versions, detects changes, updates active syllabus modules,
marks existing question IDs with `needs_revalidation`, and revalidates question
banks against the active syllabus.

Persistence Note:
    The existing SQLite schema (`backend/app/db/models.py` and `ingestion_engine/models.py`)
    does not currently define `syllabus_version` or `needs_revalidation` columns on
    `questions`. Therefore:
    - `InMemorySyllabusStore` (default) is process-local and does NOT persist across restarts.
    - `JsonFileSyllabusStore` persists syllabus version metadata, module definitions, and
      pending revalidation IDs across restarts using atomic JSON file writes (zero question
      plaintext is ever written).
"""

from __future__ import annotations

import copy
import json
import os
import tempfile
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from .quality_gate import DEFAULT_SYLLABUS_MIN_SCORE, validate_syllabus_match
    from .syllabus_data import (
        DEFAULT_SYLLABUS_VERSION,
        VALID_MODULES,
        get_default_syllabus,
        validate_syllabus_modules,
    )
except ImportError:  # pragma: no cover - direct script execution fallback
    from quality_gate import DEFAULT_SYLLABUS_MIN_SCORE, validate_syllabus_match
    from syllabus_data import (
        DEFAULT_SYLLABUS_VERSION,
        VALID_MODULES,
        get_default_syllabus,
        validate_syllabus_modules,
    )


class SyllabusStateStore(ABC):
    """Abstract persistence backend for syllabus version metadata and pending IDs."""

    is_persistent: bool = False

    @abstractmethod
    def load(self) -> dict[str, Any] | None:
        """Load stored syllabus state, or None if not initialized."""

    @abstractmethod
    def save(self, state: dict[str, Any]) -> None:
        """Persist syllabus metadata state."""


class InMemorySyllabusStore(SyllabusStateStore):
    """Process-local in-memory store (ephemeral; does not persist across restarts)."""

    is_persistent: bool = False

    def __init__(self) -> None:
        self._state: dict[str, Any] | None = None

    def load(self) -> dict[str, Any] | None:
        return copy.deepcopy(self._state) if self._state is not None else None

    def save(self, state: dict[str, Any]) -> None:
        self._state = copy.deepcopy(state)


class JsonFileSyllabusStore(SyllabusStateStore):
    """
    Atomic JSON file store for syllabus version metadata and pending question IDs.
    Never stores question plaintext.
    """

    is_persistent: bool = True

    def __init__(self, file_path: str | Path) -> None:
        self.file_path = Path(file_path)

    def load(self) -> dict[str, Any] | None:
        if not self.file_path.is_file():
            return None
        raw = self.file_path.read_text(encoding="utf-8")
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("Corrupted syllabus state file: expected JSON object.")
        return data

    def save(self, state: dict[str, Any]) -> None:
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(state, indent=2, sort_keys=True)
        fd, tmp_name = tempfile.mkstemp(
            dir=str(self.file_path.parent),
            prefix=".syllabus_state_",
            suffix=".tmp",
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
            os.replace(tmp_name, self.file_path)
        except Exception:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise


class SyllabusVersionManager:
    """
    Manages syllabus versions, module updates, and question-bank revalidation.
    """

    def __init__(
        self,
        store: SyllabusStateStore | None = None,
        initial_version: str = DEFAULT_SYLLABUS_VERSION,
        initial_modules: list[dict[str, Any]] | None = None,
    ) -> None:
        self.store: SyllabusStateStore = store if store is not None else InMemorySyllabusStore()

        existing = self.store.load()
        if existing is not None:
            self._syllabus_version: str = str(existing.get("syllabus_version", initial_version))
            self._modules: list[dict[str, Any]] = validate_syllabus_modules(
                existing.get("modules") or get_default_syllabus()
            )
            self._tracked_question_ids: set[str] = set(existing.get("tracked_question_ids") or [])
            self._pending_revalidation_ids: set[str] = set(
                existing.get("pending_revalidation_ids") or []
            )
            self._version_history: list[dict[str, Any]] = list(
                existing.get("version_history") or []
            )
        else:
            self._syllabus_version = initial_version
            self._modules = (
                validate_syllabus_modules(initial_modules)
                if initial_modules is not None
                else get_default_syllabus()
            )
            self._tracked_question_ids = set()
            self._pending_revalidation_ids = set()
            self._version_history = [
                {
                    "version": self._syllabus_version,
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                    "modules_updated": False,
                }
            ]
            self._save_state()

    def _save_state(self) -> None:
        self.store.save(
            {
                "syllabus_version": self._syllabus_version,
                "modules": self._modules,
                "tracked_question_ids": sorted(self._tracked_question_ids),
                "pending_revalidation_ids": sorted(self._pending_revalidation_ids),
                "version_history": self._version_history,
            }
        )

    @property
    def current_version(self) -> str:
        return self._syllabus_version

    @property
    def modules(self) -> list[dict[str, Any]]:
        return copy.deepcopy(self._modules)

    @property
    def pending_revalidation_ids(self) -> set[str]:
        return set(self._pending_revalidation_ids)

    def register_question_ids(self, question_ids: list[str]) -> None:
        """Register question IDs in the tracked bank so future version bumps flag them."""
        for qid in question_ids:
            if isinstance(qid, str) and qid.strip():
                self._tracked_question_ids.add(qid.strip())
        self._save_state()

    def get_state(self) -> dict[str, Any]:
        """Return current syllabus version state and persistence status."""
        return {
            "syllabus_version": self._syllabus_version,
            "modules": self.modules,
            "tracked_question_count": len(self._tracked_question_ids),
            "pending_revalidation_count": len(self._pending_revalidation_ids),
            "pending_revalidation_ids": sorted(self._pending_revalidation_ids),
            "persisted": self.store.is_persistent,
            "version_history": copy.deepcopy(self._version_history),
        }

    def update_syllabus_version(
        self,
        version: str,
        modules: list[dict[str, Any]] | None = None,
        *,
        question_ids: list[str] | None = None,
        questions: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """
        Update the active syllabus version (and optionally modules), marking
        existing questions as `needs_revalidation = True`.
        """
        if not isinstance(version, str) or not version.strip():
            raise ValueError("Syllabus version must be a non-empty string.")
        cleaned_version = version.strip()

        previous_version = self._syllabus_version
        modules_updated = modules is not None
        if modules is not None:
            self._modules = validate_syllabus_modules(modules)

        version_changed = (cleaned_version != previous_version) or modules_updated
        self._syllabus_version = cleaned_version

        ids_to_flag: set[str] = set(self._tracked_question_ids)
        if question_ids is not None:
            for qid in question_ids:
                if isinstance(qid, str) and qid.strip():
                    ids_to_flag.add(qid.strip())

        if questions is not None:
            for idx, q in enumerate(questions):
                if not isinstance(q, dict):
                    continue
                qid = str(q.get("id") or f"Q_{idx + 1}").strip()
                ids_to_flag.add(qid)
                if version_changed:
                    q["needs_revalidation"] = True
                    q["syllabus_version"] = cleaned_version

        self._tracked_question_ids.update(ids_to_flag)
        if version_changed:
            self._pending_revalidation_ids.update(ids_to_flag)

        self._version_history.append(
            {
                "version": cleaned_version,
                "previous_version": previous_version,
                "version_changed": version_changed,
                "modules_updated": modules_updated,
                "marked_count": len(self._pending_revalidation_ids) if version_changed else 0,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        )
        self._save_state()

        return {
            "previous_version": previous_version,
            "syllabus_version": self._syllabus_version,
            "version_changed": version_changed,
            "modules_updated": modules_updated,
            "marked_question_ids": sorted(self._pending_revalidation_ids),
            "questions_marked_for_revalidation": len(self._pending_revalidation_ids),
            "modules": self.modules,
            "persisted": self.store.is_persistent,
        }

    def revalidate_question_bank(
        self,
        questions: list[dict[str, Any]],
        min_score_threshold: float = DEFAULT_SYLLABUS_MIN_SCORE,
    ) -> dict[str, Any]:
        """
        Revalidate every question in `questions` against the current syllabus.

        Clears `needs_revalidation` for passing questions and preserves/sets
        `needs_revalidation = True` for flagged questions.
        """
        if not isinstance(questions, list):
            raise ValueError("'questions' must be a list of question dictionaries.")

        passed_ids: list[str] = []
        flagged_ids: list[str] = []
        flagged_details: list[dict[str, Any]] = []

        valid_module_nos = {m["module_no"] for m in self._modules} or set(VALID_MODULES)

        for idx, q in enumerate(questions):
            if not isinstance(q, dict):
                qid = f"Q_{idx + 1}"
                flagged_ids.append(qid)
                self._tracked_question_ids.add(qid)
                self._pending_revalidation_ids.add(qid)
                flagged_details.append(
                    {"id": qid, "reasons": ["Question record is not a dictionary."]}
                )
                continue

            qid = str(q.get("id") or f"Q_{idx + 1}").strip()
            self._tracked_question_ids.add(qid)

            text = q.get("clean_text") or q.get("text")
            module_no = q.get("module_no")

            if (
                isinstance(module_no, bool)
                or not isinstance(module_no, int)
                or module_no not in valid_module_nos
            ):
                q["needs_revalidation"] = True
                q["syllabus_version"] = self._syllabus_version
                flagged_ids.append(qid)
                self._pending_revalidation_ids.add(qid)
                flagged_details.append(
                    {
                        "id": qid,
                        "reasons": [f"Invalid or unknown module_no: {module_no!r}."],
                    }
                )
                continue

            match_res = validate_syllabus_match(
                text=text if isinstance(text, str) else "",
                syllabus_modules=self._modules,
                target_module=module_no,
                min_score_threshold=min_score_threshold,
            )

            if match_res["in_syllabus"] and match_res["is_target_consistent"]:
                q["needs_revalidation"] = False
                q["syllabus_version"] = self._syllabus_version
                passed_ids.append(qid)
                self._pending_revalidation_ids.discard(qid)
            else:
                q["needs_revalidation"] = True
                q["syllabus_version"] = self._syllabus_version
                flagged_ids.append(qid)
                self._pending_revalidation_ids.add(qid)
                flagged_details.append(
                    {
                        "id": qid,
                        "matched_module": match_res["matched_module"],
                        "target_module": module_no,
                        "reasons": match_res["warnings"] or ["Failed syllabus revalidation."],
                    }
                )

        self._save_state()

        return {
            "syllabus_version": self._syllabus_version,
            "total_checked": len(questions),
            "passed_count": len(passed_ids),
            "flagged_count": len(flagged_ids),
            "flagged_question_ids": flagged_ids,
            "passed_question_ids": passed_ids,
            "flagged_details": flagged_details,
            "remaining_revalidation_count": len(self._pending_revalidation_ids),
            "persisted": self.store.is_persistent,
        }


# Default module-level manager for direct functional API usage
_default_manager = SyllabusVersionManager()


def get_default_version_manager() -> SyllabusVersionManager:
    """Return the default module-level SyllabusVersionManager."""
    return _default_manager


def reset_default_version_manager(
    version: str = DEFAULT_SYLLABUS_VERSION,
    modules: list[dict[str, Any]] | None = None,
    store: SyllabusStateStore | None = None,
) -> SyllabusVersionManager:
    """Reset the default module-level SyllabusVersionManager (useful for testing/reinit)."""
    global _default_manager
    _default_manager = SyllabusVersionManager(
        store=store,
        initial_version=version,
        initial_modules=modules,
    )
    return _default_manager


def update_syllabus_version(
    version: str,
    modules: list[dict[str, Any]] | None = None,
    *,
    question_ids: list[str] | None = None,
    questions: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Update the active syllabus version and flag existing questions for revalidation."""
    return _default_manager.update_syllabus_version(
        version=version,
        modules=modules,
        question_ids=question_ids,
        questions=questions,
    )


def revalidate_question_bank(
    questions: list[dict[str, Any]],
    min_score_threshold: float = DEFAULT_SYLLABUS_MIN_SCORE,
) -> dict[str, Any]:
    """Revalidate a question bank against the active syllabus version."""
    return _default_manager.revalidate_question_bank(
        questions=questions,
        min_score_threshold=min_score_threshold,
    )
