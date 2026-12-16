"""
Bloom's Revised Taxonomy Classifier (L1–L6) for Stage 02: Quality Gate.

Uses transparent, deterministic, rule-based action-verb scoring across all six
cognitive levels (Remember, Understand, Apply, Analyze, Evaluate, Create), with
multi-verb support, ambiguity detection, and human-readable explanations.
"""

from __future__ import annotations

import re
from typing import Any

BLOOM_LEVELS: tuple[str, ...] = ("L1", "L2", "L3", "L4", "L5", "L6")

BLOOM_LEVEL_NAMES: dict[str, str] = {
    "L1": "Remember",
    "L2": "Understand",
    "L3": "Apply",
    "L4": "Analyze",
    "L5": "Evaluate",
    "L6": "Create",
}

BLOOM_COGNITIVE_RANK: dict[str, int] = {
    "L1": 1,
    "L2": 2,
    "L3": 3,
    "L4": 4,
    "L5": 5,
    "L6": 6,
}

# Primary and supporting action verbs per Revised Bloom's Taxonomy level.
BLOOM_ACTION_VERBS: dict[str, list[str]] = {
    "L1": [
        "define",
        "list",
        "identify",
        "name",
        "state",
        "recall",
        "mention",
        "label",
        "match",
        "tabulate",
        "what is",
        "what are",
        "who",
        "when",
        "where",
    ],
    "L2": [
        "explain",
        "describe",
        "summarize",
        "summarise",
        "discuss",
        "interpret",
        "illustrate",
        "outline",
        "paraphrase",
        "clarify",
        "classify",
        "review",
        "give example",
    ],
    "L3": [
        "calculate",
        "demonstrate",
        "solve",
        "apply",
        "implement",
        "compute",
        "determine",
        "use",
        "execute",
        "employ",
        "estimate",
        "show how",
        "find",
    ],
    "L4": [
        "analyze",
        "analyse",
        "differentiate",
        "compare",
        "examine",
        "distinguish",
        "contrast",
        "categorize",
        "investigate",
        "break down",
        "correlate",
    ],
    "L5": [
        "evaluate",
        "justify",
        "assess",
        "critique",
        "defend",
        "criticize",
        "argue",
        "appraise",
        "recommend",
        "prioritize",
        "judge",
        "validate",
        "rate",
    ],
    "L6": [
        "design",
        "formulate",
        "develop",
        "construct",
        "propose",
        "devise",
        "plan",
        "architect",
        "synthesize",
        "synthesise",
        "generate",
        "build",
        "compose",
        "create",
    ],
}

_SENTENCE_SPLIT_RE = re.compile(r"[.?!;\n]+")
_CLAUSE_PREFIX_TOKENS = 3
_AMBIGUITY_MARGIN_THRESHOLD = 0.25


def _compile_verb_pattern(verb: str) -> re.Pattern[str]:
    return re.compile(r"\b" + re.escape(verb) + r"\b")


_COMPILED_VERBS: dict[str, list[tuple[str, re.Pattern[str]]]] = {
    level: [(verb, _compile_verb_pattern(verb)) for verb in verbs]
    for level, verbs in BLOOM_ACTION_VERBS.items()
}


