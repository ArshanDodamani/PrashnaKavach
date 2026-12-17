"""
Curated KLS GIT 22CS51 (Software Project Management) Syllabus & Supplementary Question Bank.
Combined with ingestion_engine/data/spm_questions.json (115 PYQ + QB questions) during DB seed.
"""

SPM_SYLLABUS = [
    {
        "module_no": 1,
        "title": "Project Management & Risk Management",
        "co": "CO1",
        "description": "Introduction, Risk management, Risk management process, Risk analysis, Risk planning, Risk monitoring, Risk indicators, managing people, motivating people, Teamwork: selecting group members.",
        "keywords": [
            "project management", "risk management", "risk analysis", "risk planning",
            "risk monitoring", "risk indicators", "risk trigger", "managing people",
            "motivating people", "maslow", "herzberg", "teamwork", "selecting group members",
            "recruitment", "group cohesiveness", "team spirit"
        ]
    },
    {
        "module_no": 2,
        "title": "Project Planning, Scheduling & COCOMO II",
        "co": "CO2",
        "description": "Software pricing, Plan-driven Development: Project Plans, Planning process, Project scheduling: Schedule Representation, Agile Planning, Estimation techniques: Algorithmic Cost Modeling, Introduction to The COCOMO II Model. Tools used: Atlassian Jira.",
        "keywords": [
            "software pricing", "plan-driven", "project plan", "planning process",
            "project scheduling", "schedule representation", "gantt", "agile planning",
            "scrum", "estimation", "algorithmic cost", "cocomo", "cocomo ii",
            "use case points", "jira", "stepwise"
        ]
    },
    {
        "module_no": 3,
        "title": "Security Engineering & System Survivability",
        "co": "CO3",
        "description": "Introduction, Security risk management, Life cycle risk analysis, Operational risk assessment, Design of security, System survivability, stages in System survivability.",
        "keywords": [
            "security engineering", "security risk", "life cycle risk", "operational risk",
            "design of security", "security architecture", "system survivability",
            "survivability", "threat", "vulnerability", "resistance", "recognition", "recovery"
        ]
    },
    {
        "module_no": 4,
        "title": "Software Testing & Test Case Design",
        "co": "CO4",
        "description": "A perspective on Testing, Basic definitions, Test cases, Insights from Venn diagram, Identifying Test Cases, Error and fault taxonomy, Levels of Testing. Examples: Generalized pseudocode, Triangle problem, Next Date function, Commission Problem, SATM, Saturn Windshield Wiper Controller.",
        "keywords": [
            "software testing", "test case", "venn diagram", "error", "fault taxonomy",
            "failure", "levels of testing", "unit testing", "integration testing",
            "system testing", "triangle problem", "next date", "nextdate",
            "commission problem", "satm", "windshield wiper", "pseudocode"
        ]
    },
    {
        "module_no": 5,
        "title": "Boundary Value Testing & Equivalence Class Testing",
        "co": "CO5",
        "description": "Boundary Value Analysis, Robustness Testing, Worst Case Testing, Special Value Testing, Equivalence classes, Weak/Strong Normal/Robust Equivalence Class Test, Triangle Problem, Next Date Function, Guidelines and Observations.",
        "keywords": [
            "boundary value", "bva", "robustness testing", "worst case testing",
            "special value testing", "equivalence class", "equivalence partitioning",
            "weak normal", "strong normal", "weak robust", "strong robust",
            "triangle problem", "next date", "nextdate", "guidelines"
        ]
    }
]

