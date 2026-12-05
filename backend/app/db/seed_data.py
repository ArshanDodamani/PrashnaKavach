"""
Curated Software Project Management (SPM) Syllabus and Question Bank
For 5th Semester B.E. (VTU Syllabus 21CS51)
Includes:
  - 5 Modules with CO1 - CO5
  - 50+ Real Exam Questions
  - Multi-setter variants with intentional paraphrased duplicates
  - 5-Year Past Exam appearances (2021-2025)
  - Varied Bloom's cognitive taxonomy levels
"""

SPM_SYLLABUS = [
    {
        "module_no": 1,
        "title": "Introduction to Software Project Management & Project Evaluation",
        "co": "CO1",
        "description": "Activities covered by SPM, management control, project evaluation, cost-benefit analysis, cash flow forecasting, risk evaluation.",
        "keywords": [
            "project management", "activities", "management control", "project evaluation",
            "cost-benefit", "cash flow", "net present value", "npv", "internal rate of return",
            "irr", "payback period", "risk evaluation", "step wise planning"
        ]
    },
    {
        "module_no": 2,
        "title": "Project Life Cycles & Software Effort Estimation",
        "co": "CO2",
        "description": "Waterfall, spiral, agile, scrum, effort estimation models, COCOMO II, function point analysis, parametric models.",
        "keywords": [
            "life cycle", "waterfall", "spiral", "agile", "scrum", "effort estimation",
            "cocomo", "function point", "fpa", "lines of code", "loc", "albrecht",
            "intermediate cocomo", "parametric models", "analogy"
        ]
    },
    {
        "module_no": 3,
        "title": "Activity Planning & Sequencing",
        "co": "CO3",
        "description": "Objectives of activity planning, work breakdown structure (WBS), network models, CPM (Critical Path Method), PERT, precedence networks.",
        "keywords": [
            "activity planning", "wbs", "work breakdown structure", "cpm", "critical path",
            "pert", "precedence", "network model", "forward pass", "backward pass",
            "slack", "float", "activity on arrow", "activity on node"
        ]
    },
    {
        "module_no": 4,
        "title": "Risk Management & Resource Allocation",
        "co": "CO4",
        "description": "Nature of risk, risk identification, assessment, risk planning, risk reduction leverage, resource allocation, resource smoothing and leveling.",
        "keywords": [
            "risk management", "risk identification", "risk assessment", "risk planning",
            "risk mitigation", "disaster recovery", "contingency", "risk",
            "risk reduction leverage", "rrl", "resource allocation", "resource smoothing",
            "resource leveling", "clashing", "critical chain", "hazard analysis"
        ]
    },
    {
        "module_no": 5,
        "title": "Monitoring, Control & Managing People in Teams",
        "co": "CO5",
        "description": "Earned Value Analysis (EVA), monitoring progress, cost variances, schedule variance, Oldham-Hackman model, motivation, team structures.",
        "keywords": [
            "monitoring", "control", "earned value analysis", "eva", "cpi", "spi",
            "cost variance", "schedule variance", "oldham-hackman", "maslow", "herzberg",
            "motivation", "team structure", "chief programmer", "leadership"
        ]
    }
]

