import re
from typing import Dict, List, Optional
from app.nlp.bloom_classifier import bloom_classifier

class QualityGate:
    """
    Quality Gate Service.
    1. Language / Spelling sanity: Detects repeated punctuation, typos, malformed sentences, length violations.
    2. Syllabus validation: Validates topic membership against the active course syllabus.
    3. Bloom & Course Outcome (CO) verification.
    """

    COMMON_TYPOS = {
        "projectt": "project",
        "managment": "management",
        "softare": "software",
        "schedul": "schedule",
        "estimmate": "estimate",
        "analysys": "analysis",
        "agilee": "agile",
        "architechture": "architecture",
        "requirment": "requirement",
        "requirments": "requirements",
        "charactaristics": "characteristics",
        "feattures": "features"
    }

    @classmethod
    def check_spelling_and_grammar(cls, text: str) -> Dict:
        tokens = re.findall(r'\b[a-zA-Z]+\b', text.lower())
        found_typos = []
        for t in tokens:
            if t in cls.COMMON_TYPOS:
                found_typos.append({"typo": t, "suggestion": cls.COMMON_TYPOS[t]})

        warnings = []
        if len(text.strip()) < 15:
            warnings.append("Question statement is too short (< 15 characters).")
        if not text.strip().endswith(('?', '.')):
            warnings.append("Question should end with a question mark (?) or period (.).")
        if re.search(r'[\?!]{2,}', text):
            warnings.append("Excessive repeated punctuation found.")

        is_valid = len(found_typos) == 0 and len(warnings) == 0

        return {
            "passed": is_valid,
            "typos": found_typos,
            "warnings": warnings,
            "clean_text": cls.auto_correct(text, found_typos)
        }

    @classmethod
    def auto_correct(cls, text: str, typos: List[Dict]) -> str:
        corrected = text
        for item in typos:
            pattern = re.compile(re.escape(item["typo"]), re.IGNORECASE)
            corrected = pattern.sub(item["suggestion"], corrected)
        return corrected

    @classmethod
    def validate_syllabus_match(cls, text: str, syllabus_modules: List[Dict], target_module: Optional[int] = None) -> Dict:
        """
        Verifies if question aligns with module topics and doesn't suffer from syllabus drift.
        """
        text_lower = text.lower()
        matched_modules = []

        for mod in syllabus_modules:
            mod_num = mod["module_no"]
            mod_keywords = mod.get("keywords", [])
            matches = [kw for kw in mod_keywords if kw.lower() in text_lower]
            if matches:
                matched_modules.append({
                    "module_no": mod_num,
                    "title": mod["title"],
                    "matched_keywords": matches,
                    "match_score": len(matches)
                })

        matched_modules.sort(key=lambda x: x["match_score"], reverse=True)

        if not matched_modules:
            return {
                "in_syllabus": False,
                "suggested_module": None,
                "reason": "No relevant course syllabus keywords detected. Possible syllabus drift or off-topic question."
            }

        top_match = matched_modules[0]
        is_consistent = (target_module is None) or (target_module == top_match["module_no"])

        return {
            "in_syllabus": True,
            "matched_module": top_match["module_no"],
            "is_target_consistent": is_consistent,
            "matched_keywords": top_match["matched_keywords"],
            "all_matches": matched_modules
        }

    @classmethod
    def run_full_quality_check(cls, text: str, module_no: int, syllabus_modules: List[Dict]) -> Dict:
        spell_check = cls.check_spelling_and_grammar(text)
        syllabus_check = cls.validate_syllabus_match(text, syllabus_modules, target_module=module_no)
        bloom_info = bloom_classifier.classify(text)

        # Default CO based on module (In VTU SPM: Module 1 -> CO1, Module 2 -> CO2, etc.)
        suggested_co = f"CO{module_no}"

        overall_passed = spell_check["passed"] and syllabus_check["in_syllabus"] and syllabus_check["is_target_consistent"]

        return {
            "passed": overall_passed,
            "spelling": spell_check,
            "syllabus": syllabus_check,
            "bloom": bloom_info,
            "suggested_co": suggested_co,
            "recommendation": "APPROVED" if overall_passed else "REVISION_REQUIRED"
        }

quality_gate = QualityGate()
