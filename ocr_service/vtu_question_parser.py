"""Heuristic VTU question segmentation and metadata extraction from OCR blocks."""

from __future__ import annotations

import os
import re
from typing import Any

VALID_MARKS = {2, 6, 8, 10, 12, 16, 20}

_MODULE_RE = re.compile(r"\b(?:module|unit)\s*[-:]?\s*([1-5])\b", re.IGNORECASE)
_OR_RE = re.compile(r"^\s*OR\s*$", re.IGNORECASE)
_Q_START_RE = re.compile(
    r"^\s*(?:Q\.?\s*\d{1,2}[a-zA-Z]?[\.\):]?|\d{1,2}\s*(?:\([a-zA-Z]\)|[a-zA-Z])?[\.\)])(?:\s+|$)"
)
# Split inline sub-questions inside a single merged layout/table block (e.g. "1a. ... 1b. ... 1c. ...")
_INLINE_SPLIT_RE = re.compile(
    r"(?<!^)(?<=\s)(?=(?:Q\.?\s*\d{1,2}[a-zA-Z]?[\.\):]|\d{1,2}[a-zA-Z][\.\)]|\d{1,2}\s*\([a-zA-Z]\))\s+)"
)
_MARKS_RE = re.compile(
    r"(?:\[\s*(\d{1,2})\s*\]|\(\s*(\d{1,2})\s*(?:marks?|m)\s*\)|\b(\d{1,2})\s*(?:marks?|m)\b)",
    re.IGNORECASE,
)
_CO_RE = re.compile(r"\b(CO\s*[1-5])\b", re.IGNORECASE)
_BLOOM_RE = re.compile(r"\b(L[1-6])\b", re.IGNORECASE)

_TABLE_HEADER_RE = re.compile(r"\[L\]\s*\[CO\]", re.IGNORECASE)
_TRAILING_LCPM_RE = re.compile(
    r"\s+([1-6])\s+([1-5])\s+(\d{1,2}(?:\s*,\s*\d{1,2})?)\s+(\d{1,2})\s*$"
)
_TRAILING_SINGLE_MARK_RE = re.compile(r"\s+(\d{1,2})\s*$")

_HEADER_NOISE_RE = re.compile(
    r"(?:^USN\b|^COURSE\s+CODE\b|^Course\s+Title\b|^Code:\s*|^Time:\s*\d|^Duration:\s*|"
    r"^Max[.,]?\s*Marks|^Academic\s+Year\b|^Program:\s*|^Department:\s*|^SEM\s+[IVX0-9]+|"
    r"^Date:\s*\d|^Instructions?:|Missing\s+data,\s*if\s+any|^PART\s+[ABC]\b|^OR\b|"
    r"^Q\.?\s*No\b|Institute\s+of\s+Technology|IA\s+Test|Mid\s+Sem|Semester\s+End\s+Examination|"
    r"^\[L\]\s*\[CO\]|^\s*\[(?:L|CO|PO|M)\]\s*$)",
    re.IGNORECASE,
)


def get_confidence_threshold() -> float:
    return float(os.getenv("OCR_CONFIDENCE_THRESHOLD", "0.80"))


def _is_tiny_noise(text: str) -> bool:
    stripped = text.strip()
    return not stripped or len(stripped) <= 2 or stripped.isdigit()


def _is_header_noise(text: str) -> bool:
    stripped = text.strip()
    if _is_tiny_noise(stripped):
        return True
    if _Q_START_RE.match(stripped) or _Q_START_RE.search(stripped[:30]):
        return False
    # Filter obvious college/exam banner or instruction blocks
    if _HEADER_NOISE_RE.search(stripped):
        # Guard against filtering a real long question that happens to mention "Duration" etc.
        if len(stripped) < 350 and not stripped.endswith("?"):
            return True
    return False


def _strip_inline_table_headers(text: str) -> tuple[str, bool]:
    """Remove leading table column headers like '[L] [Co] [PO] [M]'."""
    saw_header = bool(_TABLE_HEADER_RE.search(text))
    cleaned = re.sub(
        r"(?:\[(?:L|CO|PO|M)\]\s*){2,4}",
        "",
        text,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"^\s*[,;:\-\.]+\s*", "", cleaned)
    return cleaned.strip(), saw_header


def _extract_trailing_table_cols(text: str, saw_table_header: bool) -> tuple[str, dict[str, Any]]:
    """Extract trailing L CO PO M table columns cautiously."""
    meta: dict[str, Any] = {"bloom": None, "co": None, "marks": None}
    match = _TRAILING_LCPM_RE.search(text)
    if match:
        l_val, co_val, _po_val, m_val = match.groups()
        meta["bloom"] = f"L{l_val}"
        meta["co"] = f"CO{co_val}"
        meta["marks"] = int(m_val)
        return text[: match.start()].strip(), meta

    if saw_table_header:
        m_only = _TRAILING_SINGLE_MARK_RE.search(text)
        if m_only:
            val = int(m_only.group(1))
            if 1 <= val <= 20:
                meta["marks"] = val
                return text[: m_only.start()].strip(), meta

    return text, meta


def _extract_marks(text: str) -> int | None:
    matches = list(_MARKS_RE.finditer(text))
    if not matches:
        return None
    last = matches[-1]
    raw_val = next(g for g in last.groups() if g is not None)
    return int(raw_val)


def _extract_co(text: str) -> str | None:
    match = _CO_RE.search(text)
    if not match:
        return None
    return re.sub(r"\s+", "", match.group(1).upper())


def _extract_bloom(text: str) -> str | None:
    match = _BLOOM_RE.search(text)
    if not match:
        return None
    return match.group(1).upper()


