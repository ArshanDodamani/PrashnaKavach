"""Payload validation and cleaning for incoming question records."""

from typing import Any

from .normalizer import normalize_question_text

VALID_MODULES = frozenset({1, 2, 3, 4, 5})
VALID_MARKS = frozenset({2, 6, 8, 10, 12, 16, 20})
VALID_COS = frozenset({"CO1", "CO2", "CO3", "CO4", "CO5"})
VALID_BLOOMS = frozenset({"L1", "L2", "L3", "L4", "L5", "L6"})


def _validate_int_choice(value: Any, field_name: str, allowed: frozenset[int]) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"'{field_name}' must be an integer.")
    if value not in allowed:
        raise ValueError(f"'{field_name}' must be one of {sorted(allowed)}, got {value}.")
    return value


def _validate_str_choice(value: Any, field_name: str, allowed: frozenset[str]) -> str:
    if not isinstance(value, str):
        raise ValueError(f"'{field_name}' must be a string.")
    cleaned = value.strip().upper()
    if cleaned not in allowed:
        raise ValueError(f"'{field_name}' must be one of {sorted(allowed)}, got '{value}'.")
    return cleaned


def validate_question_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize a single question payload dictionary."""
    if not isinstance(payload, dict):
        raise ValueError("Question payload must be a dictionary.")

    text = normalize_question_text(payload.get("text"))
    module_no = _validate_int_choice(payload.get("module_no"), "module_no", VALID_MODULES)
    marks = _validate_int_choice(payload.get("marks"), "marks", VALID_MARKS)
    co = _validate_str_choice(payload.get("co"), "co", VALID_COS)
    bloom = _validate_str_choice(payload.get("bloom"), "bloom", VALID_BLOOMS)

    setter_id_raw = payload.get("setter_id")
    if not isinstance(setter_id_raw, str) or not setter_id_raw.strip():
        raise ValueError("'setter_id' must be a non-empty string.")
    setter_id = setter_id_raw.strip()

    in_past_5_years = payload.get("in_past_5_years", False)
    if not isinstance(in_past_5_years, bool):
        raise ValueError("'in_past_5_years' must be a boolean.")

    past_years_raw = payload.get("past_years_appeared", [])
    if past_years_raw is None:
        past_years_raw = []
    if not isinstance(past_years_raw, list):
        raise ValueError("'past_years_appeared' must be a list of integer years.")

    past_years_appeared: list[int] = []
    for year in past_years_raw:
        if isinstance(year, bool) or not isinstance(year, int):
            raise ValueError("'past_years_appeared' entries must be integers.")
        past_years_appeared.append(year)

    return {
        "text": text,
        "module_no": module_no,
        "marks": marks,
        "co": co,
        "bloom": bloom,
        "setter_id": setter_id,
        "in_past_5_years": in_past_5_years,
        "past_years_appeared": past_years_appeared,
    }
