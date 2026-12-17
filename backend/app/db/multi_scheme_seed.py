"""
Realistic multi-department and multi-scheme seed questions so the Controller
can test and prove zero cross-mixing and batch paper assembly across:
- CSE · 2025 Scheme · Sem 5 · 25CS51 (Software Project Management & Agile Engineering)
- ME  · 2022 Scheme · Sem 5 · 22ME51 (Design of Machine Elements)
"""

from typing import Dict, List

_BLOOMS_SHORT = ["L1", "L2", "L1", "L2"]
_BLOOMS_DESC = ["L3", "L4", "L2", "L5"]


def _build_offering_questions(
    prefix: str,
    department: str,
    scheme_year: int,
    semester: int,
    course_code: str,
    setters: List[str],
    module_topics: Dict[int, List[str]],
    scenario_topics: List[str],
) -> List[Dict]:
    questions: List[Dict] = []
    q_idx = 1

    for mod in range(1, 6):
        topics = module_topics[mod]
        co = f"CO{mod}"
        # 4 short 2-mark questions per module (2 for Set A, 2 for Set B)
        short_verbs = ["Define", "State the purpose of", "Briefly explain", "List key characteristics of"]
        for i in range(4):
            questions.append({
                "id": f"{prefix}-Q{q_idx:03d}",
                "department": department,
                "scheme_year": scheme_year,
                "semester": semester,
                "course_code": course_code,
                "module_no": mod,
                "marks": 2,
                "co": co,
                "bloom": _BLOOMS_SHORT[i],
                "setter_id": setters[(q_idx - 1) % len(setters)],
                "text": f"{short_verbs[i]} {topics[i]}.",
                "in_past_5_years": False,
                "past_years_appeared": [],
            })
            q_idx += 1

        # 4 descriptive 12-mark questions per module (2 for Set A, 2 for Set B)
        desc_verbs = ["Analyze", "Derive and explain", "Compare and evaluate", "Illustrate with a diagram"]
        for i in range(4):
            questions.append({
                "id": f"{prefix}-Q{q_idx:03d}",
                "department": department,
                "scheme_year": scheme_year,
                "semester": semester,
                "course_code": course_code,
                "module_no": mod,
                "marks": 12,
                "co": co,
                "bloom": _BLOOMS_DESC[i],
                "setter_id": setters[(q_idx - 1) % len(setters)],
                "text": f"{desc_verbs[i]} {topics[i + 4]}.",
                "in_past_5_years": (i == 0 and mod == 1),
                "past_years_appeared": [2023] if (i == 0 and mod == 1) else [],
            })
            q_idx += 1

    # 4 scenario 20-mark questions for Part C (2 for Set A, 2 for Set B)
    for i, s_topic in enumerate(scenario_topics):
        mod = (i % 5) + 1
        questions.append({
            "id": f"{prefix}-Q{q_idx:03d}",
            "department": department,
            "scheme_year": scheme_year,
            "semester": semester,
            "course_code": course_code,
            "module_no": mod,
            "marks": 20,
            "co": f"CO{mod}",
            "bloom": "L5" if i % 2 == 0 else "L4",
            "setter_id": setters[(q_idx - 1) % len(setters)],
            "text": f"Design a complete engineering solution for {s_topic} and justify all trade-offs.",
            "in_past_5_years": False,
            "past_years_appeared": [],
        })
        q_idx += 1

    return questions


def get_multi_scheme_seed_questions() -> List[Dict]:
    cs25_topics = {
        1: [
            "Agile Manifesto values", "Scrum sprint backlog", "DevOps CI/CD pipeline", "Kanban WIP limits",
            "SAFe agile release train", "value stream mapping", "sprint velocity forecasting", "product owner prioritization",
        ],
        2: [
            "story point estimation", "planning poker consensus", "burn-down chart slope", "empirical effort calibration",
            "Monte Carlo schedule simulation", "release burndown forecasting", "cumulative flow diagram", "cycle time optimization",
        ],
        3: [
            "earned value variance", "cost performance index", "critical chain buffer", "dependency structure matrix",
            "multi-team sprint synchronization", "automated regression gating", "feature toggle rollout", "technical debt budgeting",
        ],
        4: [
            "site reliability error budget", "chaos engineering fault injection", "blameless postmortem", "incident MTTR",
            "DORA four key metrics", "canary deployment rollback", "observability SLO alerting", "cloud FinOps cost governance",
        ],
        5: [
            "AI-assisted code review", "ethical ML governance", "software supply chain SBOM", "zero-trust CI secrets",
            "cross-functional squad topology", "OKR outcome alignment", "distributed remote retros", "continuous compliance auditing",
        ],
    }
    cs25_scenarios = [
        "scaling a 40-engineer microservices fintech platform using 2025 Agile & DORA practices",
        "migrating a legacy monolith to zero-downtime canary releases with FinOps cost guardrails",
        "managing cross-timezone Scrum-of-Scrums dependencies for a safety-critical telemetry product",
        "establishing an SBOM-verified DevSecOps pipeline with automated error-budget freeze policies",
    ]

    me22_topics = {
        1: [
            "factor of safety", "stress concentration factor", "Goodman fatigue criterion", "Soderberg endurance line",
            "combined bending and torsion", "Miner cumulative fatigue damage", "notch sensitivity analysis", "principal stress failure theories",
        ],
        2: [
            "ASME shaft design code", "torsional rigidity of shafts", "Woodruff key shear stress", "flange coupling bolt sizing",
            "hollow vs solid shaft optimization", "critical whirling speed", "splined coupling load distribution", "flexible bush-pin coupling",
        ],
        3: [
            "helical spring Wahl factor", "spring surge frequency", "buttress thread efficiency", "self-locking power screw",
            "leaf spring nipping stress", "concentric compression springs", "differential screw mechanism", "boiler riveted lap joint",
        ],
        4: [
            "Lewis beam strength equation", "Buckingham dynamic gear load", "helical gear virtual teeth", "bevel gear formative cone",
            "spur gear pitting wear load", "worm gear thermal dissipation", "gearbox speed ratio progression", "herringbone axial thrust balance",
        ],
        5: [
            "Sommerfeld bearing number", "Stribeck rolling capacity", "hydrodynamic oil wedge", "single-plate clutch uniform wear",
            "Petroff bearing friction loss", "L10 bearing fatigue life", "cone clutch axial actuation", "internal expanding shoe brake",
        ],
    }
    me22_scenarios = [
        "a 15 kW industrial spur-gear speed reducer shaft, bearings, and keyed flange coupling",
        "a heavy-duty automotive helical suspension spring and self-locking screw jack assembly",
        "a hydrodynamic journal bearing and multi-plate wet clutch for a high-torque marine drive",
        "a fatigue-critical crane hoist drum shaft subjected to fluctuating bending and torsion",
    ]

    return (
        _build_offering_questions(
            prefix="CS25",
            department="CSE",
            scheme_year=2025,
            semester=5,
            course_code="25CS51",
            setters=["SETTER_SHARMA", "SETTER_RAO", "SETTER_NAIK", "SETTER_DESAI"],
            module_topics=cs25_topics,
            scenario_topics=cs25_scenarios,
        )
        + _build_offering_questions(
            prefix="ME22",
            department="ME",
            scheme_year=2022,
            semester=5,
            course_code="22ME51",
            setters=["SETTER_KULKARNI", "SETTER_PATIL", "SETTER_JOSHI", "SETTER_HEGDE"],
            module_topics=me22_topics,
            scenario_topics=me22_scenarios,
        )
    )
