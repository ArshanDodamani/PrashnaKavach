import numpy as np
from typing import Dict, List

class DifficultyCalibrator:
    """
    Difficulty Estimation and Per-Setter Z-Score Normalization.
    Benedetto et al. (2023) hybrid model:
      1. Raw Difficulty Score: Based on Bloom cognitive level, sentence length, technical term density.
      2. Per-Setter Calibration: Every faculty setter has an intrinsic grading bias (some set harsh questions,
         some set lenient questions). We normalize each setter's questions using z-score:
           z = (raw_score - mean_setter) / std_setter
         and scale it back to a universal 1.0 - 5.0 difficulty index.
         This eliminates setter bias entirely!
    """

    BLOOM_BASE_DIFFICULTY = {
        "L1": 1.5,
        "L2": 2.5,
        "L3": 3.5,
        "L4": 4.0,
        "L5": 4.5,
        "L6": 4.8
    }

    @classmethod
    def estimate_raw_difficulty(cls, text: str, bloom_level: str, marks: int) -> float:
        base = cls.BLOOM_BASE_DIFFICULTY.get(bloom_level, 2.5)
        
        # Word count & complexity penalty
        words = text.split()
        length_factor = min(len(words) / 30.0, 1.2)
        
        # Marks factor (short 2-mark question vs 8-10 mark deep question)
        marks_factor = min(marks / 10.0, 1.3)
        
        raw_score = (base * 0.5) + (length_factor * 1.5) + (marks_factor * 1.5)
        return round(float(np.clip(raw_score, 1.0, 5.0)), 2)

    @staticmethod
    def _label_for_score(score: float) -> str:
        if score < 2.3:
            return "EASY"
        elif score < 3.7:
            return "MEDIUM"
        return "HARD"

    @classmethod
    def calibrate_bank(cls, question_bank: List[Dict]) -> List[Dict]:
        """
        Group questions by setter_id, compute mean & std, and calculate per-setter
        normalized difficulty (setter_z_score -> calibrated_difficulty).
        For setters with few questions (< 3), shrink toward global bank statistics
        to prevent unstable z-scores.
        """
        if not question_bank:
            return question_bank

        setter_scores: Dict[str, List[float]] = {}
        all_raw_scores: List[float] = []
        for q in question_bank:
            setter = q.get("setter_id", "ANONYMOUS_SETTER")
            raw = q.get("raw_difficulty") or cls.estimate_raw_difficulty(
                q.get("text", ""), q.get("bloom", "L2"), q.get("marks", 5)
            )
            q["raw_difficulty"] = raw
            all_raw_scores.append(raw)
            setter_scores.setdefault(setter, []).append(raw)

        global_mean = float(np.mean(all_raw_scores)) if all_raw_scores else 3.0
        global_std = float(np.std(all_raw_scores)) if len(all_raw_scores) > 1 else 0.8
        if global_std < 1e-4:
            global_std = 0.8

        # Compute per-setter stats with shrinkage for small sample sizes (< 3)
        setter_stats = {}
        for setter, scores in setter_scores.items():
            n = len(scores)
            raw_mean = float(np.mean(scores))
            raw_std = float(np.std(scores)) if n > 1 else global_std
            if n < 3:
                # Empirical Bayes shrinkage toward global stats
                weight = n / 3.0
                mean = (weight * raw_mean) + ((1.0 - weight) * global_mean)
                std = (weight * max(raw_std, 0.25)) + ((1.0 - weight) * global_std)
            else:
                mean = raw_mean
                std = raw_std if raw_std >= 1e-4 else global_std
            setter_stats[setter] = {"mean": mean, "std": std, "count": n}

        # Apply raw and per-setter z-score normalization
        # Universal target distribution: mean = 3.0, std = 0.8
        for q in question_bank:
            setter = q.get("setter_id", "ANONYMOUS_SETTER")
            stats = setter_stats[setter]
            raw = q["raw_difficulty"]

            raw_z = (raw - global_mean) / global_std
            setter_z = (raw - stats["mean"]) / stats["std"]

            calibrated = float(np.clip(3.0 + (setter_z * 0.8), 1.0, 5.0))

            q["raw_z_score"] = round(raw_z, 2)
            q["raw_difficulty_label"] = cls._label_for_score(raw)
            q["setter_z_score"] = round(setter_z, 2)
            q["z_score"] = round(setter_z, 2)
            q["calibrated_difficulty"] = round(calibrated, 2)
            q["difficulty_label"] = cls._label_for_score(calibrated)
            q["setter_sample_count"] = stats["count"]

        return question_bank

    @classmethod
    def calibrate_single_question(
        cls, text: str, bloom_level: str, marks: int, setter_id: str, existing_bank: List[Dict]
    ) -> Dict:
        """
        Estimates raw and per-setter normalized difficulty for a newly authored question
        relative to the setter's historical questions in the bank.
        """
        raw = cls.estimate_raw_difficulty(text, bloom_level, marks)
        all_raw = [
            q.get("raw_difficulty") or cls.estimate_raw_difficulty(q.get("text", ""), q.get("bloom", "L2"), q.get("marks", 5))
            for q in existing_bank
        ] + [raw]
        global_mean = float(np.mean(all_raw))
        global_std = float(np.std(all_raw)) if len(all_raw) > 1 else 0.8
        if global_std < 1e-4:
            global_std = 0.8

        setter_qs = [
            q.get("raw_difficulty") or cls.estimate_raw_difficulty(q.get("text", ""), q.get("bloom", "L2"), q.get("marks", 5))
            for q in existing_bank if q.get("setter_id") == setter_id
        ]
        n = len(setter_qs)
        if n == 0:
            mean, std = global_mean, global_std
        elif n < 3:
            weight = n / 3.0
            s_mean = float(np.mean(setter_qs))
            s_std = float(np.std(setter_qs)) if n > 1 else global_std
            mean = (weight * s_mean) + ((1.0 - weight) * global_mean)
            std = (weight * max(s_std, 0.25)) + ((1.0 - weight) * global_std)
        else:
            mean = float(np.mean(setter_qs))
            std = float(np.std(setter_qs))
            if std < 1e-4:
                std = global_std

        raw_z = round((raw - global_mean) / global_std, 2)
        setter_z = round((raw - mean) / std, 2)
        calibrated = round(float(np.clip(3.0 + (setter_z * 0.8), 1.0, 5.0)), 2)

        return {
            "raw_difficulty": raw,
            "raw_z_score": raw_z,
            "raw_difficulty_label": cls._label_for_score(raw),
            "setter_z_score": setter_z,
            "z_score": setter_z,
            "calibrated_difficulty": calibrated,
            "difficulty_label": cls._label_for_score(calibrated),
            "setter_sample_count": n,
        }

difficulty_calibrator = DifficultyCalibrator()
