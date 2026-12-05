import re
from typing import Dict, List, Optional
from spellchecker import SpellChecker
from app.nlp.bloom_classifier import bloom_classifier

class QualityGate:
    """
    Quality Gate Service.
    1. Language / Spelling sanity: Statistical NLP spellchecker (pyspellchecker) + domain syllabus vocabulary.
    2. Syllabus validation: Validates topic membership against the active course syllabus.
    3. Bloom & Course Outcome (CO) verification.
    """

    _SPELLCHECKER: Optional[SpellChecker] = None

    @classmethod
    def _get_spellchecker(cls) -> SpellChecker:
        if cls._SPELLCHECKER is not None:
            return cls._SPELLCHECKER

        spell = SpellChecker(language="en")
        # Load domain-specific technical terms from active syllabus so valid CS/SPM terms are recognized
        domain_terms = {
            "cocomo", "wbs", "cpm", "pert", "fpa", "npv", "irr", "eva", "cpi", "spi",
            "rrl", "sdlc", "vtu", "albrecht", "boehm", "oldham", "hackman", "maslow",
            "herzberg", "scrum", "agile", "kanban", "devops", "usn", "coe"
        }
        try:
            from app.db.seed_data import SPM_SYLLABUS
            for mod in SPM_SYLLABUS:
                for kw in mod.get("keywords", []):
                    domain_terms.update(re.findall(r'\b[a-z]{2,}\b', kw.lower()))
        except Exception:
            pass
        spell.word_frequency.load_words(domain_terms)
        cls._SPELLCHECKER = spell
        return spell

    @classmethod
    def check_spelling_and_grammar(cls, text: str) -> Dict:
        spell = cls._get_spellchecker()
        # Extract alphabetic words (skip single-letter tokens and all-caps acronyms like WBS/NPV)
        raw_tokens = re.findall(r'\b[a-zA-Z]+\b', text)
        candidate_tokens = [
            t.lower() for t in raw_tokens
            if len(t) >= 2 and not (t.isupper() and len(t) >= 2)
        ]

        misspelled = spell.unknown(candidate_tokens)
        found_typos = []
        seen = set()
        for t in candidate_tokens:
            if t in misspelled and t not in seen:
                seen.add(t)
                suggestion = spell.correction(t)
                if suggestion and suggestion != t:
                    found_typos.append({"typo": t, "suggestion": suggestion})
                else:
                    found_typos.append({"typo": t, "suggestion": t})

        warnings = []
        if len(text.strip()) < 15:
            warnings.append("Question statement is too short (< 15 characters).")
        if not text.strip().endswith(('?', '.')):
            warnings.append("Question should end with a question mark (?) or period (.).")
        if re.search(r'[\?!]{2,}', text):
            warnings.append("Excessive repeated punctuation found.")
        if re.search(r'\b(\w+)\s+\1\b', text, re.IGNORECASE):
            warnings.append("Repeated consecutive word detected.")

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

    MODULE_PO_MAP = {
        1: ["PO1", "PO2", "PO11"],
        2: ["PO1", "PO2", "PO3", "PO11"],
        3: ["PO2", "PO3", "PO5", "PO11"],
        4: ["PO2", "PO4", "PO11", "PO12"],
        5: ["PO6", "PO9", "PO10", "PO11"],
    }

    @classmethod
    def run_full_quality_check(
        cls,
        text: str,
        module_no: int,
        syllabus_modules: List[Dict],
        co: Optional[str] = None,
        po_tags: Optional[List[str]] = None,
    ) -> Dict:
        spell_check = cls.check_spelling_and_grammar(text)
        syllabus_check = cls.validate_syllabus_match(text, syllabus_modules, target_module=module_no)
        bloom_info = bloom_classifier.classify(text)

        # Default CO based on module (In VTU SPM: Module 1 -> CO1, Module 2 -> CO2, etc.)
        suggested_co = co or f"CO{module_no}"
        suggested_pos = po_tags if po_tags else cls.MODULE_PO_MAP.get(module_no, ["PO1", "PO11"])

        overall_passed = spell_check["passed"] and syllabus_check["in_syllabus"] and syllabus_check["is_target_consistent"]

        return {
            "passed": overall_passed,
            "spelling": spell_check,
            "syllabus": syllabus_check,
            "bloom": bloom_info,
            "suggested_co": suggested_co,
            "suggested_pos": suggested_pos,
            "recommendation": "APPROVED" if overall_passed else "REVISION_REQUIRED"
        }

quality_gate = QualityGate()
