"""Unit tests for Stage 05: Just-In-Time Release Engine."""

import pyotp
import pytest

from jit_release_engine.release_manager import JITReleaseManager
from jit_release_engine.shamir_secret import ShamirSecretSharing


def _sample_paper(set_type: str) -> dict:
    return {
        "paper_id": f"VTU-SPM-2026-{set_type.replace(' ', '')}-001",
        "course_title": "Software Project Management",
        "course_code": "21CS51",
        "set_type": set_type,
        "max_marks": 100,
        "concept_ids": ["C1", "C2"] if set_type == "SET A" else ["C3", "C4"],
        "question_ids": ["Q1", "Q2"] if set_type == "SET A" else ["Q3", "Q4"],
        "sections": [
            {
                "title": "PART A",
                "section_code": "PART_A",
                "instructions": "Answer all",
                "total_marks": 20,
                "questions": [
                    {"q_no": "Q1", "text": "Define SPM.", "marks": 2, "co": "CO1", "bloom": "L1"}
                ],
            }
        ],
    }


def test_shamir_2_of_3_recovery():
    secret = "a1b2c3d4e5f60718293a4b5c6d7e8f90"
    shares = ShamirSecretSharing.split_secret_hex(secret, threshold_k=2, total_n=3)
    assert ShamirSecretSharing.recover_secret_hex([shares[0], shares[1]]) == secret
    assert ShamirSecretSharing.recover_secret_hex([shares[1], shares[2]]) == secret
    assert ShamirSecretSharing.recover_secret_hex([shares[0], shares[2]]) == secret


def test_t40_timelock_enforced_and_unlock_with_ed25519_verification():
    mgr = JITReleaseManager()
    sealed_a = mgr.seal_paper_bundle(_sample_paper("SET A"))
    mgr.seal_paper_bundle(_sample_paper("SET B"))

    # T-60 must block unlock
    mgr.set_t_minus(60)
    with pytest.raises(PermissionError):
        mgr.unlock_active_paper("dean.git@git.edu", "123456", sealed_a["key_shares"][:2])

    # T-40 with valid TOTP + 2 shares succeeds
    mgr.set_t_minus(40)
    secret = pyotp.random_base32()
    code = pyotp.TOTP(secret).now()
    res = mgr.unlock_active_paper(
        "dean.git@git.edu", code, sealed_a["key_shares"][1:3], totp_secret=secret
    )
    assert res["status"] == "UNLOCKED"
    assert res["set_type"] == "SET A"
    assert res["signature_verified"] is True

    # Tampered signature fails verification
    sealed_a["signature_payload"]["course_code"] = "99XX99"
    assert mgr.signer.verify_signature(sealed_a["signature_payload"], sealed_a["signature"]) is False


def test_two_person_leak_switch_and_watermarked_pdf():
    mgr = JITReleaseManager()
    mgr.seal_paper_bundle(_sample_paper("SET A"))
    sealed_b = mgr.seal_paper_bundle(_sample_paper("SET B"))

    # Webhook stages pending alert without switching yet
    state = mgr.receive_leak_webhook(
        {"source": "SOCIAL_BOT", "incident_id": "INC-1", "details": "Image leaked"}
    )
    assert state["leak_alert_active"] is False
    assert state["active_released_set"] == "SET A"

    # Same initiator cannot co-approve
    with pytest.raises(PermissionError):
        mgr.approve_leak_switch("WEBHOOK:SOCIAL_BOT", "self approve")

    # Distinct second approver activates Set B
    state = mgr.approve_leak_switch("Registrar Evaluation", "Verified leak")
    assert state["leak_alert_active"] is True
    assert state["is_set_a_revoked"] is True
    assert state["active_released_set"] == "SET B"

    # T-38 unlock now serves Set B + watermarked PDF
    mgr.set_t_minus(38)
    unlocked = mgr.unlock_active_paper("dean.git@git.edu", "123456", sealed_b["key_shares"][:2])
    assert unlocked["set_type"] == "SET B"

    pdf = mgr.render_watermarked_pdf(college_code="2GI", dean_id="dean.git@git.edu")
    assert pdf.startswith(b"%PDF")
    assert mgr.audit.verify_integrity()["valid"] is True
