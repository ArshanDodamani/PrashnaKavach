"""
Stage 02: Quality Gate Validation Engine.

Provides:
- Statistical NLP spellchecking (pyspellchecker) with dynamic syllabus vocabulary
- Question formatting and grammar sanity validation
- Syllabus boundary verification and multi-module ambiguity detection
- Bloom's taxonomy classification integration
- CO1-CO5 and PO1-PO12 tagging with strict override validation
- Stage 03 semantic duplicate detection integration via dependency injection
  or dynamic loading of Dedup-Calibrate-Engine
"""

from __future__ import annotations

import importlib.util
import os
import re
import sys
from pathlib import Path
from typing import Any, Callable, Iterable

from spellchecker import SpellChecker

try:
    from .bloom_classifier import BloomClassifier, bloom_classifier
    from .syllabus_data import (
        MODULE_PO_MAP,
        SPM_SYLLABUS,
        TECHNICAL_VOCABULARY,
        VALID_COS,
        VALID_MODULES,
        VALID_POS,
        extract_syllabus_vocabulary,
    )
except ImportError:  # pragma: no cover - direct script execution fallback
    from bloom_classifier import BloomClassifier, bloom_classifier
    from syllabus_data import (
        MODULE_PO_MAP,
        SPM_SYLLABUS,
        TECHNICAL_VOCABULARY,
        VALID_COS,
        VALID_MODULES,
        VALID_POS,
        extract_syllabus_vocabulary,
    )

MIN_QUESTION_LENGTH: int = 15
DEFAULT_SYLLABUS_MIN_SCORE: float = 1.0
DEFAULT_AMBIGUITY_MARGIN: float = 0.5
DEFAULT_DUPLICATE_THRESHOLD: float = 0.88

# Highly specific single-word SPM/CS terms and acronyms that carry full domain signal.
_HIGH_SPECIFICITY_SINGLE_TERMS: frozenset[str] = frozenset(
    {
        "cocomo",
        "wbs",
        "cpm",
        "pert",
        "fpa",
        "npv",
        "irr",
        "eva",
        "evm",
        "cpi",
        "spi",
        "rrl",
        "rbs",
        "albrecht",
        "boehm",
        "maslow",
        "herzberg",
        "tuckman",
        "vroom",
        "scrum",
    }
)

# Common single English/CS words that appear in syllabus keywords; require
# co-occurrence with another keyword or SPM context to avoid false positives.
_COMMON_SINGLE_TERMS: frozenset[str] = frozenset(
    {
        "activities",
        "analogy",
        "agile",
        "contingency",
        "control",
        "float",
        "leadership",
        "loc",
        "monitoring",
        "precedence",
        "prototyping",
        "risk",
        "slack",
        "spiral",
        "waterfall",
    }
)

_SPM_CONTEXT_TERMS: frozenset[str] = frozenset(
    {
        "software",
        "project",
        "projects",
        "estimation",
        "schedule",
        "scheduling",
        "network",
        "planning",
        "effort",
        "management",
        "team",
        "teams",
        "sdlc",
        "lifecycle",
    }
)

_TOKEN_RE = re.compile(r"\b[a-zA-Z]{2,}\b")
_REPEATED_PUNCT_RE = re.compile(r"[?!]{2,}|\.{2,}")
_CONSECUTIVE_WORD_RE = re.compile(r"\b([a-zA-Z]+)\s+\1\b", re.IGNORECASE)
_WHITESPACE_RE = re.compile(r"\s+")

DuplicateCheckerFn = Callable[..., dict[str, Any]]


def _match_case(original: str, replacement: str) -> str:
    if original.isupper():
        return replacement.upper()
    if original[:1].isupper():
        return replacement[:1].upper() + replacement[1:]
    return replacement


def _apply_suggestions_to_text(text: str, typos: list[dict[str, str]]) -> str:
    """
    Build a cleaned suggestion string without mutating the caller's input.
    Uses whole-word boundaries so valid words containing typo substrings are untouched.
    """
    cleaned = _WHITESPACE_RE.sub(" ", text).strip()
    for entry in typos:
        typo = entry["typo"]
        suggestion = entry["suggestion"]
        if not typo or suggestion == typo:
            continue
        pattern = re.compile(r"\b" + re.escape(typo) + r"\b", re.IGNORECASE)
        cleaned = pattern.sub(lambda m: _match_case(m.group(0), suggestion), cleaned)
    return cleaned


