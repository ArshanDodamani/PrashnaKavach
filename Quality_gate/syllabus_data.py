"""
Syllabus Knowledge Base for Stage 02 (Quality Gate) — Course 21CS51.

Defines the 5-module Software Project Management (SPM) syllabus, configurable
PO mappings, and domain technical vocabulary for dynamic spellchecking and
syllabus boundary verification.
"""

from __future__ import annotations

import copy
import re
from typing import Any, Iterable

COURSE_CODE: str = "21CS51"
COURSE_TITLE: str = "Software Project Management"
DEFAULT_SYLLABUS_VERSION: str = "2026.1"

VALID_MODULES: frozenset[int] = frozenset({1, 2, 3, 4, 5})
VALID_COS: frozenset[str] = frozenset({"CO1", "CO2", "CO3", "CO4", "CO5"})
VALID_POS: frozenset[str] = frozenset({f"PO{i}" for i in range(1, 13)})

# Note on PO mappings:
# No separate university-approved CO-PO articulation matrix document exists in Tasks/.
# The default mapping below aligns with the existing repository configuration in
# backend/app/nlp/quality_gate.py and is configurable without changing validation logic.
# Team confirmation with the course coordinator is recommended before production freeze.
PO_MAPPING_STATUS: str = (
    "CONFIGURABLE_DEFAULT_FROM_REPO_PROTOTYPE_PENDING_TEAM_CONFIRMATION"
)

MODULE_PO_MAP: dict[int, list[str]] = {
    1: ["PO1", "PO2", "PO11"],
    2: ["PO1", "PO2", "PO3", "PO11"],
    3: ["PO2", "PO3", "PO5", "PO11"],
    4: ["PO2", "PO4", "PO11", "PO12"],
    5: ["PO6", "PO9", "PO10", "PO11"],
}

# Standard CS/SPM technical terminology and acronyms exempted/recognized by spellchecker.
TECHNICAL_VOCABULARY: frozenset[str] = frozenset(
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
        "sdlc",
        "vtu",
        "loc",
        "sloc",
        "kloc",
        "aoa",
        "aon",
        "bac",
        "eac",
        "etc",
        "albrecht",
        "boehm",
        "oldham",
        "hackman",
        "maslow",
        "herzberg",
        "tuckman",
        "vroom",
        "brooks",
        "parkinson",
        "scrum",
        "agile",
        "kanban",
        "devops",
        "gantt",
        "cmmi",
        "iso",
        "xp",
        "stepwise",
        "microservices",
        "telemetry",
    }
)

SPM_SYLLABUS: list[dict[str, Any]] = [
    {
        "module_no": 1,
        "title": "Introduction to SPM and Project Evaluation",
        "co": "CO1",
        "description": (
            "Activities covered by Software Project Management, management control, "
            "project evaluation, cost-benefit analysis, cash flow forecasting, "
            "NPV, IRR, payback period, risk evaluation, and stepwise planning."
        ),
        "keywords": [
            "project management",
            "software project management",
            "npv",
            "net present value",
            "irr",
            "internal rate of return",
            "payback period",
            "cost-benefit analysis",
            "cost-benefit",
            "cash flow",
            "stepwise planning",
            "step wise planning",
            "project evaluation",
            "management control",
            "portfolio management",
            "strategic assessment",
            "risk evaluation",
        ],
    },
    {
        "module_no": 2,
        "title": "Project Life Cycles and Effort Estimation",
        "co": "CO2",
        "description": (
            "Software development life cycles including waterfall, spiral, agile, "
            "scrum, prototyping, and effort estimation using COCOMO, COCOMO II, "
            "Albrecht Function Point Analysis (FPA), and Lines of Code (LOC)."
        ),
        "keywords": [
            "waterfall",
            "spiral",
            "agile",
            "scrum",
            "cocomo",
            "cocomo ii",
            "function point",
            "function point analysis",
            "fpa",
            "albrecht",
            "loc",
            "lines of code",
            "effort estimation",
            "life cycle",
            "prototyping",
            "extreme programming",
            "boehm",
        ],
    },
    {
        "module_no": 3,
        "title": "Activity Planning and Sequencing",
        "co": "CO3",
        "description": (
            "Activity planning objectives, Work Breakdown Structure (WBS), "
            "Critical Path Method (CPM), PERT, precedence networks, forward pass, "
            "backward pass, slack, float, AOA and AON diagrams."
        ),
        "keywords": [
            "wbs",
            "work breakdown structure",
            "cpm",
            "critical path",
            "pert",
            "precedence",
            "precedence network",
            "forward pass",
            "backward pass",
            "slack",
            "float",
            "activity planning",
            "activity on arrow",
            "activity on node",
            "network model",
            "gantt chart",
        ],
    },
    {
        "module_no": 4,
        "title": "Risk Management and Resource Allocation",
        "co": "CO4",
        "description": (
            "Risk identification, assessment, mitigation, disaster recovery, "
            "Risk Reduction Leverage (RRL), Risk Exposure, resource allocation, "
            "resource smoothing, resource leveling, and critical chain scheduling."
        ),
        "keywords": [
            "risk management",
            "risk mitigation",
            "disaster recovery",
            "rrl",
            "risk reduction leverage",
            "risk exposure",
            "risk assessment",
            "risk identification",
            "risk breakdown structure",
            "resource allocation",
            "resource smoothing",
            "resource leveling",
            "critical chain",
            "contingency",
        ],
    },
    {
        "module_no": 5,
        "title": "Monitoring, Control and Managing People",
        "co": "CO5",
        "description": (
            "Project monitoring and control, Earned Value Analysis (EVA), CPI, SPI, "
            "cost and schedule variance, Oldham-Hackman job characteristics model, "
            "Maslow and Herzberg motivation theories, and team structures."
        ),
        "keywords": [
            "earned value analysis",
            "earned value management",
            "eva",
            "evm",
            "cpi",
            "cost performance index",
            "spi",
            "schedule performance index",
            "cost variance",
            "schedule variance",
            "oldham-hackman",
            "maslow",
            "herzberg",
            "team structure",
            "chief programmer",
            "egoless programming",
            "tuckman",
            "vroom",
        ],
    },
]