def _merge_bboxes(bboxes: list[list[int] | None]) -> list[int] | None:
    valid = [b for b in bboxes if b and len(b) == 4]
    if not valid:
        return None
    return [
        min(b[0] for b in valid),
        min(b[1] for b in valid),
        max(b[2] for b in valid),
        max(b[3] for b in valid),
    ]


def _clean_question_prefix(text: str) -> str:
    cleaned = _Q_START_RE.sub("", text, count=1).strip()
    return cleaned if cleaned else text.strip()


def _expand_blocks(blocks: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], bool]:
    """Split merged blocks containing inline sub-question labels while preserving parent metadata."""
    expanded: list[dict[str, Any]] = []
    saw_table_header = False

    for blk in blocks:
        raw_text = (blk.get("text") or "").strip()
        if not raw_text:
            continue

        cleaned_hdr, had_hdr = _strip_inline_table_headers(raw_text)
        if had_hdr:
            saw_table_header = True
        if not cleaned_hdr:
            continue

        parts = _INLINE_SPLIT_RE.split(cleaned_hdr)
        for part in parts:
            p = part.strip()
            if not p:
                continue
            expanded.append(
                {
                    "text": p,
                    "page_index": blk.get("page_index", 1),
                    "bbox": blk.get("bbox"),
                    "crop_image": blk.get("crop_image"),
                    "confidence": blk.get("confidence"),
                }
            )
    return expanded, saw_table_header


def parse_blocks_to_draft_questions(
    blocks: list[dict[str, Any]],
    default_setter_id: str | None = None,
    confidence_threshold: float | None = None,
) -> list[dict[str, Any]]:
    """Segment ordered OCR blocks into VTU draft question payloads without inventing metadata."""
    threshold = get_confidence_threshold() if confidence_threshold is None else confidence_threshold
    setter = default_setter_id.strip() if isinstance(default_setter_id, str) and default_setter_id.strip() else None

    expanded_blocks, saw_table_header = _expand_blocks(blocks)

    current_module: int | None = None
    grouped: list[dict[str, Any]] = []
    active_group: dict[str, Any] | None = None

    def _flush_active() -> None:
        nonlocal active_group
        if active_group is not None and active_group["texts"]:
            grouped.append(active_group)
        active_group = None

    for blk in expanded_blocks:
        raw_text = blk["text"]

        # Track module headings like "MODULE 2" or "Unit - 3"
        mod_match = _MODULE_RE.search(raw_text)
        if mod_match and len(raw_text) <= 40:
            _flush_active()
            current_module = int(mod_match.group(1))
            continue

        # Ignore tiny stray table-cell numbers/punctuation without splitting an active question
        if _is_tiny_noise(raw_text):
            continue

        # Skip standalone "OR" separators and exam header/instruction noise
        if _OR_RE.match(raw_text) or _is_header_noise(raw_text):
            _flush_active()
            continue

        is_new_question = bool(_Q_START_RE.match(raw_text))
        if is_new_question or active_group is None:
            _flush_active()
            active_group = {
                "texts": [raw_text],
                "module_no": current_module,
                "source_page": blk.get("page_index", 1),
                "bboxes": [blk.get("bbox")],
                "crop_image": blk.get("crop_image"),
                "scores": [blk["confidence"]] if blk.get("confidence") is not None else [],
            }
        else:
            active_group["texts"].append(raw_text)
            active_group["bboxes"].append(blk.get("bbox"))
            if not active_group.get("crop_image") and blk.get("crop_image"):
                active_group["crop_image"] = blk.get("crop_image")
            if blk.get("confidence") is not None:
                active_group["scores"].append(blk["confidence"])

    _flush_active()

    drafts: list[dict[str, Any]] = []
    for idx, grp in enumerate(grouped, start=1):
        combined_raw = " ".join(grp["texts"]).strip()
        if _is_header_noise(combined_raw):
            continue

        body_text, table_meta = _extract_trailing_table_cols(combined_raw, saw_table_header)
        text = _clean_question_prefix(body_text)

        marks = table_meta["marks"] if table_meta["marks"] is not None else _extract_marks(combined_raw)
        co = table_meta["co"] or _extract_co(combined_raw)
        bloom = table_meta["bloom"] or _extract_bloom(combined_raw)
        module_no = grp["module_no"]

        scores = grp["scores"]
        avg_conf = round(sum(scores) / len(scores), 4) if scores else None

        warnings: list[str] = []
        if module_no is None:
            warnings.append("module_no not detected; please select 1..5.")
        if marks is None:
            warnings.append("marks not detected; please select from {2, 6, 8, 10, 12, 16, 20}.")
        elif marks not in VALID_MARKS:
            warnings.append(
                f"Extracted marks '{marks}' is outside backend allowed set {sorted(VALID_MARKS)}; update before confirming."
            )
        if co is None:
            warnings.append("co not detected; please select CO1..CO5.")
        if bloom is None:
            warnings.append("bloom not detected; please select L1..L6.")
        if setter is None:
            warnings.append("setter_id not provided; select an authorised setter.")
        if avg_conf is not None and avg_conf < threshold:
            warnings.append(f"Low OCR confidence ({avg_conf:.2f} < {threshold:.2f}); verify text against crop.")

        needs_review = bool(warnings) or any(v is None for v in (module_no, marks, co, bloom, setter))

        drafts.append(
            {
                "temp_id": f"draft-{idx}",
                "text": text,
                "module_no": module_no,
                "marks": marks,
                "co": co,
                "bloom": bloom,
                "setter_id": setter,
                "in_past_5_years": False,
                "past_years_appeared": [],
                "source_page": grp["source_page"],
                "bbox": _merge_bboxes(grp["bboxes"]),
                "crop_image": grp["crop_image"],
                "confidence": avg_conf,
                "needs_review": needs_review,
                "warnings": warnings,
            }
        )

    return drafts
