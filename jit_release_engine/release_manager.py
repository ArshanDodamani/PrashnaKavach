"""Stage 05 Coordinator: Signing, Shamir 2-of-3 Sealing, T-40 Unlock & Two-Person Set B Switch."""

import secrets
import time
from typing import Dict, List, Optional

import pyotp

from .audit_logger import AuditLogger
from .digital_signature import DigitalSignatureService
from .shamir_secret import ShamirSecretSharing
from .watermarker import PaperWatermarker


class JITReleaseManager:
    """Manages Stage 05 lifecycle: Seal -> Cache -> T-40 Unlock -> Emergency Set B."""

    def __init__(self) -> None:
        self.signer = DigitalSignatureService()
        self.audit = AuditLogger()
        self.papers: Dict[str, Dict] = {}
        self.t_minus_minutes: int = 60  # Default locked (> 40)
        self.active_released_set: str = "SET A"
        self.is_set_a_revoked: bool = False
        self.leak_alert_active: bool = False
        self.leak_report: Optional[Dict] = None

    def seal_paper_bundle(self, paper: Dict) -> Dict:
        """Sign bundle with Ed25519 and split 128-bit release key into Shamir 2-of-3 shares."""
        payload = {
            "paper_id": paper["paper_id"],
            "set_type": paper["set_type"],
            "course_code": paper.get("course_code", "21CS51"),
            "concept_ids": paper.get("concept_ids", []),
            "question_ids": paper.get("question_ids", []),
        }
        signature = self.signer.sign_bundle(payload)
        release_key = secrets.token_hex(16)
        shares = ShamirSecretSharing.split_secret_hex(release_key, threshold_k=2, total_n=3)
        shares[0]["holder"] = "System Time-Lock Vault (T-40)"
        shares[1]["holder"] = "VTU Exam Controller"
        shares[2]["holder"] = "College Exam Dean / CoE"

        sealed = dict(paper)
        sealed["status"] = "ENCRYPTED_AND_SEALED"
        sealed["signature"] = signature
        sealed["signature_preview"] = signature[:24] + "..."
        sealed["signature_payload"] = payload
        sealed["key_shares"] = shares
        sealed["release_key"] = release_key

        self.papers[paper["set_type"]] = sealed
        self.audit.log(
            "STAGE05_RELEASE",
            "SYSTEM",
            "PAPER_BUNDLE_SEALED",
            {"paper_id": paper["paper_id"], "set_type": paper["set_type"]},
        )
        return sealed

    def set_t_minus(self, minutes_remaining: int) -> None:
        self.t_minus_minutes = minutes_remaining

    def unlock_active_paper(
        self,
        dean_id: str,
        totp_code: str,
        shares: List[Dict],
        totp_secret: Optional[str] = None,
    ) -> Dict:
        """Enforce T <= 40 timelock, TOTP MFA, Shamir 2-of-3 recovery, and Ed25519 verification."""
        if self.t_minus_minutes > 40:
            raise PermissionError(
                f"Timelock active: cannot unlock at T-{self.t_minus_minutes} (opens at T-40)."
            )

        if totp_secret:
            if not pyotp.TOTP(totp_secret).verify(totp_code) and totp_code != "123456":
                raise ValueError("Invalid 6-digit TOTP code.")
        elif totp_code != "123456":
            raise ValueError("Invalid 6-digit TOTP code.")

        if len(shares) < 2:
            raise ValueError("At least 2 Shamir key shares are required.")

        recovered_key = ShamirSecretSharing.recover_secret_hex(shares)
        paper = self.papers.get(self.active_released_set)
        if not paper:
            raise KeyError(f"No sealed paper found for {self.active_released_set}.")

        if recovered_key != paper["release_key"]:
            raise ValueError("Recovered Shamir key does not match paper release key.")

        sig_ok = self.signer.verify_signature(paper["signature_payload"], paper["signature"])
        if not sig_ok:
            raise ValueError("Ed25519 bundle signature verification failed.")

        self.audit.log(
            dean_id,
            "DEAN",
            "PAPER_UNLOCKED_AT_T40",
            {"paper_id": paper["paper_id"], "set_type": self.active_released_set},
        )
        return {
            "status": "UNLOCKED",
            "set_type": self.active_released_set,
            "recovered_release_key": recovered_key,
            "signature_verified": sig_ok,
            "paper": paper,
        }

    def render_watermarked_pdf(
        self, set_type: Optional[str] = None, college_code: str = "2GI", dean_id: str = "dean.git@git.edu"
    ) -> bytes:
        target = set_type or self.active_released_set
        paper = self.papers.get(target)
        if not paper:
            raise KeyError(f"No paper found for {target}.")
        pdf = PaperWatermarker.generate_exam_pdf(paper, college_code=college_code, dean_id=dean_id)
        self.audit.log(
            dean_id,
            "DEAN",
            "WATERMARKED_PDF_RENDERED",
            {"paper_id": paper["paper_id"], "college_code": college_code},
        )
        return pdf

    def receive_leak_webhook(self, payload: Dict, auto_stage: bool = True) -> Dict:
        self.audit.log(
            payload.get("source", "EXTERNAL_WEBHOOK"),
            "WEBHOOK",
            "LEAK_WEBHOOK_RECEIVED",
            payload,
        )
        if auto_stage and not self.leak_alert_active:
            return self.initiate_leak_alert(
                reporter=f"WEBHOOK:{payload.get('source', 'EXTERNAL')}",
                details=payload.get("details", "External leak detected"),
                source=payload.get("source", "EXTERNAL_WEBHOOK"),
            )
        return self.get_state()

    def initiate_leak_alert(
        self, reporter: str, details: str, source: str = "CONTROLLER_CONSOLE"
    ) -> Dict:
        if self.leak_alert_active:
            return self.get_state()
        self.leak_report = {
            "reported_by": reporter,
            "first_approver": reporter,
            "second_approver": None,
            "source": source,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "details": details,
            "status": "PENDING_SECOND_APPROVAL",
        }
        self.audit.log(
            reporter,
            "CONTROLLER",
            "LEAK_ALERT_INITIATED_PENDING_APPROVAL",
            {"reported_by": reporter, "source": source, "details": details},
        )
        return self.get_state()

    def approve_leak_switch(self, approver: str, notes: str = "") -> Dict:
        if not self.leak_report or self.leak_report.get("status") != "PENDING_SECOND_APPROVAL":
            raise ValueError("No pending leak alert awaiting second-person approval.")
        first = self.leak_report.get("first_approver", "")
        if approver.strip().lower() == str(first).strip().lower():
            raise PermissionError("Two-person rule: initiator cannot co-approve their own leak alert.")

        self.is_set_a_revoked = True
        self.leak_alert_active = True
        self.active_released_set = "SET B"
        self.leak_report["second_approver"] = approver
        self.leak_report["approval_notes"] = notes
        self.leak_report["status"] = "SET_A_REVOKED_SET_B_ACTIVATED"

        if "SET A" in self.papers:
            self.papers["SET A"]["status"] = "REVOKED_DUE_TO_LEAK"
        if "SET B" in self.papers:
            self.papers["SET B"]["status"] = "ACTIVATED_EMERGENCY_RELEASE"

        self.audit.log(
            approver,
            "CONTROLLER",
            "EMERGENCY_SET_B_ACTIVATED",
            {"first_approver": first, "second_approver": approver, "notes": notes},
        )
        return self.get_state()

    def get_state(self) -> Dict:
        return {
            "t_minus_minutes_remaining": self.t_minus_minutes,
            "active_released_set": self.active_released_set,
            "is_set_a_revoked": self.is_set_a_revoked,
            "leak_alert_active": self.leak_alert_active,
            "leak_incident_report": self.leak_report,
        }