_REQUIRED_MODULE_KEYS = {"module_no", "title", "co", "description", "keywords"}


def get_default_syllabus() -> list[dict[str, Any]]:
    """Return a deep copy of the default 21CS51 SPM syllabus modules."""
    return copy.deepcopy(SPM_SYLLABUS)


def get_default_po_map() -> dict[int, list[str]]:
    """Return a deep copy of the default module-to-PO mapping."""
    return copy.deepcopy(MODULE_PO_MAP)


def validate_syllabus_modules(modules: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Validate and normalize a syllabus module list.

    Raises ValueError if the structure is empty or any module lacks required fields.
    """
    if not isinstance(modules, list) or not modules:
        raise ValueError("Syllabus modules must be a non-empty list of module dictionaries.")

    validated: list[dict[str, Any]] = []
    seen_modules: set[int] = set()

    for idx, mod in enumerate(modules):
        if not isinstance(mod, dict):
            raise ValueError(f"Module entry at index {idx} must be a dictionary.")

        missing = _REQUIRED_MODULE_KEYS - set(mod.keys())
        if missing:
            raise ValueError(
                f"Module entry at index {idx} is missing required fields: {sorted(missing)}"
            )

        mod_no = mod["module_no"]
        if isinstance(mod_no, bool) or not isinstance(mod_no, int) or mod_no < 1:
            raise ValueError(f"Module entry at index {idx} has invalid module_no: {mod_no!r}")

        if mod_no in seen_modules:
            raise ValueError(f"Duplicate module_no {mod_no} in syllabus modules.")
        seen_modules.add(mod_no)

        co = str(mod["co"]).strip().upper()
        if not re.fullmatch(r"CO\d+", co):
            raise ValueError(f"Module {mod_no} has invalid CO tag: {mod['co']!r}")

        title = str(mod["title"]).strip()
        description = str(mod["description"]).strip()
        if not title:
            raise ValueError(f"Module {mod_no} title must be non-empty.")

        raw_keywords = mod["keywords"]
        if not isinstance(raw_keywords, list) or not raw_keywords:
            raise ValueError(f"Module {mod_no} keywords must be a non-empty list.")

        cleaned_keywords: list[str] = []
        seen_kw: set[str] = set()
        for kw in raw_keywords:
            if not isinstance(kw, str) or not kw.strip():
                raise ValueError(f"Module {mod_no} contains an empty or non-string keyword.")
            kw_norm = kw.strip()
            if kw_norm.lower() not in seen_kw:
                seen_kw.add(kw_norm.lower())
                cleaned_keywords.append(kw_norm)

        validated.append(
            {
                "module_no": mod_no,
                "title": title,
                "co": co,
                "description": description,
                "keywords": cleaned_keywords,
            }
        )

    validated.sort(key=lambda m: m["module_no"])
    return validated


def extract_syllabus_vocabulary(
    syllabus_modules: Iterable[dict[str, Any]] | None = None,
    extra_terms: Iterable[str] | None = None,
) -> set[str]:
    """
    Dynamically extract lowercase alphabetic vocabulary tokens (len >= 2) from
    syllabus keywords/titles/descriptions plus base technical terminology.
    """
    vocab: set[str] = set(TECHNICAL_VOCABULARY)
    modules = syllabus_modules if syllabus_modules is not None else SPM_SYLLABUS

    for mod in modules:
        if not isinstance(mod, dict):
            continue
        fields: list[str] = []
        for key in ("title", "description"):
            val = mod.get(key)
            if isinstance(val, str):
                fields.append(val)
        kws = mod.get("keywords") or []
        if isinstance(kws, list):
            fields.extend(str(kw) for kw in kws if isinstance(kw, str))

        for chunk in fields:
            vocab.update(re.findall(r"\b[a-z]{2,}\b", chunk.lower()))

    if extra_terms:
        for term in extra_terms:
            if isinstance(term, str):
                vocab.update(re.findall(r"\b[a-z]{2,}\b", term.lower()))

    return vocab
