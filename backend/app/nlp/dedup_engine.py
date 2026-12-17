"""Re-exports Stage 03 DedupEngine from Dedup-Calibrate-Engine."""

import importlib.util
import sys
from pathlib import Path

_STAGE03_DIR = Path(__file__).resolve().parents[3] / "Dedup-Calibrate-Engine"
if str(_STAGE03_DIR) not in sys.path:
    sys.path.insert(0, str(_STAGE03_DIR))

_spec = importlib.util.spec_from_file_location(
    "stage03_dedup_engine", _STAGE03_DIR / "dedup_engine.py"
)
_mod = importlib.util.module_from_spec(_spec)
assert _spec and _spec.loader
_spec.loader.exec_module(_mod)

DedupEngine = _mod.DedupEngine
dedup_engine = DedupEngine(cluster_threshold=0.42)

__all__ = ["DedupEngine", "dedup_engine"]