def _keyword_in_text(keyword: str, normalized_text: str) -> bool:
    """
    Match keyword/phrase with word boundaries, allowing space/hyphen equivalence
    (e.g., 'stepwise planning' vs 'step wise planning', 'cost-benefit' vs 'cost benefit').
    """
    kw_lower = keyword.strip().lower()
    if not kw_lower:
        return False

    escaped = re.escape(kw_lower)
    flexible_pattern = escaped.replace(r"\-", r"[\s-]+").replace(r"\ ", r"[\s-]+")
    # Also support 'stepwise' <-> 'step wise' style compound terms
    if kw_lower == "stepwise planning":
        flexible_pattern = r"step[\s-]*wise[\s-]+planning"
    elif kw_lower == "step wise planning":
        flexible_pattern = r"step[\s-]*wise[\s-]+planning"

    pattern = re.compile(r"(?<!\w)" + flexible_pattern + r"(?!\w)", re.IGNORECASE)
    return bool(pattern.search(normalized_text))


def _score_keyword(keyword: str, has_spm_context: bool) -> float:
    """Compute a deterministic specificity weight for a matched syllabus keyword."""
    kw_lower = keyword.strip().lower()
    parts = [p for p in re.split(r"[\s-]+", kw_lower) if p]
    if len(parts) >= 2:
        return 1.5
    if kw_lower in _HIGH_SPECIFICITY_SINGLE_TERMS:
        return 1.0
    if kw_lower in _COMMON_SINGLE_TERMS:
        return 0.7 if has_spm_context else 0.45
    # Unknown/custom syllabus single-word keyword
    return 0.85 if has_spm_context else 0.75


def _load_stage03_duplicate_checker() -> DuplicateCheckerFn | None:
    """
    Dynamically load Stage 03's public `check_new_question_duplicates` function
    from `Dedup-Calibrate-Engine/dedup_engine.py` without modifying Stage 03 files.
    Returns None if Stage 03 or its ML dependencies are unavailable.
    """
    repo_root = Path(__file__).resolve().parent.parent
    dedup_dir = repo_root / "Dedup-Calibrate-Engine"
    dedup_file = dedup_dir / "dedup_engine.py"
    if not dedup_file.is_file():
        return None

    dedup_dir_str = str(dedup_dir)
    added_to_path = False
    if dedup_dir_str not in sys.path:
        sys.path.insert(0, dedup_dir_str)
        added_to_path = True

    try:
        module_name = "_prashnakavach_stage03_dedup_engine"
        if module_name in sys.modules:
            mod = sys.modules[module_name]
        else:
            spec = importlib.util.spec_from_file_location(module_name, dedup_file)
            if spec is None or spec.loader is None:
                return None
            mod = importlib.util.module_from_spec(spec)
            sys.modules[module_name] = mod
            spec.loader.exec_module(mod)
        fn = getattr(mod, "check_new_question_duplicates", None)
        return fn if callable(fn) else None
    except Exception:
        return None
    finally:
        if added_to_path and dedup_dir_str in sys.path:
            try:
                sys.path.remove(dedup_dir_str)
            except ValueError:
                pass


