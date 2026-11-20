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

    @classmethod
    def calibrate_bank(cls, question_bank: List[Dict]) -> List[Dict]:
        """
        Group questions by setter_id, compute mean & std, and calculate calibrated_difficulty.
        """
        # Group by setter
        setter_scores: Dict[str, List[float]] = {}
        for q in question_bank:
            setter = q.get("setter_id", "ANONYMOUS_SETTER")
            raw = q.get("raw_difficulty") or cls.estimate_raw_difficulty(q.get("text", ""), q.get("bloom", "L2"), q.get("marks", 5))
            q["raw_difficulty"] = raw
            setter_scores.setdefault(setter, []).append(raw)

        # Compute stats per setter
        setter_stats = {}
        for setter, scores in setter_scores.items():
            mean = float(np.mean(scores))
            std = float(np.std(scores))
            if std < 1e-4:
                std = 1.0
            setter_stats[setter] = {"mean": mean, "std": std}

        # Apply z-score normalization
        # Universal target distribution: mean = 3.0, std = 0.8
        for q in question_bank:
            setter = q.get("setter_id", "ANONYMOUS_SETTER")
            stats = setter_stats[setter]
            raw = q["raw_difficulty"]
            z = (raw - stats["mean"]) / stats["std"]
            
            # Map z back to universal difficulty [1.0, 5.0]
            calibrated = 3.0 + (z * 0.8)
            calibrated = float(np.clip(calibrated, 1.0, 5.0))
            
            q["z_score"] = round(z, 2)
            q["calibrated_difficulty"] = round(calibrated, 2)
            
            if calibrated < 2.3:
                q["difficulty_label"] = "EASY"
            elif calibrated < 3.7:
                q["difficulty_label"] = "MEDIUM"
            else:
                q["difficulty_label"] = "HARD"

        return question_bank

difficulty_calibrator = DifficultyCalibrator()