class BloomClassifier:
    """
    Transparent rule-based classifier mapping question statements to Bloom's
    Taxonomy cognitive levels L1 through L6.
    """

    BLOOM_KEYWORDS = BLOOM_ACTION_VERBS
    BLOOM_LEVEL_NAMES = BLOOM_LEVEL_NAMES
    BLOOM_COGNITIVE_RANK = BLOOM_COGNITIVE_RANK

    @classmethod
    def classify(cls, question_text: str | None) -> dict[str, Any]:
        """
        Classify a question into Bloom's Taxonomy L1–L6.

        Returns:
            dict with bloom_level, bloom_name, category_name, cognitive_rank,
            confidence, detected_verb, action_verbs_matched, all_matched_verbs,
            scores, is_ambiguous, and explanation.
        """
        if not isinstance(question_text, str) or not question_text.strip():
            return {
                "bloom_level": "L2",
                "bloom_name": BLOOM_LEVEL_NAMES["L2"],
                "category_name": BLOOM_LEVEL_NAMES["L2"],
                "cognitive_rank": BLOOM_COGNITIVE_RANK["L2"],
                "confidence": 0.0,
                "detected_verb": None,
                "action_verbs_matched": [],
                "all_matched_verbs": {},
                "scores": {lvl: 0.0 for lvl in BLOOM_LEVELS},
                "is_ambiguous": True,
                "explanation": (
                    "Empty or invalid question text; cannot extract Bloom action verbs. "
                    "Defaulted to L2 (Understand) with 0.0 confidence."
                ),
            }

        text_lower = question_text.lower().strip()
        sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(text_lower) if s.strip()]
        sentence_leads = [
            " ".join(re.findall(r"\b[a-z]+\b", sent)[:_CLAUSE_PREFIX_TOKENS])
            for sent in sentences
        ]

        scores: dict[str, float] = {lvl: 0.0 for lvl in BLOOM_LEVELS}
        matched_by_level: dict[str, list[str]] = {lvl: [] for lvl in BLOOM_LEVELS}
        leading_matches: dict[str, list[str]] = {lvl: [] for lvl in BLOOM_LEVELS}

        for level, compiled_list in _COMPILED_VERBS.items():
            for verb, pattern in compiled_list:
                occurrences = pattern.findall(text_lower)
                if not occurrences:
                    continue

                matched_by_level[level].append(verb)
                is_multi_word = " " in verb
                base_weight = 2.0 if is_multi_word else 1.5
                scores[level] += base_weight

                # Extra weight when the action verb appears at the start of any sentence/clause.
                for lead in sentence_leads:
                    if pattern.search(lead):
                        leading_matches[level].append(verb)
                        scores[level] += 3.0
                        break

        active_levels = [
            (lvl, round(score, 4))
            for lvl, score in scores.items()
            if score > 0.0
        ]

        if not active_levels:
            return {
                "bloom_level": "L2",
                "bloom_name": BLOOM_LEVEL_NAMES["L2"],
                "category_name": BLOOM_LEVEL_NAMES["L2"],
                "cognitive_rank": BLOOM_COGNITIVE_RANK["L2"],
                "confidence": 0.40,
                "detected_verb": None,
                "action_verbs_matched": [],
                "all_matched_verbs": {},
                "scores": scores,
                "is_ambiguous": True,
                "explanation": (
                    "No explicit Bloom action verb detected; defaulted to L2 (Understand) "
                    "for descriptive engineering phrasing."
                ),
            }

        # Sort deterministically: highest score first, then higher cognitive rank,
        # which reflects standard Bloom hierarchy when two verbs carry equal weight.
        ranked = sorted(
            active_levels,
            key=lambda item: (item[1], BLOOM_COGNITIVE_RANK[item[0]]),
            reverse=True,
        )

        best_level, best_score = ranked[0]
        total_score = sum(score for _, score in active_levels)
        best_verbs = matched_by_level[best_level]
        primary_verb = (
            leading_matches[best_level][0]
            if leading_matches[best_level]
            else best_verbs[0]
        )

        if len(ranked) == 1:
            is_ambiguous = False
            confidence = round(min(0.96, 0.82 + 0.04 * len(best_verbs)), 2)
            explanation = (
                f"Classified as {best_level} ({BLOOM_LEVEL_NAMES[best_level]}) "
                f"based on action verb(s): {', '.join(best_verbs)}."
            )
        else:
            second_level, second_score = ranked[1]
            share = best_score / total_score if total_score > 0 else 0.0
            margin = (best_score - second_score) / best_score if best_score > 0 else 0.0
            is_ambiguous = margin < _AMBIGUITY_MARGIN_THRESHOLD
            confidence = round(max(0.35, min(0.95, 0.55 * share + 0.40 * margin)), 2)

            other_summary = ", ".join(
                f"{lvl} ({', '.join(matched_by_level[lvl])})"
                for lvl, _ in ranked[1:]
            )
            if is_ambiguous:
                explanation = (
                    f"Ambiguous multi-level question: {best_level} "
                    f"({', '.join(best_verbs)}, score={best_score}) closely competes "
                    f"with {other_summary} (second score={second_score}). "
                    f"Assigned {best_level} ({BLOOM_LEVEL_NAMES[best_level]})."
                )
            else:
                explanation = (
                    f"Classified as {best_level} ({BLOOM_LEVEL_NAMES[best_level]}) "
                    f"with dominant verb(s) {', '.join(best_verbs)} (score={best_score}); "
                    f"secondary verbs detected in {other_summary}."
                )

        non_empty_matches = {
            lvl: verbs for lvl, verbs in matched_by_level.items() if verbs
        }
        level_name = BLOOM_LEVEL_NAMES[best_level]

        return {
            "bloom_level": best_level,
            "bloom_name": level_name,
            "category_name": level_name,
            "cognitive_rank": BLOOM_COGNITIVE_RANK[best_level],
            "confidence": confidence,
            "detected_verb": primary_verb,
            "action_verbs_matched": best_verbs,
            "all_matched_verbs": non_empty_matches,
            "scores": {lvl: round(val, 4) for lvl, val in scores.items()},
            "is_ambiguous": is_ambiguous,
            "explanation": explanation,
        }


bloom_classifier = BloomClassifier()


def classify_bloom(question_text: str | None) -> dict[str, Any]:
    """Classify a question into Bloom's Taxonomy L1–L6."""
    return bloom_classifier.classify(question_text)