class QualityGate:
    """
    Stage 02 Quality Gate Service.

    Coordinates spellchecking, formatting validation, syllabus boundary checking,
    Bloom classification, CO/PO tagging, and Stage 03 duplicate integration.
    """

    _DEFAULT_SPELLCHECKER: SpellChecker | None = None

    @classmethod
    def _build_spellchecker(
        cls,
        syllabus_modules: Iterable[dict[str, Any]] | None = None,
        extra_vocabulary: Iterable[str] | None = None,
    ) -> SpellChecker:
        if syllabus_modules is None and extra_vocabulary is None:
            if cls._DEFAULT_SPELLCHECKER is not None:
                return cls._DEFAULT_SPELLCHECKER

        spell = SpellChecker(language="en")
        domain_vocab = extract_syllabus_vocabulary(
            syllabus_modules=syllabus_modules,
            extra_terms=extra_vocabulary,
        )
        spell.word_frequency.load_words(domain_vocab)

        if syllabus_modules is None and extra_vocabulary is None:
            cls._DEFAULT_SPELLCHECKER = spell
        return spell

    @classmethod
    def check_spelling_and_grammar(
        cls,
        text: str | None,
        syllabus_modules: Iterable[dict[str, Any]] | None = None,
        extra_vocabulary: Iterable[str] | None = None,
    ) -> dict[str, Any]:
        """
        Validate spelling using pyspellchecker + dynamic syllabus vocabulary and
        check formatting rules (length, ending punctuation, repeated punctuation,
        consecutive duplicate words). Never mutates the original input.
        """
        if not isinstance(text, str) or not text.strip():
            return {
                "passed": False,
                "typos": [],
                "warnings": ["Question text must be a non-empty string."],
                "clean_text": "",
            }

        spell = cls._build_spellchecker(
            syllabus_modules=syllabus_modules,
            extra_vocabulary=extra_vocabulary,
        )

        raw_tokens = _TOKEN_RE.findall(text)
        # Skip valid all-caps acronyms (e.g., WBS, COCOMO, NPV, EVA).
        candidate_tokens: list[str] = [
            tok.lower()
            for tok in raw_tokens
            if len(tok) >= 2 and not tok.isupper()
        ]

        unknown_tokens = spell.unknown(candidate_tokens)
        typos: list[dict[str, str]] = []
        seen_typos: set[str] = set()

        for tok in candidate_tokens:
            if tok in unknown_tokens and tok not in seen_typos:
                seen_typos.add(tok)
                correction = spell.correction(tok)
                typos.append(
                    {
                        "typo": tok,
                        "suggestion": correction if correction else tok,
                    }
                )

        stripped = text.strip()
        warnings: list[str] = []

        if len(stripped) < MIN_QUESTION_LENGTH:
            warnings.append(
                f"Question statement is too short (< {MIN_QUESTION_LENGTH} characters)."
            )
        if not stripped.endswith(("?", ".")):
            warnings.append(
                "Question must end with a question mark (?) or period (.)."
            )
        if _REPEATED_PUNCT_RE.search(stripped):
            warnings.append("Repeated punctuation detected (e.g., '??' or '!!').")
        if _CONSECUTIVE_WORD_RE.search(stripped):
            warnings.append("Consecutive repeated word detected.")

        clean_text = _apply_suggestions_to_text(text, typos)
        passed = len(typos) == 0 and len(warnings) == 0

        return {
            "passed": passed,
            "typos": typos,
            "warnings": warnings,
            "clean_text": clean_text,
        }

    @classmethod
    def validate_syllabus_match(
        cls,
        text: str | None,
        syllabus_modules: list[dict[str, Any]] | None,
        target_module: int | None = None,
        min_score_threshold: float = DEFAULT_SYLLABUS_MIN_SCORE,
        ambiguity_margin: float = DEFAULT_AMBIGUITY_MARGIN,
    ) -> dict[str, Any]:
        """
        Analyze a question against all syllabus modules, compute weighted match scores,
        verify syllabus membership, check target_module consistency, and detect ambiguity.
        """
        warnings: list[str] = []

        if not isinstance(text, str) or not text.strip():
            return {
                "in_syllabus": False,
                "matched_module": None,
                "match_score": 0.0,
                "is_target_consistent": False,
                "matched_keywords": [],
                "warnings": ["Cannot validate syllabus match for empty question text."],
                "is_ambiguous": False,
                "module_scores": [],
            }

        modules = syllabus_modules if syllabus_modules is not None else SPM_SYLLABUS
        if not isinstance(modules, list) or not modules:
            return {
                "in_syllabus": False,
                "matched_module": None,
                "match_score": 0.0,
                "is_target_consistent": False,
                "matched_keywords": [],
                "warnings": ["Syllabus modules list is empty or invalid."],
                "is_ambiguous": False,
                "module_scores": [],
            }

        if target_module is not None:
            if isinstance(target_module, bool) or not isinstance(target_module, int):
                warnings.append(f"Invalid target_module type: {target_module!r}.")
            elif target_module not in {m.get("module_no") for m in modules if isinstance(m, dict)}:
                warnings.append(
                    f"Target module {target_module} does not exist in active syllabus."
                )

        normalized_text = _WHITESPACE_RE.sub(" ", text.lower()).strip()
        text_tokens = set(_TOKEN_RE.findall(normalized_text))
        has_spm_context = bool(text_tokens & _SPM_CONTEXT_TERMS)

        module_scores: list[dict[str, Any]] = []
        for mod in modules:
            if not isinstance(mod, dict) or "module_no" not in mod:
                continue
            mod_no = mod["module_no"]
            keywords = mod.get("keywords") or []

            matched_kws: list[str] = []
            score = 0.0
            for kw in keywords:
                if isinstance(kw, str) and _keyword_in_text(kw, normalized_text):
                    matched_kws.append(kw)
                    score += _score_keyword(kw, has_spm_context=has_spm_context)

            # Bonus if multiple distinct keywords matched in the same module
            if len(matched_kws) >= 2:
                score += 0.25 * (len(matched_kws) - 1)

            module_scores.append(
                {
                    "module_no": mod_no,
                    "title": mod.get("title", f"Module {mod_no}"),
                    "matched_keywords": matched_kws,
                    "match_score": round(score, 3),
                }
            )

        # Deterministic sort: highest score, then target_module tie-breaker, then module_no asc
        module_scores.sort(
            key=lambda item: (
                item["match_score"],
                1 if (target_module is not None and item["module_no"] == target_module) else 0,
                -item["module_no"],
            ),
            reverse=True,
        )

        if not module_scores or module_scores[0]["match_score"] == 0.0:
            warnings.append(
                "No syllabus keywords matched; question appears out of syllabus."
            )
            return {
                "in_syllabus": False,
                "matched_module": None,
                "match_score": 0.0,
                "is_target_consistent": False,
                "matched_keywords": [],
                "warnings": warnings,
                "is_ambiguous": False,
                "module_scores": module_scores,
            }

        top = module_scores[0]
        top_score = top["match_score"]
        in_syllabus = top_score >= min_score_threshold

        if not in_syllabus:
            warnings.append(
                f"Low syllabus confidence (score={top_score} < threshold={min_score_threshold}); "
                "insufficient domain evidence to confirm syllabus membership."
            )
            return {
                "in_syllabus": False,
                "matched_module": top["module_no"],
                "match_score": top_score,
                "is_target_consistent": False,
                "matched_keywords": top["matched_keywords"],
                "warnings": warnings,
                "is_ambiguous": False,
                "module_scores": module_scores,
            }

        is_ambiguous = False
        if len(module_scores) > 1:
            runner_up = module_scores[1]
            if (
                runner_up["match_score"] >= min_score_threshold
                and (top_score - runner_up["match_score"]) <= ambiguity_margin
            ):
                is_ambiguous = True
                warnings.append(
                    f"Ambiguous syllabus match: Module {top['module_no']} "
                    f"(score={top_score}) closely competes with Module "
                    f"{runner_up['module_no']} (score={runner_up['match_score']})."
                )

        is_consistent = (target_module is None) or (target_module == top["module_no"])
        if not is_consistent and target_module is not None:
            warnings.append(
                f"Module mismatch: question aligns best with Module {top['module_no']} "
                f"rather than target Module {target_module}."
            )

        return {
            "in_syllabus": True,
            "matched_module": top["module_no"],
            "match_score": top_score,
            "is_target_consistent": is_consistent,
            "matched_keywords": top["matched_keywords"],
            "warnings": warnings,
            "is_ambiguous": is_ambiguous,
            "module_scores": module_scores,
        }

    @classmethod
    def tag_co_and_po(
        cls,
        module_no: Any,
        co: str | None = None,
        po_tags: list[str] | None = None,
        module_po_map: dict[int, list[str]] | None = None,
        strict: bool = False,
    ) -> dict[str, Any]:
        """
        Assign and validate Course Outcome (CO1–CO5) and Program Outcomes (PO1–PO12).

        Preserves valid setter overrides and rejects invalid module numbers,
        invalid CO values, or invalid PO tags.
        """
        po_map = module_po_map if module_po_map is not None else MODULE_PO_MAP
        warnings: list[str] = []
        errors: list[str] = []

        if isinstance(module_no, bool) or not isinstance(module_no, int) or module_no not in VALID_MODULES:
            msg = f"Invalid module number {module_no!r}; expected integer between 1 and 5."
            if strict:
                raise ValueError(msg)
            return {
                "valid": False,
                "co": None,
                "po_tags": [],
                "warnings": [msg],
                "errors": [msg],
            }

        default_co = f"CO{module_no}"
        resolved_co: str | None = default_co

        if co is not None:
            if not isinstance(co, str) or not co.strip():
                msg = f"Invalid CO override {co!r}; expected one of {sorted(VALID_COS)}."
                errors.append(msg)
                warnings.append(msg)
                resolved_co = None
            else:
                normalized_co = co.strip().upper()
                if normalized_co not in VALID_COS:
                    msg = (
                        f"Invalid CO override '{co}'; must be between CO1 and CO5."
                    )
                    errors.append(msg)
                    warnings.append(msg)
                    resolved_co = None
                else:
                    resolved_co = normalized_co
                    if resolved_co != default_co:
                        warnings.append(
                            f"Setter CO override '{resolved_co}' differs from default '{default_co}' for Module {module_no}."
                        )

        default_pos = list(po_map.get(module_no, ["PO1", "PO11"]))
        resolved_pos: list[str] = default_pos

        if po_tags is not None:
            if not isinstance(po_tags, (list, tuple)) or len(po_tags) == 0:
                msg = "Invalid PO tags override: must be a non-empty list of PO1–PO12 tags."
                errors.append(msg)
                warnings.append(msg)
                resolved_pos = []
            else:
                normalized_pos: list[str] = []
                invalid_pos: list[Any] = []
                seen_pos: set[str] = set()
                for tag in po_tags:
                    if not isinstance(tag, str) or not tag.strip():
                        invalid_pos.append(tag)
                        continue
                    norm = tag.strip().upper()
                    if norm not in VALID_POS:
                        invalid_pos.append(tag)
                        continue
                    if norm not in seen_pos:
                        seen_pos.add(norm)
                        normalized_pos.append(norm)

                if invalid_pos or not normalized_pos:
                    msg = (
                        f"Invalid PO override value(s) {invalid_pos!r}; "
                        "each PO tag must be between PO1 and PO12."
                    )
                    errors.append(msg)
                    warnings.append(msg)
                    resolved_pos = []
                else:
                    resolved_pos = normalized_pos

        if strict and errors:
            raise ValueError("; ".join(errors))

        return {
            "valid": len(errors) == 0,
            "co": resolved_co,
            "po_tags": resolved_pos,
            "warnings": warnings,
            "errors": errors,
        }

    @classmethod
    def _run_duplicate_check(
        cls,
        candidate_text: str,
        module_no: int,
        existing_bank: list[dict[str, Any]] | None = None,
        duplicate_checker: DuplicateCheckerFn | None = None,
        duplicate_threshold: float = DEFAULT_DUPLICATE_THRESHOLD,
    ) -> dict[str, Any]:
        """
        Integrate with Stage 03 semantic duplicate detection without reimplementing it.
        Explicitly reports when duplicate verification could not be performed.
        """
        if not candidate_text.strip() or module_no not in VALID_MODULES:
            return {
                "checked": False,
                "service_available": duplicate_checker is not None,
                "has_duplicate": None,
                "max_similarity": None,
                "threshold": duplicate_threshold,
                "matches": [],
                "status": "SKIPPED_INVALID_INPUT",
                "reason": "Question text or module_no is invalid for duplicate checking.",
            }

        checker = duplicate_checker
        if checker is None and existing_bank is not None:
            checker = _load_stage03_duplicate_checker()

        if checker is None:
            reason = (
                "No Stage 03 duplicate service or existing question bank provided."
                if existing_bank is None
                else "Stage 03 duplicate detection service (Dedup-Calibrate-Engine) is unavailable."
            )
            return {
                "checked": False,
                "service_available": False,
                "has_duplicate": None,
                "max_similarity": None,
                "threshold": duplicate_threshold,
                "matches": [],
                "status": "NOT_PERFORMED",
                "reason": reason,
            }

        bank = existing_bank if existing_bank is not None else []
        try:
            try:
                raw_res = checker(
                    new_question=candidate_text,
                    module_no=module_no,
                    existing_bank=bank,
                    duplicate_threshold=duplicate_threshold,
                )
            except TypeError:
                raw_res = checker(candidate_text, module_no, bank)

            if not isinstance(raw_res, dict) or "max_similarity" not in raw_res:
                raise ValueError("Duplicate checker returned an invalid response structure.")

            max_sim = round(float(raw_res["max_similarity"]), 4)
            has_dup = bool(raw_res.get("has_duplicate", max_sim > duplicate_threshold))
            if max_sim > duplicate_threshold:
                has_dup = True
            matches = list(raw_res.get("matches") or [])

            return {
                "checked": True,
                "service_available": True,
                "has_duplicate": has_dup,
                "max_similarity": max_sim,
                "threshold": duplicate_threshold,
                "matches": matches,
                "status": "DUPLICATE_DETECTED" if has_dup else "UNIQUE",
                "reason": (
                    f"Similarity {max_sim} exceeds threshold {duplicate_threshold}."
                    if has_dup
                    else "No near-exact duplicate detected."
                ),
            }
        except Exception as exc:
            return {
                "checked": False,
                "service_available": False,
                "has_duplicate": None,
                "max_similarity": None,
                "threshold": duplicate_threshold,
                "matches": [],
                "status": "SERVICE_ERROR",
                "reason": f"Stage 03 duplicate check failed: {exc}",
            }

    @classmethod
    def run_full_quality_check(
        cls,
        text: str | None,
        module_no: Any,
        syllabus_modules: list[dict[str, Any]] | None = None,
        co: str | None = None,
        po_tags: list[str] | None = None,
        *,
        existing_bank: list[dict[str, Any]] | None = None,
        duplicate_checker: DuplicateCheckerFn | None = None,
        duplicate_threshold: float = DEFAULT_DUPLICATE_THRESHOLD,
        require_duplicate_check: bool = True,
        needs_revalidation: bool = False,
        module_po_map: dict[int, list[str]] | None = None,
        min_syllabus_score: float = DEFAULT_SYLLABUS_MIN_SCORE,
    ) -> dict[str, Any]:
        """
        Primary Stage 02 orchestration pipeline combining:
        1. Text, spelling, and formatting validation
        2. Syllabus boundary and target module verification
        3. Bloom taxonomy classification (L1–L6)
        4. CO1–CO5 and PO1–PO12 tagging & override validation
        5. Stage 03 semantic duplicate detection integration
        """
        active_syllabus = syllabus_modules if syllabus_modules is not None else SPM_SYLLABUS

        spell_res = cls.check_spelling_and_grammar(
            text=text,
            syllabus_modules=active_syllabus,
        )

        # Evaluate syllabus against clean_text suggestion if raw text had minor typos?
        # Wait: evaluate against raw text first, and pass clean_text only if raw text is valid string.
        raw_text_safe = text if isinstance(text, str) else ""
        syllabus_res = cls.validate_syllabus_match(
            text=raw_text_safe,
            syllabus_modules=active_syllabus,
            target_module=module_no if isinstance(module_no, int) and not isinstance(module_no, bool) else None,
            min_score_threshold=min_syllabus_score,
        )

        bloom_res = BloomClassifier.classify(raw_text_safe)
        co_po_res = cls.tag_co_and_po(
            module_no=module_no,
            co=co,
            po_tags=po_tags,
            module_po_map=module_po_map,
            strict=False,
        )

        valid_module_int = (
            module_no
            if isinstance(module_no, int) and not isinstance(module_no, bool) and module_no in VALID_MODULES
            else -1
        )
        dup_res = cls._run_duplicate_check(
            candidate_text=spell_res["clean_text"] or raw_text_safe,
            module_no=valid_module_int,
            existing_bank=existing_bank,
            duplicate_checker=duplicate_checker,
            duplicate_threshold=duplicate_threshold,
        )

        all_warnings: list[str] = []
        for source_warnings in (
            spell_res["warnings"],
            syllabus_res["warnings"],
            co_po_res["warnings"],
        ):
            for w in source_warnings:
                if w not in all_warnings:
                    all_warnings.append(w)

        if dup_res["checked"]:
            if dup_res["has_duplicate"]:
                all_warnings.append(
                    f"Near-exact duplicate detected (max_similarity={dup_res['max_similarity']} > {duplicate_threshold})."
                )
        else:
            all_warnings.append(f"Duplicate check not performed: {dup_res['reason']}")

        stage02_passed = bool(
            spell_res["passed"]
            and syllabus_res["in_syllabus"]
            and syllabus_res["is_target_consistent"]
            and co_po_res["valid"]
        )

        if dup_res["checked"]:
            max_sim = dup_res["max_similarity"]
            is_unique = (max_sim is not None) and (max_sim <= duplicate_threshold) and (not dup_res["has_duplicate"])
            can_ingest = bool(stage02_passed and is_unique)
        else:
            # Never silently treat an unavailable duplicate service as proof of uniqueness.
            can_ingest = False if require_duplicate_check else stage02_passed

        return {
            "passed": stage02_passed,
            "can_ingest": can_ingest,
            "clean_text": spell_res["clean_text"],
            "typos": spell_res["typos"],
            "warnings": all_warnings,
            "syllabus_validation": syllabus_res,
            "bloom": bloom_res["bloom_level"],
            "bloom_confidence": bloom_res["confidence"],
            "bloom_details": bloom_res,
            "co": co_po_res["co"],
            "po_tags": co_po_res["po_tags"],
            "duplicate_check": dup_res,
            "needs_revalidation": bool(needs_revalidation),
            # Compatibility fields matching backend/app/nlp/quality_gate.py & AuthoringTab.tsx
            "spelling": spell_res,
            "syllabus": syllabus_res,
            "suggested_co": co_po_res["co"],
            "suggested_pos": co_po_res["po_tags"],
        }


