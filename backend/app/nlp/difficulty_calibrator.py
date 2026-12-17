"""Re-exports Stage 03 DifficultyCalibrator from Dedup-Calibrate-Engine."""

import importlib.util
import sys
from pathlib import Path

_STAGE03_DIR = Path(__file__).resolve().parents[3] / "Dedup-Calibrate-Engine"
if str(_STAGE03_DIR) not in sys.path:
    sys.path.insert(0, str(_STAGE03_DIR))

_spec = importlib.util.spec_from_file_location(
    "stage03_difficulty_calibrator", _STAGE03_DIR / "difficulty_calibrator.py"
)
_mod = importlib.util.module_from_spec(_spec)
assert _spec and _spec.loader
_spec.loader.exec_module(_mod)

DifficultyCalibrator = _mod.DifficultyCalibrator
difficulty_calibrator = _mod.difficulty_calibrator

__all__ = ["DifficultyCalibrator", "difficulty_calibrator"]