# Supplementary KLS GIT 22CS51 questions for Units III, IV, V & Part C (20M scenarios)
RAW_QUESTIONS_DATA = [
    # --- UNIT III: Security Engineering & System Survivability (CO3) ---
    {
        "id": "GIT-SUP-301",
        "text": "Define Security Engineering. Explain the key concepts of asset, threat, vulnerability, and control in security risk management.",
        "module_no": 3, "marks": 6, "co": "CO3", "bloom": "L2",
        "setter_id": "SETTER_SHARMA", "in_past_5_years": False, "past_years_appeared": []
    },
    {
        "id": "GIT-SUP-302",
        "text": "Explain life cycle risk analysis in security engineering across requirements, design, and deployment phases.",
        "module_no": 3, "marks": 6, "co": "CO3", "bloom": "L2",
        "setter_id": "SETTER_KULKARNI", "in_past_5_years": True, "past_years_appeared": [2024]
    },
    {
        "id": "GIT-SUP-303",
        "text": "What is operational risk assessment? Describe how organizational and technical vulnerabilities are evaluated in live systems.",
        "module_no": 3, "marks": 6, "co": "CO3", "bloom": "L2",
        "setter_id": "SETTER_DESAI", "in_past_5_years": False, "past_years_appeared": []
    },
    {
        "id": "GIT-SUP-304",
        "text": "Explain the four stages of System Survivability: resistance, recognition, recovery, and adaptation.",
        "module_no": 3, "marks": 6, "co": "CO3", "bloom": "L2",
        "setter_id": "SETTER_PATIL", "in_past_5_years": False, "past_years_appeared": []
    },
    {
        "id": "GIT-SUP-305",
        "text": "Discuss the architectural design principles for security including defense-in-depth, least privilege, and fail-safe defaults.",
        "module_no": 3, "marks": 10, "co": "CO3", "bloom": "L3",
        "setter_id": "SETTER_SHARMA", "in_past_5_years": False, "past_years_appeared": []
    },
    {
        "id": "GIT-SUP-306",
        "text": "Analyze how survivability differs from traditional fault tolerance and design a survivability strategy for an online banking gateway.",
        "module_no": 3, "marks": 10, "co": "CO3", "bloom": "L4",
        "setter_id": "SETTER_KULKARNI", "in_past_5_years": False, "past_years_appeared": []
    },

    # --- UNIT IV: Software Testing & Test Case Design (CO4) ---
    {
        "id": "GIT-SUP-401",
        "text": "Distinguish between error, fault (defect), and failure in software testing using the fault taxonomy.",
        "module_no": 4, "marks": 6, "co": "CO4", "bloom": "L2",
        "setter_id": "SETTER_SHARMA", "in_past_5_years": True, "past_years_appeared": [2023]
    },
    {
        "id": "GIT-SUP-402",
        "text": "Explain the insights obtained from the Venn diagram comparing specified, implemented, and tested behaviors.",
        "module_no": 4, "marks": 6, "co": "CO4", "bloom": "L2",
        "setter_id": "SETTER_DESAI", "in_past_5_years": False, "past_years_appeared": []
    },
    {
        "id": "GIT-SUP-403",
        "text": "List the standard attributes of a well-structured test case template and explain how test cases are identified from specifications.",
        "module_no": 4, "marks": 6, "co": "CO4", "bloom": "L1",
        "setter_id": "SETTER_PATIL", "in_past_5_years": False, "past_years_appeared": []
    },
    {
        "id": "GIT-SUP-404",
        "text": "Compare unit testing, integration testing, and system testing levels in terms of scope, test drivers, and stubs.",
        "module_no": 4, "marks": 6, "co": "CO4", "bloom": "L4",
        "setter_id": "SETTER_KULKARNI", "in_past_5_years": False, "past_years_appeared": []
    },
    {
        "id": "GIT-SUP-405",
        "text": "Write the generalized pseudocode for the Triangle problem and explain the six possible output classifications.",
        "module_no": 4, "marks": 10, "co": "CO4", "bloom": "L3",
        "setter_id": "SETTER_SHARMA", "in_past_5_years": False, "past_years_appeared": []
    },
    {
        "id": "GIT-SUP-406",
        "text": "Explain the Simple Automatic Teller Machine (SATM) system specification and identify key system-level test scenarios.",
        "module_no": 4, "marks": 10, "co": "CO4", "bloom": "L3",
        "setter_id": "SETTER_DESAI", "in_past_5_years": False, "past_years_appeared": []
    },

    # --- UNIT V: Boundary Value & Equivalence Class Testing (CO5) ---
    {
        "id": "GIT-SUP-501",
        "text": "Define Boundary Value Analysis (BVA). How many test cases are generated for a function with n independent variables?",
        "module_no": 5, "marks": 6, "co": "CO5", "bloom": "L1",
        "setter_id": "SETTER_PATIL", "in_past_5_years": True, "past_years_appeared": [2024]
    },
    {
        "id": "GIT-SUP-502",
        "text": "Distinguish between Robustness Testing, Worst-Case Testing, and Special Value Testing with formulas for test case counts.",
        "module_no": 5, "marks": 6, "co": "CO5", "bloom": "L4",
        "setter_id": "SETTER_SHARMA", "in_past_5_years": False, "past_years_appeared": []
    },
    {
        "id": "GIT-SUP-503",
        "text": "Explain Weak Normal and Strong Normal Equivalence Class Testing with suitable examples.",
        "module_no": 5, "marks": 6, "co": "CO5", "bloom": "L2",
        "setter_id": "SETTER_KULKARNI", "in_past_5_years": False, "past_years_appeared": []
    },
    {
        "id": "GIT-SUP-504",
        "text": "Explain Weak Robust and Strong Robust Equivalence Class Testing and list guidelines for choosing equivalence classes.",
        "module_no": 5, "marks": 6, "co": "CO5", "bloom": "L2",
        "setter_id": "SETTER_DESAI", "in_past_5_years": False, "past_years_appeared": []
    },
    {
        "id": "GIT-SUP-505",
        "text": "Apply Boundary Value Analysis and Robustness Testing to derive test cases for the NextDate function.",
        "module_no": 5, "marks": 10, "co": "CO5", "bloom": "L3",
        "setter_id": "SETTER_PATIL", "in_past_5_years": False, "past_years_appeared": []
    },
    {
        "id": "GIT-SUP-506",
        "text": "Design Strong Robust Equivalence Class test cases for the Triangle problem specifying valid and invalid input partitions.",
        "module_no": 5, "marks": 10, "co": "CO5", "bloom": "L6",
        "setter_id": "SETTER_SHARMA", "in_past_5_years": False, "past_years_appeared": []
    },

    # --- PART C: 20-Mark Scenario / Case-Study Questions ---
    {
        "id": "GIT-SUP-C01",
        "text": "A FinTech startup is launching a cloud-native UPI payment platform under strict RBI security and uptime mandates. a) Perform a life cycle security risk analysis identifying key threats, vulnerabilities, and architectural controls using defense-in-depth. (10 Marks) b) Design a 4-stage System Survivability plan (resistance, recognition, recovery, adaptation) to keep critical payment settlement operational during a DDoS attack. (10 Marks)",
        "module_no": 3, "marks": 20, "co": "CO3", "bloom": "L6",
        "setter_id": "QB_SPM_SCENARIO", "in_past_5_years": False, "past_years_appeared": []
    },
    {
        "id": "GIT-SUP-C02",
        "text": "An automotive supplier is building the Saturn Windshield Wiper Controller and an online Commission calculation module for sales agents. a) Derive Boundary Value Analysis (BVA) and Worst-Case test suites for the Commission problem (10% up to 1000, 15% for 1001–1800, 20% above 1800). (10 Marks) b) Formulate Strong Robust Equivalence Class test cases and explain the testing levels required before production sign-off. (10 Marks)",
        "module_no": 5, "marks": 20, "co": "CO5", "bloom": "L6",
        "setter_id": "QB_SPM_SCENARIO", "in_past_5_years": False, "past_years_appeared": []
    },
    {
        "id": "GIT-SUP-C03",
        "text": "A national bank is deploying a Simple Automatic Teller Machine (SATM) network across rural and urban branches. a) Identify system-level test cases from the SATM specification using Venn diagram behavioral insights and error/fault taxonomy. (10 Marks) b) Design a risk management and security engineering framework to mitigate PIN-skimming, network drop, and cash-dispenser state faults. (10 Marks)",
        "module_no": 4, "marks": 20, "co": "CO4", "bloom": "L5",
        "setter_id": "QB_SPM_SCENARIO", "in_past_5_years": False, "past_years_appeared": []
    },
    {
        "id": "GIT-SUP-C04",
        "text": "A healthcare SaaS vendor must deliver an AI diagnostic portal in 6 months using Agile sprints while meeting HIPAA security compliance. a) Compare software pricing and COCOMO II estimation factors, and build an Agile release & Jira sprint-tracking plan. (10 Marks) b) Design a comprehensive Equivalence Class & Boundary Value Testing suite for the patient dosage validator module. (10 Marks)",
        "module_no": 2, "marks": 20, "co": "CO2", "bloom": "L6",
        "setter_id": "QB_SPM_SCENARIO", "in_past_5_years": False, "past_years_appeared": []
    }
]