quality_gate = QualityGate()


def check_spelling_and_grammar(
    text: str | None,
    syllabus_modules: Iterable[dict[str, Any]] | None = None,
    extra_vocabulary: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Check spelling and formatting of a question without mutating original text."""
    return quality_gate.check_spelling_and_grammar(
        text=text,
        syllabus_modules=syllabus_modules,
        extra_vocabulary=extra_vocabulary,
    )


def validate_syllabus_match(
    text: str | None,
    syllabus_modules: list[dict[str, Any]] | None,
    target_module: int | None = None,
    min_score_threshold: float = DEFAULT_SYLLABUS_MIN_SCORE,
    ambiguity_margin: float = DEFAULT_AMBIGUITY_MARGIN,
) -> dict[str, Any]:
    """Validate whether a question belongs to the syllabus and matches target_module."""
    return quality_gate.validate_syllabus_match(
        text=text,
        syllabus_modules=syllabus_modules,
        target_module=target_module,
        min_score_threshold=min_score_threshold,
        ambiguity_margin=ambiguity_margin,
    )


def run_full_quality_check(
    text: str | None,
    module_no: Any,
    syllabus_modules: list[dict[str, Any]] | None = None,
    co: str | None = None,
    po_tags: list[str] | None = None,
    *,
    existing_bank: list[dict[str, Any]] | None = None,
    duplicate_checker: DuplicateCheckerFn | None = None,
    duplicate_threshold: float = DEFAULT_DUPLICATE_THRESHOLD,
    require_duplicate_check: bool = True,
    needs_revalidation: bool = False,
    module_po_map: dict[int, list[str]] | None = None,
    min_syllabus_score: float = DEFAULT_SYLLABUS_MIN_SCORE,
) -> dict[str, Any]:
    """Run the complete Stage 02 Quality Gate validation pipeline."""
    return quality_gate.run_full_quality_check(
        text=text,
        module_no=module_no,
        syllabus_modules=syllabus_modules,
        co=co,
        po_tags=po_tags,
        existing_bank=existing_bank,
        duplicate_checker=duplicate_checker,
        duplicate_threshold=duplicate_threshold,
        require_duplicate_check=require_duplicate_check,
        needs_revalidation=needs_revalidation,
        module_po_map=module_po_map,
        min_syllabus_score=min_syllabus_score,
    )
