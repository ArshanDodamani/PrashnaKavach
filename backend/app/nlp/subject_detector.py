"""Smart Subject Auto-Detection & Cross-Subject Mismatch Guardrail for OCR Ingestion.

Detects the most likely (department, scheme_year, semester, course_code) from:
  1. VTU course-code regex in filename / extracted header text (strongest signal)
  2. Course title substring / token match
  3. Syllabus keyword overlap across extracted question text

Also checks individual questions for cross-subject contamination so questions
from one subject cannot accidentally be saved into another subject's bank.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from app.db.seed_data import SPM_SYLLABUS

# Match standard VTU course codes like 22CS51, 25EC51, 21CS32, 22ME51 even beside underscores
COURSE_CODE_RE = re.compile(r"(?<![A-Z0-9])([12][0-9][A-Z]{2,3}[0-9]{2,3})(?![A-Z0-9])")

# Curated syllabus keyword profiles keyed by course_code.
# 22CS51 / 25CS51 automatically inherit the canonical SPM_SYLLABUS keywords.
_SPM_KEYWORDS = sorted(
    {
        kw.lower()
        for mod in SPM_SYLLABUS
        for kw in mod.get("keywords", [])
    }
    | {"cocomo", "npv", "irr", "roi", "pert", "cpm", "agile", "scrum", "sprint", "gantt", "risk", "testing", "bva", "equivalence class", "function point"}
)

SUBJECT_KEYWORDS: Dict[str, List[str]] = {
    "22CS51": _SPM_KEYWORDS,
    "25CS51": _SPM_KEYWORDS + ["devops", "kanban", "velocity", "burn down", "burndown", "user story", "ci/cd"],
    "22CS32": [
        "data structure", "linked list", "doubly linked", "circular linked",
        "stack", "queue", "priority queue", "binary tree", "bst", "binary search tree",
        "avl tree", "b-tree", "traversal", "inorder", "preorder", "postorder",
        "graph", "bfs", "dfs", "dijkstra", "spanning tree", "hashing", "hash table",
        "postfix", "prefix", "infix", "recursion", "sparse matrix", "polynomial",
    ],
    "22ME51": [
        "machine element", "fatigue", "endurance limit", "soderberg", "goodman",
        "gerber", "stress concentration", "shaft", "torsion", "bending moment",
        "spur gear", "helical gear", "bevel gear", "worm gear", "journal bearing",
        "ball bearing", "roller bearing", "clutch", "brake", "spring", "riveted joint",
        "welded joint", "bolted joint", "factor of safety", "von mises", "mohr",
    ],
    "25EC51": [
        "digital signal", "dsp", "dft", "fft", "idft", "z-transform", "z transform",
        "fourier transform", "fir filter", "iir filter", "butterworth", "chebyshev",
        "impulse response", "convolution", "circular convolution", "linear convolution",
        "sampling theorem", "nyquist", "aliasing", "windowing", "hamming", "hanning",
        "bilinear transformation", "impulse invariance", "radix-2", "butterfly",
    ],
}

_STOPWORDS = {
    "and", "of", "the", "in", "for", "to", "with", "on", "a", "an", "&", "-",
}


def _count_keyword_hits(text_lower: str, keywords: List[str]) -> int:
    """Count distinct keyword/phrase hits inside normalized lowercase text."""
    hits = 0
    for kw in keywords:
        kw_l = kw.lower().strip()
        if not kw_l:
            continue
        if " " in kw_l or "-" in kw_l:
            if kw_l in text_lower:
                hits += 1
        else:
            if re.search(rf"\b{re.escape(kw_l)}\b", text_lower):
                hits += 1
    return hits


def _title_match_score(text_lower: str, title: str) -> float:
    """Fraction of meaningful course title tokens present in text (0.0 to 1.0)."""
    tokens = [
        t for t in re.findall(r"[a-z0-9]+", (title or "").lower())
        if len(t) >= 3 and t not in _STOPWORDS
    ]
    if not tokens:
        return 0.0
    matched = sum(1 for t in tokens if t in text_lower)
    return matched / len(tokens)


def _get_default_offerings() -> List[Dict[str, Any]]:
    from app.db.data_store import COURSE_OFFERINGS
    return COURSE_OFFERINGS


def detect_subject_from_ocr(
    filename: str,
    draft_questions: List[Dict[str, Any]],
    offerings: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Infer the target offering from filename, header text, and extracted questions."""
    offerings = offerings or _get_default_offerings()
    if not offerings:
        return {
            "detected": None,
            "confidence": 0,
            "confidence_level": "LOW",
            "signals": ["No course offerings configured."],
            "conflict": False,
            "conflict_message": None,
            "candidates": [],
        }

    filename_upper = (filename or "").upper()
    filename_lower = (filename or "").lower()
    all_q_text = " ".join(str(q.get("text", "")) for q in draft_questions)
    all_q_lower = all_q_text.lower()
    combined_lower = f"{filename_lower} {all_q_lower}"
    combined_upper = f"{filename_upper} {all_q_text.upper()}"

    # Signal 1: course codes mentioned in filename or extracted header/questions
    codes_in_filename = set(COURSE_CODE_RE.findall(filename_upper))
    codes_in_text = set(COURSE_CODE_RE.findall(combined_upper))
    known_codes = {str(o["course_code"]).upper() for o in offerings}
    header_code_hits = (codes_in_filename or codes_in_text) & known_codes

    # Score every offering
    scored: List[Dict[str, Any]] = []
    content_scores: List[tuple[str, int]] = []

    for off in offerings:
        code = str(off["course_code"]).upper()
        title = str(off.get("course_title", ""))
        keywords = SUBJECT_KEYWORDS.get(code, [])

        score = 0.0
        reasons: List[str] = []

        if code in codes_in_filename:
            score += 60.0
            reasons.append(f"Course code '{code}' found in filename")
        elif code in codes_in_text:
            score += 50.0
            reasons.append(f"Course code '{code}' found in document text")

        title_ratio = _title_match_score(combined_lower, title)
        if title_ratio >= 0.6:
            score += 25.0 * title_ratio
            reasons.append(f"Title match ({int(round(title_ratio * 100))}%)")

        kw_hits = _count_keyword_hits(all_q_lower, keywords)
        content_scores.append((code, kw_hits))
        if kw_hits > 0:
            kw_points = min(40.0, kw_hits * 7.5)
            score += kw_points
            reasons.append(f"{kw_hits} syllabus keyword hit(s)")

        scored.append({
            **off,
            "score": round(score, 1),
            "keyword_hits": kw_hits,
            "reasons": reasons,
        })

    scored.sort(key=lambda x: (-x["score"], -x["keyword_hits"]))
    best = scored[0]

    # Detect header vs content conflict
    conflict = False
    conflict_message: Optional[str] = None
    best_content_code, best_content_hits = max(content_scores, key=lambda kv: kv[1])
    if header_code_hits and best_content_hits >= 3:
        # Compare best content subject against header code subject(s)
        content_map = dict(content_scores)
        header_best_hits = max(content_map.get(c, 0) for c in header_code_hits)
        if (
            best_content_code not in header_code_hits
            and best_content_hits >= header_best_hits + 2
        ):
            # Ignore 22CS51 vs 25CS51 overlap since they share SPM syllabus
            if not ({best_content_code} | header_code_hits).issubset({"22CS51", "25CS51"}):
                conflict = True
                header_str = ", ".join(sorted(header_code_hits))
                conflict_message = (
                    f"Mismatch detected: header/filename indicates {header_str}, "
                    f"but question content strongly matches {best_content_code} "
                    f"({best_content_hits} keyword hits vs {header_best_hits})."
                )

    raw_score = best["score"]
    if raw_score <= 0:
        return {
            "detected": None,
            "confidence": 0,
            "confidence_level": "LOW",
            "signals": ["Could not confidently detect subject from filename or text. Please select manually."],
            "conflict": False,
            "conflict_message": None,
            "candidates": scored[:3],
        }

    confidence = min(99, max(20, int(round(raw_score))))
    if conflict:
        confidence = min(confidence, 55)
        confidence_level = "LOW"
    elif confidence >= 70:
        confidence_level = "HIGH"
    elif confidence >= 40:
        confidence_level = "MEDIUM"
    else:
        confidence_level = "LOW"

    return {
        "detected": {
            "department": best["department"],
            "scheme_year": best["scheme_year"],
            "semester": best["semester"],
            "course_code": best["course_code"],
            "course_title": best["course_title"],
        },
        "confidence": confidence,
        "confidence_level": confidence_level,
        "signals": best["reasons"],
        "conflict": conflict,
        "conflict_message": conflict_message,
        "candidates": [
            {
                "department": c["department"],
                "scheme_year": c["scheme_year"],
                "semester": c["semester"],
                "course_code": c["course_code"],
                "course_title": c["course_title"],
                "score": c["score"],
                "keyword_hits": c["keyword_hits"],
            }
            for c in scored[:3]
        ],
    }