RAW_QUESTIONS_DATA = [
    # --- MODULE 1 ---
    {
        "id": "SPM-Q001",
        "text": "What is software project management? Explain the contract management and technical project management activities.",
        "module_no": 1,
        "marks": 2,
        "co": "CO1",
        "bloom": "L1",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": True,
        "past_years_appeared": [2021, 2023]
    },
    {
        "id": "SPM-Q002",
        "text": "Define software project management and briefly outline the key responsibilities of a project manager.",
        "module_no": 1,
        "marks": 2,
        "co": "CO1",
        "bloom": "L1",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q003",
        "text": "Explain the important characteristics of software projects that distinguish them from traditional engineering projects.",
        "module_no": 1,
        "marks": 8,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": True,
        "past_years_appeared": [2022]
    },
    {
        "id": "SPM-Q004",
        "text": "Discuss the salient features and characteristics of software project management.", # PARAPHRASE OF Q003!
        "module_no": 1,
        "marks": 8,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q005",
        "text": "What are the characteristics of software project management?", # PARAPHRASE OF Q003 & Q004!
        "module_no": 1,
        "marks": 2,
        "co": "CO1",
        "bloom": "L1",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q006",
        "text": "Calculate Net Present Value (NPV) and Payback Period for a software project with given cash flow estimates.",
        "module_no": 1,
        "marks": 8,
        "co": "CO1",
        "bloom": "L3",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q007",
        "text": "Compare and contrast Net Present Value (NPV) with Internal Rate of Return (IRR) for project evaluation.",
        "module_no": 1,
        "marks": 8,
        "co": "CO1",
        "bloom": "L4",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q008",
        "text": "Explain the Step Wise planning methodology in software project planning with a neat flowchart.",
        "module_no": 1,
        "marks": 8,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": True,
        "past_years_appeared": [2024]
    },
    {
        "id": "SPM-Q009",
        "text": "Describe the cost-benefit analysis techniques used in project evaluation.",
        "module_no": 1,
        "marks": 8,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },

    # --- MODULE 2 ---
    {
        "id": "SPM-Q010",
        "text": "What is Albrecht Function Point Analysis (FPA)? State the five Information Domain components.",
        "module_no": 2,
        "marks": 2,
        "co": "CO2",
        "bloom": "L1",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q011",
        "text": "Define Function Point Analysis and list its fundamental elements.", # PARAPHRASE OF Q010
        "module_no": 2,
        "marks": 2,
        "co": "CO2",
        "bloom": "L1",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": True,
        "past_years_appeared": [2022]
    },
    {
        "id": "SPM-Q012",
        "text": "Explain the COCOMO II effort estimation model and differentiate between application composition, early design and post-architecture models.",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L4",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": True,
        "past_years_appeared": [2023]
    },
    {
        "id": "SPM-Q013",
        "text": "Discuss the three stages of the COCOMO II estimation model with mathematical equations.", # PARAPHRASE OF Q012
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L2",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q014",
        "text": "Compute Function Points for a system with 50 external inputs, 40 external outputs, 30 inquiry types, 10 internal logical files and 5 external interfaces.",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L3",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q015",
        "text": "Compare the Waterfall model with Agile Scrum methodology for a safety-critical medical application.",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L5",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q016",
        "text": "Describe the Boehm Spiral model and justify why it is risk-driven.",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L5",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q017",
        "text": "What is Lines of Code (LOC) metric? State its advantages and limitations in effort estimation.",
        "module_no": 2,
        "marks": 2,
        "co": "CO2",
        "bloom": "L2",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": True,
        "past_years_appeared": [2025]
    },

    # --- MODULE 3 ---
    {
        "id": "SPM-Q018",
        "text": "What is a Work Breakdown Structure (WBS)? State the difference between product-based and activity-based WBS.",
        "module_no": 3,
        "marks": 2,
        "co": "CO3",
        "bloom": "L1",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q019",
        "text": "Define Work Breakdown Structure (WBS) and state its importance in project scheduling.", # PARAPHRASE OF Q018
        "module_no": 3,
        "marks": 2,
        "co": "CO3",
        "bloom": "L1",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": True,
        "past_years_appeared": [2021]
    },
    {
        "id": "SPM-Q020",
        "text": "Construct a Precedence Network and find the Critical Path, Total Float and Free Float for the given set of project activities.",
        "module_no": 3,
        "marks": 8,
        "co": "CO3",
        "bloom": "L3",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q021",
        "text": "Demonstrate the Forward Pass and Backward Pass calculations in Critical Path Method (CPM) using an example activity network.",
        "module_no": 3,
        "marks": 8,
        "co": "CO3",
        "bloom": "L3",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": True,
        "past_years_appeared": [2023]
    },
    {
        "id": "SPM-Q022",
        "text": "Explain PERT (Program Evaluation and Review Technique) with three-point time estimates (optimistic, most likely, pessimistic).",
        "module_no": 3,
        "marks": 8,
        "co": "CO3",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q023",
        "text": "Distinguish between Activity-on-Arrow (AOA) and Activity-on-Node (AON) network representations.",
        "module_no": 3,
        "marks": 8,
        "co": "CO3",
        "bloom": "L4",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q024",
        "text": "What is total float and free float in activity network planning?",
        "module_no": 3,
        "marks": 2,
        "co": "CO3",
        "bloom": "L2",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },

    # --- MODULE 4 ---
    {
        "id": "SPM-Q025",
        "text": "What is Risk Management? List the categories of software risks.",
        "module_no": 4,
        "marks": 2,
        "co": "CO4",
        "bloom": "L1",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q026",
        "text": "Define project risk and identify the key steps involved in risk management.", # PARAPHRASE OF Q025
        "module_no": 4,
        "marks": 2,
        "co": "CO4",
        "bloom": "L1",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": True,
        "past_years_appeared": [2022]
    },
    {
        "id": "SPM-Q027",
        "text": "Explain Risk Exposure (RE) and Risk Reduction Leverage (RRL) with suitable examples and equations.",
        "module_no": 4,
        "marks": 8,
        "co": "CO4",
        "bloom": "L2",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q028",
        "text": "Calculate Risk Reduction Leverage (RRL) to decide between two risk mitigating strategies for a cloud deployment.",
        "module_no": 4,
        "marks": 8,
        "co": "CO4",
        "bloom": "L3",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q029",
        "text": "Compare Resource Leveling and Resource Smoothing in software project resource allocation.",
        "module_no": 4,
        "marks": 8,
        "co": "CO4",
        "bloom": "L4",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": True,
        "past_years_appeared": [2024]
    },
    {
        "id": "SPM-Q030",
        "text": "Differentiate between resource smoothing and resource leveling techniques.", # PARAPHRASE OF Q029
        "module_no": 4,
        "marks": 8,
        "co": "CO4",
        "bloom": "L4",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q031",
        "text": "Design a comprehensive Risk Management Plan for migrating a legacy banking portal to microservices.",
        "module_no": 4,
        "marks": 8,
        "co": "CO4",
        "bloom": "L6",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },

    # --- MODULE 5 ---
    {
        "id": "SPM-Q032",
        "text": "What is Earned Value Analysis (EVA)? Define Planned Value (PV), Earned Value (EV) and Actual Cost (AC).",
        "module_no": 5,
        "marks": 2,
        "co": "CO5",
        "bloom": "L1",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": True,
        "past_years_appeared": [2021]
    },
    {
        "id": "SPM-Q033",
        "text": "Define Earned Value Management and state the formulas for CV and SV.", # PARAPHRASE OF Q032
        "module_no": 5,
        "marks": 2,
        "co": "CO5",
        "bloom": "L1",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q034",
        "text": "Given PV = 50,000, EV = 45,000, and AC = 55,000: Calculate Cost Variance (CV), Schedule Variance (SV), CPI, and SPI, and interpret the project health.",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L3",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": True,
        "past_years_appeared": [2023]
    },
    {
        "id": "SPM-Q035",
        "text": "Explain the Oldham-Hackman job characteristics model and discuss how it improves programmer job satisfaction.",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q036",
        "text": "Compare Maslow's Hierarchy of Needs with Herzberg's Two-Factor motivation theory in managing software engineering teams.",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L4",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q037",
        "text": "Evaluate the strengths and weaknesses of Chief Programmer Team organization versus Egoless Programming Team structure.",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L5",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q038",
        "text": "What is Schedule Performance Index (SPI) and Cost Performance Index (CPI)?",
        "module_no": 5,
        "marks": 2,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },

    # Additional pool items for Set B diversity and 0-shared concepts
    {
        "id": "SPM-Q039",
        "text": "State the differences between software development and maintenance projects.",
        "module_no": 1,
        "marks": 2,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q040",
        "text": "Explain portfolio management and strategic assessment in project selection.",
        "module_no": 1,
        "marks": 8,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q049",
        "text": "Describe the technical assessment criteria for software projects.",
        "module_no": 1,
        "marks": 8,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q050",
        "text": "Define payback period and explain its significance in project appraisal.",
        "module_no": 1,
        "marks": 2,
        "co": "CO1",
        "bloom": "L1",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q041",
        "text": "What is extreme programming (XP)? Outline its core values and practices.",
        "module_no": 2,
        "marks": 2,
        "co": "CO2",
        "bloom": "L1",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q042",
        "text": "Describe the principles of Agile Manifesto and discuss sprint planning in Scrum.",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L2",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q051",
        "text": "Explain the prototyping model of software development. Discuss evolutionary vs throwaway prototyping.",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q052",
        "text": "State Parkinson's Law and Brooks' Law in the context of software effort estimation.",
        "module_no": 2,
        "marks": 2,
        "co": "CO2",
        "bloom": "L1",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q043",
        "text": "What is Hammock activity in network scheduling?",
        "module_no": 3,
        "marks": 2,
        "co": "CO3",
        "bloom": "L1",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q044",
        "text": "Explain the concept of Shortening Project Duration through activity crashing and fast tracking.",
        "module_no": 3,
        "marks": 8,
        "co": "CO3",
        "bloom": "L4",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q053",
        "text": "Define lead time and lag time in precedence network diagrams with diagrams.",
        "module_no": 3,
        "marks": 2,
        "co": "CO3",
        "bloom": "L1",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q054",
        "text": "Describe sequencing and scheduling activities using Gantt charts and Milestone charts.",
        "module_no": 3,
        "marks": 8,
        "co": "CO3",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q055",
        "text": "Explain the formulation of a project schedule network and how dummy activities are used.",
        "module_no": 3,
        "marks": 8,
        "co": "CO3",
        "bloom": "L3",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q045",
        "text": "What is a Risk Breakdown Structure (RBS)? Give an example.",
        "module_no": 4,
        "marks": 2,
        "co": "CO4",
        "bloom": "L1",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q046",
        "text": "Discuss Monte Carlo simulation for quantitative risk analysis in project schedules.",
        "module_no": 4,
        "marks": 8,
        "co": "CO4",
        "bloom": "L4",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q056",
        "text": "Define hazard identification and discuss safety-critical systems risk mitigation.",
        "module_no": 4,
        "marks": 2,
        "co": "CO4",
        "bloom": "L1",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q057",
        "text": "Explain the Critical Chain approach to resource scheduling and buffer management.",
        "module_no": 4,
        "marks": 8,
        "co": "CO4",
        "bloom": "L3",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q058",
        "text": "Discuss published resource allocation heuristics used when resolving resource constraints.",
        "module_no": 4,
        "marks": 8,
        "co": "CO4",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q047",
        "text": "What is visual control in project monitoring? Explain the use of Gantt charts.",
        "module_no": 5,
        "marks": 2,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q048",
        "text": "Discuss the five stages of team development according to Tuckman's model (Forming, Storming, Norming, Performing, Adjourning).",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q059",
        "text": "Define Cost Performance Index (CPI) and explain how it forecasts Estimate at Completion (EAC).",
        "module_no": 5,
        "marks": 2,
        "co": "CO5",
        "bloom": "L1",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q060",
        "text": "Explain Vroom's Expectancy theory of motivation and its application to software engineers.",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q061",
        "text": "Compare democratic decentralized team structure with controlled centralized team structure.",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L4",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q062",
        "text": "What is management control in software projects? Describe the three stages of management control cycle.",
        "module_no": 1,
        "marks": 8,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": True,
        "past_years_appeared": [2022]
    },
    {
        "id": "SPM-Q063",
        "text": "Explain Step 0 (Select project) and Step 1 (Identify project scope and objectives) in Step Wise project planning.",
        "module_no": 1,
        "marks": 8,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q064",
        "text": "Discuss Step 2 (Identify project infrastructure) and Step 3 (Analyze project characteristics) in Step Wise planning.",
        "module_no": 1,
        "marks": 8,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q065",
        "text": "Explain Step 4 (Identify project products and activities) and Step 5 (Estimate effort for each activity) of Step Wise planning.",
        "module_no": 1,
        "marks": 8,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": True,
        "past_years_appeared": [2024]
    },
    {
        "id": "SPM-Q066",
        "text": "Discuss Step 6 through Step 10 of Step Wise planning with emphasis on resource allocation and plan review.",
        "module_no": 1,
        "marks": 8,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q067",
        "text": "What is cost-benefit evaluation? Differentiate between development costs, setup costs and operational costs.",
        "module_no": 1,
        "marks": 6,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q068",
        "text": "Explain Return on Investment (ROI) and state the formula for calculating accounting rate of return.",
        "module_no": 1,
        "marks": 2,
        "co": "CO1",
        "bloom": "L1",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": True,
        "past_years_appeared": [2021]
    },
    {
        "id": "SPM-Q069",
        "text": "Consider two candidate projects with cash flows: Project Alpha (Cost 100k, Year 1-4 returns: 30k, 40k, 50k, 20k) and Project Beta (Cost 120k, Year 1-4 returns: 40k, 40k, 40k, 40k). Calculate Payback Period for both and recommend the better project.",
        "module_no": 1,
        "marks": 10,
        "co": "CO1",
        "bloom": "L3",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q070",
        "text": "Given a discount rate of 10%, calculate the Net Present Value (NPV) for a project requiring an initial investment of Rs. 2,00,000 and yielding annual net cash flows of Rs. 70,000 for four consecutive years.",
        "module_no": 1,
        "marks": 8,
        "co": "CO1",
        "bloom": "L3",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": True,
        "past_years_appeared": [2023]
    },
    {
        "id": "SPM-Q071",
        "text": "What is Internal Rate of Return (IRR)? Explain how IRR is evaluated using linear interpolation when NPV is known at two discount rates.",
        "module_no": 1,
        "marks": 8,
        "co": "CO1",
        "bloom": "L3",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q072",
        "text": "Explain how sensitivity analysis is applied in cost-benefit evaluation to assess the impact of cost escalation.",
        "module_no": 1,
        "marks": 6,
        "co": "CO1",
        "bloom": "L4",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q073",
        "text": "Describe Decision Trees as a quantitative risk evaluation tool during project selection with an example.",
        "module_no": 1,
        "marks": 8,
        "co": "CO1",
        "bloom": "L3",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q074",
        "text": "What is strategic assessment in project evaluation? How does a proposed project align with corporate business goals?",
        "module_no": 1,
        "marks": 6,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q075",
        "text": "Distinguish between contract management, procurement management, and technical engineering project management.",
        "module_no": 1,
        "marks": 6,
        "co": "CO1",
        "bloom": "L4",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": True,
        "past_years_appeared": [2025]
    },
    {
        "id": "SPM-Q076",
        "text": "Explain the characteristics of software systems: Invisibility, Complexity, Conformity and Changeability (Brooks' criteria).",
        "module_no": 1,
        "marks": 8,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q077",
        "text": "What are project stakeholders? Distinguish between internal stakeholders, external stakeholders, and project champions.",
        "module_no": 1,
        "marks": 2,
        "co": "CO1",
        "bloom": "L1",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q078",
        "text": "Discuss the process of cash flow forecasting and highlight why positive cumulative profit can still lead to insolvency.",
        "module_no": 1,
        "marks": 8,
        "co": "CO1",
        "bloom": "L4",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q079",
        "text": "Define project charter and identify the essential sections required in a baseline project plan.",
        "module_no": 1,
        "marks": 2,
        "co": "CO1",
        "bloom": "L1",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q080",
        "text": "Develop a business case and project appraisal framework for replacing an on-premise ERP system with a SaaS solution.",
        "module_no": 1,
        "marks": 16,
        "co": "CO1",
        "bloom": "L6",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q081",
        "text": "What is Discounted Cash Flow (DCF)? Write the mathematical expression for present value discount factor.",
        "module_no": 1,
        "marks": 2,
        "co": "CO1",
        "bloom": "L1",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q082",
        "text": "Explain why projects fail to meet their objectives and discuss how management control prevents scope creep.",
        "module_no": 1,
        "marks": 8,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q083",
        "text": "Compare Cost-Benefit Analysis with Cost-Effectiveness Analysis for public healthcare software systems.",
        "module_no": 1,
        "marks": 8,
        "co": "CO1",
        "bloom": "L4",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q084",
        "text": "What is opportunity cost in project evaluation? Give a concrete software industry example.",
        "module_no": 1,
        "marks": 2,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q085",
        "text": "Discuss the five essential phases of project life cycle: Initiation, Planning, Execution, Monitoring, and Closure.",
        "module_no": 1,
        "marks": 8,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q086",
        "text": "What is the V-process model? Illustrate how each development phase maps directly to an associated testing phase.",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L2",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": True,
        "past_years_appeared": [2021]
    },
    {
        "id": "SPM-Q087",
        "text": "Explain the Boehm Spiral model quadrants: Objective setting, Risk assessment, Development & validation, and Review.",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L2",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": True,
        "past_years_appeared": [2023]
    },
    {
        "id": "SPM-Q088",
        "text": "What is Incremental Delivery? Contrast it with evolutionary prototyping and big-bang delivery.",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L4",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q089",
        "text": "Describe the Scrum framework: Product Owner, Scrum Master, Developers, Daily Scrum, Sprint Review, and Retrospective.",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L2",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q090",
        "text": "What is Extreme Programming (XP)? Discuss Pair Programming, Continuous Integration, Test-Driven Development (TDD) and Refactoring.",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": True,
        "past_years_appeared": [2024]
    },
    {
        "id": "SPM-Q091",
        "text": "Explain the major problems caused by under-estimating and over-estimating software project effort.",
        "module_no": 2,
        "marks": 6,
        "co": "CO2",
        "bloom": "L2",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q092",
        "text": "Discuss the Delphi technique and Wideband Delphi method for expert-judgment software effort estimation.",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L2",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q093",
        "text": "Explain estimation by analogy (case-based estimation) and outline the steps in identifying similar past projects.",
        "module_no": 2,
        "marks": 6,
        "co": "CO2",
        "bloom": "L2",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q094",
        "text": "In Albrecht Function Point Analysis, define Internal Logical Files (ILF) and External Interface Files (EIF).",
        "module_no": 2,
        "marks": 2,
        "co": "CO2",
        "bloom": "L1",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q095",
        "text": "In Albrecht FPA, define External Inputs (EI), External Outputs (EO), and External Inquiries (EQ).",
        "module_no": 2,
        "marks": 2,
        "co": "CO2",
        "bloom": "L1",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q096",
        "text": "Explain the 14 General System Characteristics (GSCs) used to compute the Value Adjustment Factor (VAF) in FPA.",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L2",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": True,
        "past_years_appeared": [2022]
    },
    {
        "id": "SPM-Q097",
        "text": "Compute Unadjusted Function Points (UFP) for an inventory system having: 10 low-complexity EIs, 5 average EOs, 8 high EQs, 4 average ILFs, and 2 low EIFs.",
        "module_no": 2,
        "marks": 10,
        "co": "CO2",
        "bloom": "L3",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q098",
        "text": "Explain COCOMO 81 intermediate model: write equations for Effort and Schedule across Organic, Semidetached and Embedded modes.",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L3",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": True,
        "past_years_appeared": [2021, 2023]
    },
    {
        "id": "SPM-Q099",
        "text": "A software project is estimated at 32 KLOC in semidetached mode. Using basic COCOMO (a=3.0, b=1.12, c=2.5, d=0.35), calculate Effort in Person-Months and Development Time in months.",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L3",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q100",
        "text": "Discuss the five Scale Factors in COCOMO II that determine the exponent of size: Precedentedness, Development Flexibility, Architecture/Risk Resolution, Team Cohesion, and Process Maturity.",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L4",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": True,
        "past_years_appeared": [2024]
    },
    {
        "id": "SPM-Q101",
        "text": "Explain the 17 Cost Drivers (effort multipliers) used in the COCOMO II Post-Architecture estimation model.",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L2",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q102",
        "text": "What is COSMIC Full Function Point methodology? How does it differ from traditional Albrecht FPA?",
        "module_no": 2,
        "marks": 6,
        "co": "CO2",
        "bloom": "L4",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q103",
        "text": "Explain Use Case Points (UCP) method: Unadjusted Use Case Weight (UUCW) and Unadjusted Actor Weight (UAW).",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L2",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q104",
        "text": "What is top-down estimation versus bottom-up estimation? State two benefits and two drawbacks of each.",
        "module_no": 2,
        "marks": 6,
        "co": "CO2",
        "bloom": "L4",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q105",
        "text": "What is Capers Jones' rule of thumb for estimating project schedules based on function points?",
        "module_no": 2,
        "marks": 2,
        "co": "CO2",
        "bloom": "L1",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q106",
        "text": "Design an effort estimation pipeline for an autonomous drone software suite using a hybrid of FPA and COCOMO II.",
        "module_no": 2,
        "marks": 16,
        "co": "CO2",
        "bloom": "L6",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q107",
        "text": "Compare DSDM (Dynamic Systems Development Method) with Scrum with respect to timeboxing and MoSCoW prioritization.",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L4",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q108",
        "text": "Explain Brooks' Law: 'Adding manpower to a late software project makes it later.' Provide theoretical communication channel derivation.",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L3",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": True,
        "past_years_appeared": [2025]
    },
    {
        "id": "SPM-Q109",
        "text": "What are the four prerequisites that must be met before creating a realistic activity network?",
        "module_no": 3,
        "marks": 2,
        "co": "CO3",
        "bloom": "L1",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q110",
        "text": "Explain Product Breakdown Structure (PBS) and Product Flow Diagram (PFD) with an example software project.",
        "module_no": 3,
        "marks": 8,
        "co": "CO3",
        "bloom": "L2",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": True,
        "past_years_appeared": [2022]
    },
    {
        "id": "SPM-Q111",
        "text": "Distinguish between a product-based WBS and an activity-based WBS with neat hierarchical diagrams.",
        "module_no": 3,
        "marks": 8,
        "co": "CO3",
        "bloom": "L4",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q112",
        "text": "What is the 100% rule in Work Breakdown Structures? Why is it fundamental to activity planning?",
        "module_no": 3,
        "marks": 2,
        "co": "CO3",
        "bloom": "L1",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q113",
        "text": "Explain the four dependency relationship types in Precedence Networks: Finish-to-Start (FS), Start-to-Start (SS), Finish-to-Finish (FF), and Start-to-Finish (SF).",
        "module_no": 3,
        "marks": 8,
        "co": "CO3",
        "bloom": "L2",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": True,
        "past_years_appeared": [2023]
    },
    {
        "id": "SPM-Q114",
        "text": "What are lead time and lag time in precedence relationships? Illustrate with a concrete software testing example.",
        "module_no": 3,
        "marks": 2,
        "co": "CO3",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q115",
        "text": "Define Early Start (ES), Early Finish (EF), Late Start (LS), and Late Finish (LF) in CPM network calculations.",
        "module_no": 3,
        "marks": 2,
        "co": "CO3",
        "bloom": "L1",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q116",
        "text": "For a project with activities A(4d), B(3d after A), C(6d after A), D(2d after B, C), and E(5d after D): Perform Forward Pass and Backward Pass to find the critical path and project completion duration.",
        "module_no": 3,
        "marks": 10,
        "co": "CO3",
        "bloom": "L3",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": True,
        "past_years_appeared": [2021]
    },
    {
        "id": "SPM-Q117",
        "text": "Distinguish between Total Float, Free Float, and Interfering Float with mathematical equations and network sketches.",
        "module_no": 3,
        "marks": 8,
        "co": "CO3",
        "bloom": "L4",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": True,
        "past_years_appeared": [2024]
    },
    {
        "id": "SPM-Q118",
        "text": "What is an independent float in network planning? Write the formula for independent float.",
        "module_no": 3,
        "marks": 2,
        "co": "CO3",
        "bloom": "L1",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q119",
        "text": "What is a dummy activity in Activity-on-Arrow (AOA) networks? State two conditions where a dummy activity is indispensable.",
        "module_no": 3,
        "marks": 2,
        "co": "CO3",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q120",
        "text": "In PERT analysis, state the formulas for expected activity duration (te) and standard deviation (sigma) given optimistic (a), most likely (m), and pessimistic (b) estimates.",
        "module_no": 3,
        "marks": 2,
        "co": "CO3",
        "bloom": "L1",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q121",
        "text": "A project activity has a=5 days, m=8 days, and b=17 days. Calculate its expected duration, variance, and standard deviation.",
        "module_no": 3,
        "marks": 6,
        "co": "CO3",
        "bloom": "L3",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q122",
        "text": "Given a critical path with expected duration of 42 weeks and total variance of 9 weeks, calculate the probability of finishing within 45 weeks (using standard normal distribution Z-table).",
        "module_no": 3,
        "marks": 8,
        "co": "CO3",
        "bloom": "L3",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": True,
        "past_years_appeared": [2025]
    },
    {
        "id": "SPM-Q123",
        "text": "Explain Activity Crashing in network models. Define crash cost, normal cost, crash time, normal time, and cost slope.",
        "module_no": 3,
        "marks": 8,
        "co": "CO3",
        "bloom": "L3",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q124",
        "text": "Contrast Activity Crashing with Fast Tracking as techniques to compress project schedule without reducing scope.",
        "module_no": 3,
        "marks": 6,
        "co": "CO3",
        "bloom": "L4",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q125",
        "text": "What is dangling activity in network diagrams? Why must dangling be eliminated before analysis?",
        "module_no": 3,
        "marks": 2,
        "co": "CO3",
        "bloom": "L1",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q126",
        "text": "What is a hammock activity? How is its duration determined dynamically by other activities?",
        "module_no": 3,
        "marks": 2,
        "co": "CO3",
        "bloom": "L2",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q127",
        "text": "Formulate a linear programming or constraint model to find the minimum cost schedule compression (crashing) for an enterprise activity network.",
        "module_no": 3,
        "marks": 16,
        "co": "CO3",
        "bloom": "L6",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q128",
        "text": "Describe the construction of a linked bar chart (Gantt chart with dependencies) and its limitations.",
        "module_no": 3,
        "marks": 6,
        "co": "CO3",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q129",
        "text": "Explain how multiple critical paths increase project delivery risk in PERT and CPM networks.",
        "module_no": 3,
        "marks": 6,
        "co": "CO3",
        "bloom": "L4",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q130",
        "text": "What is an activity cycle in network logic? Explain why cycles invalidate topological sorting.",
        "module_no": 3,
        "marks": 2,
        "co": "CO3",
        "bloom": "L2",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q131",
        "text": "What is a risk? Differentiate between risks, issues, and hazards in software project environments.",
        "module_no": 4,
        "marks": 2,
        "co": "CO4",
        "bloom": "L2",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q132",
        "text": "Explain Boehm's top ten software risk items and corresponding risk management techniques.",
        "module_no": 4,
        "marks": 8,
        "co": "CO4",
        "bloom": "L2",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": True,
        "past_years_appeared": [2022]
    },
    {
        "id": "SPM-Q133",
        "text": "Describe the four core steps of risk management cycle: Risk identification, Risk analysis, Risk planning, and Risk monitoring.",
        "module_no": 4,
        "marks": 8,
        "co": "CO4",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": True,
        "past_years_appeared": [2021]
    },
    {
        "id": "SPM-Q134",
        "text": "What is a Risk Breakdown Structure (RBS)? Sketch an RBS showing Technical, External, Organizational and Project Management risk categories.",
        "module_no": 4,
        "marks": 8,
        "co": "CO4",
        "bloom": "L2",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q135",
        "text": "Define Risk Probability (P) and Risk Impact (I). How is a Probability-Impact (P-I) risk matrix constructed and calibrated?",
        "module_no": 4,
        "marks": 8,
        "co": "CO4",
        "bloom": "L3",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": True,
        "past_years_appeared": [2023]
    },
    {
        "id": "SPM-Q136",
        "text": "A safety-critical software risk has a probability of occurrence of 0.20 and potential damage of Rs. 50,00,000. Calculate its Risk Exposure (RE).",
        "module_no": 4,
        "marks": 2,
        "co": "CO4",
        "bloom": "L3",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q137",
        "text": "A team has an initial Risk Exposure of Rs. 8,00,000. Countermeasure A costs Rs. 1,00,000 and reduces RE to Rs. 3,00,000. Countermeasure B costs Rs. 1,50,000 and reduces RE to Rs. 2,00,000. Calculate Risk Reduction Leverage (RRL) for both and advise management.",
        "module_no": 4,
        "marks": 10,
        "co": "CO4",
        "bloom": "L3",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": True,
        "past_years_appeared": [2024]
    },
    {
        "id": "SPM-Q138",
        "text": "Explain the four primary risk response strategies: Risk Avoidance, Risk Transference, Risk Mitigation, and Risk Acceptance.",
        "module_no": 4,
        "marks": 8,
        "co": "CO4",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q139",
        "text": "What is Monte Carlo simulation? How does it model uncertain activity durations and deliver a probability distribution of completion dates?",
        "module_no": 4,
        "marks": 8,
        "co": "CO4",
        "bloom": "L3",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q140",
        "text": "Classify project resources into: Labour, Equipment, Materials, Space, and Services with software project examples.",
        "module_no": 4,
        "marks": 6,
        "co": "CO4",
        "bloom": "L2",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q141",
        "text": "What is a resource histogram? Explain how it identifies resource over-allocation and peaks.",
        "module_no": 4,
        "marks": 6,
        "co": "CO4",
        "bloom": "L2",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q142",
        "text": "Contrast Resource Leveling with Resource Smoothing in terms of project end date constraints and resource limits.",
        "module_no": 4,
        "marks": 8,
        "co": "CO4",
        "bloom": "L4",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": True,
        "past_years_appeared": [2025]
    },
    {
        "id": "SPM-Q143",
        "text": "Explain Burman's priority rules / heuristics used when resolving resource conflicts during activity scheduling.",
        "module_no": 4,
        "marks": 8,
        "co": "CO4",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q144",
        "text": "Describe Critical Chain Project Management (CCPM). Explain Project Buffers, Feeding Buffers, and Resource Buffers.",
        "module_no": 4,
        "marks": 8,
        "co": "CO4",
        "bloom": "L2",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q145",
        "text": "What is student syndrome and Parkinson's Law in the context of Goldratt's Critical Chain methodology?",
        "module_no": 4,
        "marks": 2,
        "co": "CO4",
        "bloom": "L2",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q146",
        "text": "Formulate an optimal resource-constrained project scheduling problem (RCPSP) using constraint satisfaction or integer programming.",
        "module_no": 4,
        "marks": 16,
        "co": "CO4",
        "bloom": "L6",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q147",
        "text": "Explain the role of a Risk Register in software projects. What fields must be tracked for active risks?",
        "module_no": 4,
        "marks": 6,
        "co": "CO4",
        "bloom": "L2",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q148",
        "text": "What is secondary risk? Give an example where a risk mitigation strategy introduced a new unforeseen risk.",
        "module_no": 4,
        "marks": 2,
        "co": "CO4",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q149",
        "text": "Explain qualitative risk assessment versus quantitative risk assessment with respective strengths and limitations.",
        "module_no": 4,
        "marks": 8,
        "co": "CO4",
        "bloom": "L4",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q150",
        "text": "Define resource clashing. How does a project manager resolve competing resource requests between two critical activities?",
        "module_no": 4,
        "marks": 6,
        "co": "CO4",
        "bloom": "L3",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q151",
        "text": "What is the monitoring and control cycle? Sketch the feedback loop connecting planned progress, actual data, and corrective action.",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": True,
        "past_years_appeared": [2021]
    },
    {
        "id": "SPM-Q152",
        "text": "In Earned Value Management (EVM), define Planned Value (PV), Earned Value (EV), and Actual Cost (AC).",
        "module_no": 5,
        "marks": 2,
        "co": "CO5",
        "bloom": "L1",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q153",
        "text": "State the formulas for Cost Variance (CV) and Schedule Variance (SV). What do positive and negative values signify?",
        "module_no": 5,
        "marks": 2,
        "co": "CO5",
        "bloom": "L1",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q154",
        "text": "State the formulas for Cost Performance Index (CPI) and Schedule Performance Index (SPI). What indicates a project running over budget?",
        "module_no": 5,
        "marks": 2,
        "co": "CO5",
        "bloom": "L1",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q155",
        "text": "At day 50 of a 100-day project, BAC = Rs. 10,00,000. The schedule planned 50% work (PV = Rs. 5,00,000), but actual progress is 40% (EV = Rs. 4,00,000) with AC = Rs. 4,80,000. Calculate CV, SV, CPI, SPI, and Estimate at Completion (EAC).",
        "module_no": 5,
        "marks": 10,
        "co": "CO5",
        "bloom": "L3",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": True,
        "past_years_appeared": [2022]
    },
    {
        "id": "SPM-Q156",
        "text": "Explain the 50/50 rule and the 0/100 rule in allocating Earned Value to ongoing software work packages.",
        "module_no": 5,
        "marks": 2,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q157",
        "text": "What is visual control in project monitoring? Explain the use of slip charts, milestone tracking, and burn-down charts in Agile.",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": True,
        "past_years_appeared": [2023]
    },
    {
        "id": "SPM-Q158",
        "text": "Describe the change control procedure in software project tracking: Request, Analysis, Approval, Implementation, and Verification.",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q159",
        "text": "Explain the five stages of group development in Tuckman's model: Forming, Storming, Norming, Performing, and Adjourning.",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": True,
        "past_years_appeared": [2024]
    },
    {
        "id": "SPM-Q160",
        "text": "Explain Maslow's Hierarchy of Human Needs: Physiological, Safety, Social, Esteem, and Self-Actualization applied to software developers.",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q161",
        "text": "Contrast Herzberg's Hygiene factors (salary, working conditions) with Motivators (recognition, responsibility, advancement) in engineering teams.",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L4",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q162",
        "text": "Explain Vroom's Expectancy Theory of motivation: Valence, Instrumentality, and Expectancy with mathematical relationship.",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q163",
        "text": "Discuss the Oldham-Hackman Job Characteristics Model: Skill variety, Task identity, Task significance, Autonomy, and Feedback.",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": True,
        "past_years_appeared": [2025]
    },
    {
        "id": "SPM-Q164",
        "text": "Explain the Chief Programmer Team organization proposed by Baker and Mills. Describe the roles of Chief Programmer, Backup, and Program Librarian.",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q165",
        "text": "Contrast Weinberg's Egoless (Democratic) programming team structure with Baker's Chief Programmer structure on communication paths and error finding.",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L4",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q166",
        "text": "Explain Matrix organization structure versus functional team structure in multi-project IT consulting organizations.",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L4",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q167",
        "text": "What is groupthink in software decision making? What techniques do project managers use to prevent groupthink?",
        "module_no": 5,
        "marks": 6,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q168",
        "text": "What is To-Complete Performance Index (TCPI)? How does it evaluate the feasibility of achieving original target budget?",
        "module_no": 5,
        "marks": 2,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q169",
        "text": "Design a comprehensive human resource management and agile team collaboration governance plan for a 50-engineer globally distributed software team.",
        "module_no": 5,
        "marks": 16,
        "co": "CO5",
        "bloom": "L6",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q170",
        "text": "Discuss the major challenges in managing distributed and virtual software development teams across different time zones.",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q171",
        "text": "A fintech startup plans an AI-powered payment reconciliation engine. Present a strategic and economic feasibility study comparing internal development against purchasing an enterprise COTS component.",
        "module_no": 1,
        "marks": 16,
        "co": "CO1",
        "bloom": "L5",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q172",
        "text": "What is the hurdle rate in discounted cash flow evaluation? How does it influence project go/no-go decisions?",
        "module_no": 1,
        "marks": 2,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q173",
        "text": "Explain the significance of product quality requirements in Step 3 of Step Wise project planning.",
        "module_no": 1,
        "marks": 6,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q174",
        "text": "Define intangible benefits in cost-benefit analysis. Give three examples of intangible benefits in healthcare hospital management software.",
        "module_no": 1,
        "marks": 6,
        "co": "CO1",
        "bloom": "L2",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q175",
        "text": "Describe the critical role of user feedback loops in evolutionary prototyping versus throwaway prototyping.",
        "module_no": 2,
        "marks": 6,
        "co": "CO2",
        "bloom": "L4",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q176",
        "text": "What is technical debt in agile software development? How should teams estimate effort required to pay down technical debt?",
        "module_no": 2,
        "marks": 6,
        "co": "CO2",
        "bloom": "L3",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q177",
        "text": "Define story points in Agile Scrum. How is velocity calculated across consecutive sprints?",
        "module_no": 2,
        "marks": 2,
        "co": "CO2",
        "bloom": "L1",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q178",
        "text": "Evaluate the strengths and limitations of planning poker as a consensus-based effort estimation technique in Scrum teams.",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L5",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q179",
        "text": "In COCOMO II, explain the distinction between product attributes (RELY, DATA, CPLX, DOCU) and platform attributes (TIME, STOR, PVOL).",
        "module_no": 2,
        "marks": 8,
        "co": "CO2",
        "bloom": "L4",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q180",
        "text": "What is an epics and user story hierarchy in agile backlogs? How does backlog grooming affect sprint estimation?",
        "module_no": 2,
        "marks": 6,
        "co": "CO2",
        "bloom": "L2",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q181",
        "text": "Explain the concept of critical path sensitivity and merge point bias in complex activity networks.",
        "module_no": 3,
        "marks": 8,
        "co": "CO3",
        "bloom": "L4",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q182",
        "text": "What is reverse scheduling (backward scheduling)? When is reverse scheduling mandated by external contract deadlines?",
        "module_no": 3,
        "marks": 2,
        "co": "CO3",
        "bloom": "L2",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q183",
        "text": "Explain how resource-driven activity durations differ from fixed-effort activity durations in CPM models.",
        "module_no": 3,
        "marks": 6,
        "co": "CO3",
        "bloom": "L4",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q184",
        "text": "Discuss the risks of fast-tracking project activities where downstream design begins prior to requirements freeze.",
        "module_no": 3,
        "marks": 8,
        "co": "CO3",
        "bloom": "L5",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q185",
        "text": "What is rolling wave planning in large-scale multi-year engineering projects?",
        "module_no": 3,
        "marks": 2,
        "co": "CO3",
        "bloom": "L1",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q186",
        "text": "Explain the difference between business risk and technical risk with respect to project termination criteria.",
        "module_no": 4,
        "marks": 6,
        "co": "CO4",
        "bloom": "L4",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q187",
        "text": "Describe the HAZOP (Hazard and Operability study) methodology when applied to mission-critical healthcare software.",
        "module_no": 4,
        "marks": 8,
        "co": "CO4",
        "bloom": "L3",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q188",
        "text": "What is a risk trigger / risk indicator? Give two early warning indicators of impending team burnout.",
        "module_no": 4,
        "marks": 2,
        "co": "CO4",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q189",
        "text": "Discuss how feeding buffers protect the critical chain from schedule delays originating in non-critical feeding chains.",
        "module_no": 4,
        "marks": 8,
        "co": "CO4",
        "bloom": "L3",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q190",
        "text": "Explain risk contagion and systemic risk propagation across multi-tier software supply chains.",
        "module_no": 4,
        "marks": 6,
        "co": "CO4",
        "bloom": "L4",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q191",
        "text": "Define cumulative variance in EVM and explain why a project with CPI > 1.0 can still risk catastrophic failure.",
        "module_no": 5,
        "marks": 6,
        "co": "CO5",
        "bloom": "L4",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q192",
        "text": "What is a work authorization system? How does it prevent unauthorized activities from depleting project budgets?",
        "module_no": 5,
        "marks": 2,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q193",
        "text": "Discuss McGregor's Theory X and Theory Y management assumptions and their effect on programmer autonomy.",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q194",
        "text": "Explain McClelland's trichotomy of needs: Need for Achievement, Need for Affiliation, and Need for Power in engineering leads.",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q195",
        "text": "Develop an Earned Schedule (ES) extension to traditional EVM to address schedule indicator anomalies near project completion.",
        "module_no": 5,
        "marks": 10,
        "co": "CO5",
        "bloom": "L5",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q196",
        "text": "Explain how psychological safety within an agile squad improves defect discovery rates and post-mortem learning.",
        "module_no": 5,
        "marks": 6,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_SHARMA",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q197",
        "text": "What is a project baseline? Under what contractual circumstances is re-baselining legally permitted?",
        "module_no": 5,
        "marks": 2,
        "co": "CO5",
        "bloom": "L1",
        "setter_id": "SETTER_KULKARNI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q198",
        "text": "Discuss the five conflict resolution modes defined by Thomas-Kilmann: Competing, Collaborating, Compromising, Avoiding, and Accommodating.",
        "module_no": 5,
        "marks": 8,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_DESHMUKH",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q199",
        "text": "Describe the post-project review (project post-mortem) process. What key questions must be documented for organizational learning?",
        "module_no": 5,
        "marks": 6,
        "co": "CO5",
        "bloom": "L2",
        "setter_id": "SETTER_PATIL",
        "in_past_5_years": False,
        "past_years_appeared": []
    },
    {
        "id": "SPM-Q200",
        "text": "Formulate an integrated earned value governance and automated variance escalation framework for a multi-million-dollar defense avionics project.",
        "module_no": 5,
        "marks": 16,
        "co": "CO5",
        "bloom": "L6",
        "setter_id": "SETTER_JOSHI",
        "in_past_5_years": False,
        "past_years_appeared": []
    },

]
