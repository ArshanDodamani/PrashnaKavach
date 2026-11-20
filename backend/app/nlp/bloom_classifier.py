import re
from typing import Dict, Tuple

class BloomClassifier:
    """
    Bloom's Taxonomy Classifier based on Mohammed & Omar (2020) and Revised Bloom's Taxonomy.
    Categorizes engineering questions into 6 cognitive levels:
      L1: Remember (Define, list, state, recall, identify, name, mention)
      L2: Understand (Explain, describe, discuss, illustrate, summarize, distinguish)
      L3: Apply (Calculate, solve, apply, demonstrate, implement, show, construct)
      L4: Analyze (Compare, contrast, differentiate, analyze, examine, categorize)
      L5: Evaluate (Justify, evaluate, assess, criticize, prioritize, recommend, rate)
      L6: Create (Design, formulate, construct, propose, devise, plan, architect)
    """

    BLOOM_KEYWORDS = {
        "L1_Remember": [
            "define", "list", "state", "recall", "name", "who", "when", "where",
            "identify", "mention", "what is", "label", "match", "tabulate"
        ],
        "L2_Understand": [
            "explain", "describe", "discuss", "illustrate", "outline", "summarize",
            "paraphrase", "interpret", "clarify", "indicate", "give example", "review"
        ],
        "L3_Apply": [
            "calculate", "compute", "solve", "apply", "demonstrate", "implement",
            "show how", "determine", "execute", "use", "employ", "estimate"
        ],
        "L4_Analyze": [
            "compare", "contrast", "differentiate", "distinguish", "analyze",
            "examine", "break down", "categorize", "separate", "investigate", "test"
        ],
        "L5_Evaluate": [
            "justify", "evaluate", "assess", "criticize", "argue", "appraise",
            "defend", "recommend", "prioritize", "judge", "rate", "validate"
        ],
        "L6_Create": [
            "design", "formulate", "construct", "propose", "devise", "plan",
            "architect", "develop", "synthesize", "generate", "build", "compose"
        ]
    }

    BLOOM_WEIGHTS = {
        "L1_Remember": 1,
        "L2_Understand": 2,
        "L3_Apply": 3,
        "L4_Analyze": 4,
        "L5_Evaluate": 5,
        "L6_Create": 6
    }

    @classmethod
    def classify(cls, question_text: str) -> Dict:
        text_lower = question_text.lower().strip()
        scores = {level: 0.0 for level in cls.BLOOM_KEYWORDS}

        # Check action verbs at start of sentence (weighted higher)
        tokens = re.findall(r'\b[a-z]+\b', text_lower)
        first_tokens = tokens[:3] if len(tokens) >= 3 else tokens

        for level, keywords in cls.BLOOM_KEYWORDS.items():
            for kw in keywords:
                # High priority if beginning with action verb
                for ft in first_tokens:
                    if ft == kw or kw.startswith(ft):
                        scores[level] += 3.0
                # General occurrence in sentence
                if re.search(r'\b' + re.escape(kw) + r'\b', text_lower):
                    scores[level] += 1.5

        # Pick best match or fallback to L2 (Understand) for engineering descriptive questions
        sorted_levels = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        best_level, best_score = sorted_levels[0]

        if best_score == 0:
            best_level = "L2_Understand"
            confidence = 0.65
        else:
            total_score = sum(scores.values())
            confidence = round(best_score / total_score, 2) if total_score > 0 else 0.85

        level_code = best_level.split("_")[0] # e.g. L2
        level_name = best_level.split("_")[1] # e.g. Understand

        return {
            "bloom_level": level_code,
            "bloom_name": level_name,
            "confidence": confidence,
            "cognitive_rank": cls.BLOOM_WEIGHTS[best_level],
            "action_verbs_matched": [kw for kw in cls.BLOOM_KEYWORDS[best_level] if kw in text_lower]
        }

bloom_classifier = BloomClassifier()
