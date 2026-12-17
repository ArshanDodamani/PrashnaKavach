"""Wraps Stage 04 PaperAssemblyEngine and attaches Stage 05 Ed25519 + Shamir 2-of-3 sealing."""

import secrets
from typing import Dict, List, Optional, Tuple

from fair_assembly_engine.cp_sat_solver import PaperAssemblyEngine as _Stage04Engine
from jit_release_engine.digital_signature import signature_service
from jit_release_engine.shamir_secret import ShamirSecretSharing


class PaperAssemblyEngine(_Stage04Engine):
    """Combines Stage 04 CP-SAT assembly with Stage 05 cryptographic bundle sealing."""

    def _seal_bundle(self, paper: Optional[Dict]) -> Optional[Dict]:
        if not paper:
            return None
        bundle_payload = {
            "paper_id": paper["paper_id"],
            "set_type": paper["set_type"],
            "course_code": paper.get("course_code", "21CS51"),
            "concept_ids": paper.get("concept_ids", []),
            "question_ids": paper.get("question_ids", []),
            "timestamp": paper.get("created_at", ""),
        }
        signature = signature_service.sign_bundle(bundle_payload)
        release_key = secrets.token_hex(16)
        key_shares = ShamirSecretSharing.split_secret_hex(
            release_key, threshold_k=2, total_n=3
        )
        key_shares[0]["holder"] = "System Time-Lock Vault (T-40 release)"
        key_shares[1]["holder"] = "VTU Exam Controller Authority"
        key_shares[2]["holder"] = "College Exam Dean / CoE"

        paper["status"] = "ENCRYPTED_AND_SEALED"
        paper["signature"] = signature
        paper["signature_preview"] = signature[:24] + "..."
        paper["key_shares"] = key_shares
        paper["release_key"] = release_key
        return paper

    def solve_paper(
        self,
        pool: List[Dict],
        set_type: str = "SET A",
        forbidden_concept_ids: Optional[set] = None,
        random_seed: Optional[int] = None,
    ) -> Optional[Dict]:
        paper = super().solve_paper(
            pool=pool,
            set_type=set_type,
            forbidden_concept_ids=forbidden_concept_ids,
            random_seed=random_seed,
        )
        return self._seal_bundle(paper)

    def assemble_set_a_and_b(
        self, pool: List[Dict]
    ) -> Tuple[Optional[Dict], Optional[Dict]]:
        set_a, set_b = super().assemble_set_a_and_b(pool)
        return set_a, set_b


cp_sat_engine = PaperAssemblyEngine()
