"""Text cleaning and normalization utilities for question ingestion."""

import re
import unicodedata

_CHAR_REPLACEMENTS = str.maketrans(
    {
        "\u2018": "'",   # Left single quotation mark
        "\u2019": "'",   # Right single quotation mark
        "\u201c": '"',   # Left double quotation mark
        "\u201d": '"',   # Right double quotation mark
        "\u2013": "-",   # En dash
        "\u2014": "-",   # Em dash
        "\u2212": "-",   # Minus sign
        "\u00a0": " ",   # Non-breaking space
    }
)


def normalize_question_text(text: str) -> str:
    """Clean and normalize question text to canonical ASCII-friendly form."""
    if not isinstance(text, str):
        raise ValueError("Question text must be a non-empty string.")

    normalized = unicodedata.normalize("NFKC", text)
    normalized = normalized.translate(_CHAR_REPLACEMENTS)
    normalized = re.sub(r"\s+", " ", normalized).strip()

    if not normalized:
        raise ValueError("Question text cannot be empty.")

    return normalized
