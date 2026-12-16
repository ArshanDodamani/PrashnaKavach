"""
PrashnaKavach Stage 02 — Quality Gate Package.

Public exports for:
- 21CS51 Syllabus Knowledge Base (`SPM_SYLLABUS`, `MODULE_PO_MAP`)
- Bloom's Taxonomy L1–L6 Classifier (`BloomClassifier`, `bloom_classifier`, `classify_bloom`)
- Quality Gate Validation (`QualityGate`, `quality_gate`, `check_spelling_and_grammar`,
  `validate_syllabus_match`, `run_full_quality_check`)
- Syllabus Versioning & Revalidation (`SyllabusVersionManager`, `InMemorySyllabusStore`,
  `JsonFileSyllabusStore`, `update_syllabus_version`, `revalidate_question_bank`)
"""

from .bloom_classifier import (
    BLOOM_ACTION_VERBS,
    BLOOM_COGNITIVE_RANK,
    BLOOM_LEVEL_NAMES,
    BLOOM_LEVELS,
    BloomClassifier,
    bloom_classifier,
    classify_bloom,
)
from .quality_gate import (
    DEFAULT_AMBIGUITY_MARGIN,
    DEFAULT_DUPLICATE_THRESHOLD,
    DEFAULT_SYLLABUS_MIN_SCORE,
    MIN_QUESTION_LENGTH,
    QualityGate,
    check_spelling_and_grammar,
    quality_gate,
    run_full_quality_check,
    validate_syllabus_match,
)
from .syllabus_data import (
    COURSE_CODE,
    COURSE_TITLE,
    DEFAULT_SYLLABUS_VERSION,
    MODULE_PO_MAP,
    PO_MAPPING_STATUS,
    SPM_SYLLABUS,
    TECHNICAL_VOCABULARY,
    VALID_COS,
    VALID_MODULES,
    VALID_POS,
    extract_syllabus_vocabulary,
    get_default_po_map,
    get_default_syllabus,
    validate_syllabus_modules,
)
from .syllabus_versioning import (
    InMemorySyllabusStore,
    JsonFileSyllabusStore,
    SyllabusStateStore,
    SyllabusVersionManager,
    get_default_version_manager,
    reset_default_version_manager,
    revalidate_question_bank,
    update_syllabus_version,
)

__all__ = [
    "COURSE_CODE",
    "COURSE_TITLE",
    "DEFAULT_SYLLABUS_VERSION",
    "SPM_SYLLABUS",
    "MODULE_PO_MAP",
    "PO_MAPPING_STATUS",
    "TECHNICAL_VOCABULARY",
    "VALID_MODULES",
    "VALID_COS",
    "VALID_POS",
    "get_default_syllabus",
    "get_default_po_map",
    "validate_syllabus_modules",
    "extract_syllabus_vocabulary",
    "BLOOM_LEVELS",
    "BLOOM_LEVEL_NAMES",
    "BLOOM_COGNITIVE_RANK",
    "BLOOM_ACTION_VERBS",
    "BloomClassifier",
    "bloom_classifier",
    "classify_bloom",
    "MIN_QUESTION_LENGTH",
    "DEFAULT_SYLLABUS_MIN_SCORE",
    "DEFAULT_AMBIGUITY_MARGIN",
    "DEFAULT_DUPLICATE_THRESHOLD",
    "QualityGate",
    "quality_gate",
    "check_spelling_and_grammar",
    "validate_syllabus_match",
    "run_full_quality_check",
    "SyllabusStateStore",
    "InMemorySyllabusStore",
    "JsonFileSyllabusStore",
    "SyllabusVersionManager",
    "get_default_version_manager",
    "reset_default_version_manager",
    "update_syllabus_version",
    "revalidate_question_bank",
]