def check_question_syllabus_match(
    text: str,
    target_course_code: str,
    offerings: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Check whether a single question matches target_course_code or looks like a DIFFERENT subject."""
    offerings = offerings or _get_default_offerings()
    target_code = (target_course_code or "22CS51").strip().upper()
    text_lower = (text or "").lower()

    target_keywords = SUBJECT_KEYWORDS.get(target_code, [])
    target_hits = _count_keyword_hits(text_lower, target_keywords)

    # Find strongest non-equivalent other subject
    best_other_code: Optional[str] = None
    best_other_title: Optional[str] = None
    best_other_hits = 0

    for off in offerings:
        code = str(off["course_code"]).upper()
        if code == target_code:
            continue
        # 22CS51 and 25CS51 share SPM core syllabus — never treat them as cross-subject contamination
        if {code, target_code} == {"22CS51", "25CS51"}:
            continue
        hits = _count_keyword_hits(text_lower, SUBJECT_KEYWORDS.get(code, []))
        if hits > best_other_hits:
            best_other_hits = hits
            best_other_code = code
            best_other_title = str(off.get("course_title", ""))

    # Strong cross-subject contamination check
    if best_other_code and best_other_hits >= 2 and target_hits == 0:
        return {
            "status": "MISMATCH",
            "target_course_code": target_code,
            "target_hits": target_hits,
            "best_other_code": best_other_code,
            "best_other_title": best_other_title,
            "best_other_hits": best_other_hits,
            "reason": (
                f"Matches {best_other_code} ({best_other_title}) with {best_other_hits} keyword hits "
                f"and 0 hits for {target_code}."
            ),
        }

    if best_other_code and best_other_hits >= 3 and best_other_hits > target_hits * 2:
        return {
            "status": "MISMATCH",
            "target_course_code": target_code,
            "target_hits": target_hits,
            "best_other_code": best_other_code,
            "best_other_title": best_other_title,
            "best_other_hits": best_other_hits,
            "reason": (
                f"Stronger match for {best_other_code} ({best_other_hits} hits) "
                f"than {target_code} ({target_hits} hits)."
            ),
        }

    if target_hits == 0 and len(target_keywords) > 0:
        return {
            "status": "WARN",
            "target_course_code": target_code,
            "target_hits": 0,
            "best_other_code": best_other_code,
            "best_other_title": best_other_title,
            "best_other_hits": best_other_hits,
            "reason": f"No direct syllabus keyword matched for {target_code}; please verify manually.",
        }

    return {
        "status": "MATCH",
        "target_course_code": target_code,
        "target_hits": target_hits,
        "best_other_code": None,
        "best_other_title": None,
        "best_other_hits": 0,
        "reason": f"Matched {target_hits} syllabus keyword(s) for {target_code}.",
    }
