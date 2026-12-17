"""
Stage 03 — Raw & Per-Setter Difficulty Calibration Engine.

Estimates raw question difficulty from Bloom level, text length, and marks,
then normalizes across setters using per-setter z-scores with small-sample
Bayesian/linear shrinkage toward global bank statistics when a setter has
fewer than 3 questions.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

import numpy as np

try:
    from .schemas import (
        BLOOM_BASE_DIFFICULTY,
        SingleCalibrationResult,
        clamp_difficulty,
        classify_difficulty_label,
    )
except ImportError:
    from schemas import (
        BLOOM_BASE_DIFFICULTY,
        SingleCalibrationResult,
        clamp_difficulty,
        classify_difficulty_label,
    )

SHRINKAGE_MIN_SAMPLES = 3
Z_SCALE_FACTOR = 0.8
MIN_STD_EPSILON = 1e-6


class DifficultyCalibrator:
    """Computes raw difficulty and per-setter z-score calibrated difficulty."""

    @staticmethod
    def estimate_raw_difficulty(
        text: str,
        bloom_level: str,
        marks: int,
    ) -> float:
        """
        Estimate raw difficulty in [1.0, 5.0] from Bloom level, word count, and marks.
        """
        bloom_key = (bloom_level or "L2").strip().upper()
        bloom_base = BLOOM_BASE_DIFFICULTY.get(bloom_key, 2.5)

        word_count = len((text or "").split())
        length_factor = max(-0.3, min(0.6, (word_count - 12) * 0.02))

        marks_val = int(marks) if marks is not None else 8
        marks_factor = max(-0.4, min(0.5, (marks_val - 8) * 0.05))

        return clamp_difficulty(bloom_base + length_factor + marks_factor)

    @classmethod
    def _compute_setter_stats(
        cls,
        raw_scores: list[float],
        setter_scores: list[float],
    ) -> tuple[float, float, float, float, bool]:
        """
        Compute (global_mean, global_std, effective_mean, effective_std, shrinkage_applied).
        """
        if not raw_scores:
            return 3.0, 1.0, 3.0, 1.0, True

        global_mean = float(np.mean(raw_scores))
        global_std = float(np.std(raw_scores, ddof=0))
        if global_std < MIN_STD_EPSILON:
            global_std = 1.0

        n = len(setter_scores)
        if n == 0:
            return global_mean, global_std, global_mean, global_std, True

        setter_mean = float(np.mean(setter_scores))
        setter_std = float(np.std(setter_scores, ddof=0))

        if n < SHRINKAGE_MIN_SAMPLES:
            weight = n / float(SHRINKAGE_MIN_SAMPLES)
            eff_mean = weight * setter_mean + (1.0 - weight) * global_mean
            eff_std = weight * setter_std + (1.0 - weight) * global_std
            shrinkage_applied = True
        else:
            eff_mean = setter_mean
            eff_std = setter_std if setter_std >= MIN_STD_EPSILON else global_std
            shrinkage_applied = False

        if eff_std < MIN_STD_EPSILON:
            eff_std = global_std

        return global_mean, global_std, eff_mean, eff_std, shrinkage_applied

    @classmethod
    def calibrate_bank(cls, question_bank: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """
        Calibrate all questions in the bank, partitioned by
        (department, scheme_year, semester, course_code) so different schemes
        or subjects never skew each other's z-scores.
        """
        if not question_bank:
            return []

        results: list[dict[str, Any]] = [dict(q) for q in question_bank]
        by_scope: dict[tuple[str, int, int, str], list[int]] = defaultdict(list)

        for idx, item in enumerate(results):
            raw = cls.estimate_raw_difficulty(
                text=str(item.get("text", "")),
                bloom_level=str(item.get("bloom", item.get("bloom_level", "L2"))),
                marks=int(item.get("marks", 8)),
            )
            item["raw_difficulty"] = raw
            scope = (
                str(item.get("department", "DEFAULT")),
                int(item.get("scheme_year", 2022)),
                int(item.get("semester", 5)),
                str(item.get("course_code", "DEFAULT")),
            )
            by_scope[scope].append(idx)

        for scope_indices in by_scope.values():
            raw_scores = [results[i]["raw_difficulty"] for i in scope_indices]
            by_setter: dict[str, list[float]] = defaultdict(list)
            for i in scope_indices:
                setter_id = str(results[i].get("setter_id", "UNKNOWN"))
                by_setter[setter_id].append(results[i]["raw_difficulty"])

            global_mean = float(np.mean(raw_scores))
            global_std = float(np.std(raw_scores, ddof=0))
            if global_std < MIN_STD_EPSILON:
                global_std = 1.0

            setter_params: dict[str, tuple[float, float]] = {}
            for setter_id, scores in by_setter.items():
                _, _, eff_mean, eff_std, _ = cls._compute_setter_stats(raw_scores, scores)
                setter_params[setter_id] = (eff_mean, eff_std)

            for i in scope_indices:
                item = results[i]
                raw = item["raw_difficulty"]
                setter_id = str(item.get("setter_id", "UNKNOWN"))
                eff_mean, eff_std = setter_params[setter_id]

                raw_z = round((raw - global_mean) / global_std, 4)
                setter_z = round((raw - eff_mean) / eff_std, 4)
                calibrated = clamp_difficulty(3.0 + setter_z * Z_SCALE_FACTOR)

                item["raw_z_score"] = raw_z
                item["raw_difficulty_label"] = classify_difficulty_label(raw)
                item["setter_z_score"] = setter_z
                item["z_score"] = setter_z
                item["calibrated_difficulty"] = calibrated
                item["difficulty_label"] = classify_difficulty_label(calibrated)

        return results

    @classmethod
    def calibrate_single_question(
        cls,
        text: str,
        bloom_level: str,
        marks: int,
        setter_id: str,
        existing_bank: list[dict[str, Any]],
    ) -> SingleCalibrationResult:
        """
        Calibrate a single candidate question during live authoring against `existing_bank`.
        """
        raw = cls.estimate_raw_difficulty(text=text, bloom_level=bloom_level, marks=marks)

        bank_raws: list[float] = []
        setter_raws: list[float] = []
        target_setter = str(setter_id or "UNKNOWN")

        for q in existing_bank:
            q_raw = q.get("raw_difficulty")
            if q_raw is None:
                q_raw = cls.estimate_raw_difficulty(
                    text=str(q.get("text", "")),
                    bloom_level=str(q.get("bloom", q.get("bloom_level", "L2"))),
                    marks=int(q.get("marks", 8)),
                )
            q_raw_f = float(q_raw)
            bank_raws.append(q_raw_f)
            if str(q.get("setter_id", "UNKNOWN")) == target_setter:
                setter_raws.append(q_raw_f)

        all_raws = bank_raws + [raw]
        all_setter_raws = setter_raws + [raw]

        global_mean, global_std, eff_mean, eff_std, shrinkage_applied = (
            cls._compute_setter_stats(all_raws, all_setter_raws)
        )

        raw_z = round((raw - global_mean) / global_std, 4)
        setter_z = round((raw - eff_mean) / eff_std, 4)
        calibrated = clamp_difficulty(3.0 + setter_z * Z_SCALE_FACTOR)

        return {
            "raw_difficulty": raw,
            "raw_z_score": raw_z,
            "raw_difficulty_label": classify_difficulty_label(raw),
            "calibrated_difficulty": calibrated,
            "setter_z_score": setter_z,
            "z_score": setter_z,
            "difficulty_label": classify_difficulty_label(calibrated),
            "setter_question_count": len(all_setter_raws),
            "shrinkage_applied": shrinkage_applied,
        }


# Default singleton & module-level functions matching Tasks/Arsh.md
difficulty_calibrator = DifficultyCalibrator()


def estimate_raw_difficulty(text: str, bloom_level: str, marks: int) -> float:
    """Estimate raw difficulty in [1.0, 5.0]."""
    return difficulty_calibrator.estimate_raw_difficulty(
        text=text, bloom_level=bloom_level, marks=marks
    )


def calibrate_bank(question_bank: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Calibrate all questions in a question bank."""
    return difficulty_calibrator.calibrate_bank(question_bank)


def calibrate_single_question(
    text: str,
    bloom_level: str,
    marks: int,
    setter_id: str,
    existing_bank: list[dict[str, Any]],
) -> SingleCalibrationResult:
    """Calibrate a single candidate question against existing bank."""
    return difficulty_calibrator.calibrate_single_question(
        text=text,
        bloom_level=bloom_level,
        marks=marks,
        setter_id=setter_id,
        existing_bank=existing_bank,
    )
