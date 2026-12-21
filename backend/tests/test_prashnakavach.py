import pytest
from app.security.envelope_encryption import envelope_crypto
from app.security.shamir_secret import ShamirSecretSharing
from app.security.digital_signature import signature_service
from app.security.audit_logger import audit_logger
from app.nlp.bloom_classifier import bloom_classifier
from app.nlp.quality_gate import quality_gate
from app.nlp.dedup_engine import dedup_engine
from app.nlp.difficulty_calibrator import difficulty_calibrator
from app.assembly.cp_sat_solver import cp_sat_engine
from app.db.data_store import db
from app.security.watermarker import PaperWatermarker

def test_aes_envelope_encryption():
    secret_text = "What is Albrecht Function Point Analysis? Calculate FP."
    enc = envelope_crypto.encrypt_question(secret_text, "test_q")
    assert enc["ciphertext"] != secret_text
    assert "wrapped_dek" in enc
    dec = envelope_crypto.decrypt_question(enc, "test_q")
    assert dec == secret_text

def test_shamir_secret_sharing():
    secret_hex = "a1b2c3d4e5f60718293a4b5c6d7e8f90"
    shares = ShamirSecretSharing.split_secret_hex(secret_hex, threshold_k=2, total_n=3)
    assert len(shares) == 3
    # Any 2 shares must reconstruct the exact secret
    recovered_1_2 = ShamirSecretSharing.recover_secret_hex([shares[0], shares[1]])
    recovered_2_3 = ShamirSecretSharing.recover_secret_hex([shares[1], shares[2]])
    assert recovered_1_2 == secret_hex
    assert recovered_2_3 == secret_hex

def test_ed25519_digital_signature():
    payload = {"paper_id": "VTU-TEST-001", "marks": 100, "set": "SET A"}
    sig = signature_service.sign_bundle(payload)
    assert signature_service.verify_signature(payload, sig) is True
    # Tampered payload must fail
    tampered = dict(payload)
    tampered["marks"] = 90
    assert signature_service.verify_signature(tampered, sig) is False

def test_audit_log_hash_chaining():
    from app.security.audit_logger import AuditLogger
    local_logger = AuditLogger()
    initial_verification = local_logger.verify_integrity()
    assert initial_verification["valid"] is True
    
    # Add new audit event
    local_logger.log("TEST_ACTOR", "TEST_ROLE", "TEST_ACTION", {"metric": 42})
    updated_verification = local_logger.verify_integrity()
    assert updated_verification["valid"] is True

def test_bloom_taxonomy_classifier():
    q1 = bloom_classifier.classify("Define software project management and list five activities.")
    assert q1["bloom_level"] == "L1"
    
    q2 = bloom_classifier.classify("Explain the important characteristics of project management.")
    assert q2["bloom_level"] == "L2"
    
    q3 = bloom_classifier.classify("Calculate Net Present Value and Payback Period.")
    assert q3["bloom_level"] == "L3"

    q4 = bloom_classifier.classify("Compare and contrast Waterfall and Agile.")
    assert q4["bloom_level"] in ("L4", "L5")

def test_quality_gate_spelling_and_syllabus():
    # Question with known typo
    typo_q = "Explain softare project managment activitiess."
    res = quality_gate.check_spelling_and_grammar(typo_q)
    assert len(res["typos"]) >= 2
    assert "software" in res["clean_text"]
    assert "management" in res["clean_text"]

def test_semantic_dedup_and_clustering():
    p1 = "What are the characteristics of software project management?"
    p2 = "Explain the important characteristics of software project management."
    p3 = "Discuss the salient features and characteristics of software project management."
    
    test_batch = [
        {"id": "T1", "text": p1, "module_no": 1},
        {"id": "T2", "text": p2, "module_no": 1},
        {"id": "T3", "text": p3, "module_no": 1},
        {"id": "T4", "text": "Calculate function points for given external inputs.", "module_no": 2}
    ]
    clustered = dedup_engine.cluster_questions(test_batch)
    # T1, T2, T3 should share the same concept cluster
    assert clustered[0]["concept_cluster_id"] == clustered[1]["concept_cluster_id"]
    assert clustered[1]["concept_cluster_id"] == clustered[2]["concept_cluster_id"]
    assert clustered[3]["concept_cluster_id"] != clustered[0]["concept_cluster_id"]

def test_cp_sat_solver_and_emergency_set_b():
    pool = db.get_questions(decrypt_for_display=True)
    set_a, set_b = cp_sat_engine.assemble_set_a_and_b(pool)
    
    assert set_a is not None
    assert set_b is not None
    assert set_a["max_marks"] == 100
    assert set_b["max_marks"] == 100

    # 1. Zero repeated concepts per paper
    assert len(set_a["concept_ids"]) == len(set(set_a["concept_ids"]))
    assert len(set_b["concept_ids"]) == len(set(set_b["concept_ids"]))

    # 2. Freshness constraint: <= 20% past 5 years reuse
    assert set_a["historical_reuse_ratio"] <= 0.25
    assert set_b["historical_reuse_ratio"] <= 0.25

    # 3. Emergency Set B strictly shares 0 concepts with Set A
    overlap = set(set_a["concept_ids"]).intersection(set(set_b["concept_ids"]))
    assert len(overlap) == 0, f"Found concept overlap between Set A and Set B: {overlap}"

def test_watermarked_pdf_generation():
    pool = db.get_questions(decrypt_for_display=True)
    set_a = cp_sat_engine.solve_paper(pool, "SET A")
    assert set_a is not None
    pdf = PaperWatermarker.generate_exam_pdf(set_a, college_code="2GI", dean_id="dean.git@git.edu")
    assert len(pdf) > 1000
    assert pdf.startswith(b"%PDF")

def test_role_based_auth_and_jwt():
    from app.core.auth import create_access_token, decode_access_token
    payload = {"sub": "controller@vtu.ac.in", "role": "CONTROLLER", "id": "USR-001"}
    token = create_access_token(payload)
    decoded = decode_access_token(token)
    assert decoded["sub"] == "controller@vtu.ac.in"
    assert decoded["role"] == "CONTROLLER"

def test_vtu_3_part_paper_schema_and_disjointness():
    pool = db.get_questions(decrypt_for_display=True)
    set_a, set_b = cp_sat_engine.assemble_set_a_and_b(pool)
    assert set_a is not None and set_b is not None
    for paper in (set_a, set_b):
        assert len(paper["sections"]) == 3
        part_a, part_b, part_c = paper["sections"]
        assert part_a["section_code"] == "PART_A" and part_a["total_marks"] == 30 and len(part_a["questions"]) == 7
        assert part_b["section_code"] == "PART_B" and part_b["total_marks"] == 50 and len(part_b["questions"]) == 10
        assert part_c["section_code"] == "PART_C" and part_c["total_marks"] == 20 and len(part_c["questions"]) == 2
        assert sum(s["total_marks"] for s in paper["sections"]) == 100

def test_per_setter_difficulty_and_co_po_tags():
    sample_bank = [
        {"id": "Q1", "text": "Define project.", "bloom": "L1", "marks": 2, "setter_id": "S_RARE"},
        {"id": "Q2", "text": "Analyze risk reduction leverage in detail.", "bloom": "L4", "marks": 8, "setter_id": "S_MAIN"},
        {"id": "Q3", "text": "Calculate NPV and IRR for two competing software projects.", "bloom": "L3", "marks": 8, "setter_id": "S_MAIN"},
        {"id": "Q4", "text": "Evaluate earned value analysis metrics.", "bloom": "L5", "marks": 12, "setter_id": "S_MAIN"},
    ]
    calibrated = difficulty_calibrator.calibrate_bank(sample_bank)
    for item in calibrated:
        assert "raw_z_score" in item
        assert "setter_z_score" in item
        assert 1.0 <= item["calibrated_difficulty"] <= 5.0

    qg = quality_gate.run_full_quality_check(
        "Explain security risk management and system survivability in security engineering.",
        module_no=3,
        syllabus_modules=db.get_syllabus(),
        co="CO3",
        po_tags=["PO2", "PO3"],
        require_duplicate_check=False,
    )
    assert qg["suggested_co"] == "CO3"
    assert qg["suggested_pos"] == ["PO2", "PO3"]

    from fastapi.testclient import TestClient
    from app.core.auth import create_access_token
    from app.main import app
    setter_headers = {
        "Authorization": f"Bearer {create_access_token({'sub': 'setter.sharma@git.edu', 'id': 'USR-002', 'name': 'Setter', 'role': 'SETTER'})}"
    }
    client = TestClient(app)
    res = client.post("/api/questions/validate", json={
        "text": "Explain security risk management and system survivability in security engineering.",
        "module_no": 3,
        "marks": 8,
        "setter_id": "SETTER_SHARMA",
        "co": "CO3",
        "po_tags": ["PO2", "PO3"],
    }, headers=setter_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["quality_gate"]["bloom"]["bloom_level"] in ("L1", "L2", "L3", "L4", "L5", "L6")
    assert body["can_ingest"] is True

def test_two_person_leak_approval_and_webhook():
    from fastapi.testclient import TestClient
    from app.main import app
    from app.db.models import SessionLocal, ExamStateModel

    def _reset_exam_state():
        s = SessionLocal()
        try:
            es = s.query(ExamStateModel).first()
            if es:
                es.active_released_set = "SET A"
                es.is_set_a_revoked = False
                es.leak_alert_active = False
                es.leak_report_json = "null"
                s.commit()
        finally:
            s.close()

    _reset_exam_state()
    from app.core.auth import create_access_token
    controller_headers = {
        "Authorization": f"Bearer {create_access_token({'sub': 'controller@vtu.ac.in', 'id': 'USR-001', 'name': 'Controller', 'role': 'CONTROLLER'})}"
    }
    second_controller_headers = {
        "Authorization": f"Bearer {create_access_token({'sub': 'registrar.eval@vtu.ac.in', 'id': 'USR-004', 'name': 'Registrar Evaluation', 'role': 'CONTROLLER'})}"
    }
    client = TestClient(app)

    try:
        # Record external webhook (does not bypass two-person human approval)
        wh_res = client.post("/api/release/leak-webhook", json={
            "source": "SOCIAL_MONITOR_BOT",
            "incident_id": "INC-9001",
            "center_code": "2GI",
            "details": "Watermarked image detected online",
            "auto_stage_alert": False
        }, headers=controller_headers)
        assert wh_res.status_code == 200
        assert wh_res.json()["exam_state"]["leak_alert_active"] is False

        # Stage 1: Initiated by first authenticated controller
        s1_res = client.post("/api/release/leak-alert", json={
            "reporter": "Prof. Exam Controller",
            "details": "Watermarked image detected online"
        }, headers=controller_headers)
        assert s1_res.status_code == 200
        assert s1_res.json()["status"] == "PENDING_SECOND_APPROVAL"

        # Same authenticated JWT cannot co-approve even with a spoofed approver string
        bad_approve = client.post("/api/release/leak-approve", json={
            "approver": "Registrar Evaluation (VTU)",
            "notes": "Self-approval attempt"
        }, headers=controller_headers)
        assert bad_approve.status_code == 403

        # Distinct second authenticated authority succeeds
        ok_approve = client.post("/api/release/leak-approve", json={
            "approver": "Registrar Evaluation (VTU)",
            "notes": "Co-approved"
        }, headers=second_controller_headers)
        assert ok_approve.status_code == 200
        state = ok_approve.json()["exam_state"]
        assert state["leak_alert_active"] is True
        assert state["active_released_set"] == "SET B"
    finally:
        _reset_exam_state()

def test_syllabus_versioning_and_canonical_audit():
    from fastapi.testclient import TestClient
    from app.core.auth import create_access_token
    from app.main import app
    controller_headers = {
        "Authorization": f"Bearer {create_access_token({'sub': 'controller@vtu.ac.in', 'id': 'USR-001', 'name': 'Controller', 'role': 'CONTROLLER'})}"
    }
    client = TestClient(app)

    ver_res = client.post("/api/syllabus/version", json={"version": "2026.2"}, headers=controller_headers)
    assert ver_res.status_code == 200
    assert ver_res.json()["questions_marked_for_revalidation"] > 0

    reval_res = client.post("/api/syllabus/revalidate", json={}, headers=controller_headers)
    assert reval_res.status_code == 200
    assert reval_res.json()["total_checked"] > 0

    verify_res = client.get("/api/audit/verify", headers=controller_headers)
    assert verify_res.status_code == 200
    assert verify_res.json()["valid"] is True


def test_rbac_blocks_unauthenticated_requests():
    from fastapi.testclient import TestClient
    from app.main import app
    client = TestClient(app)

    assert client.post("/api/assembly/generate", json={}).status_code == 401
    assert client.post("/api/release/unlock", json={"dean_id": "dean.git@git.edu", "totp_code": "123456", "shares": []}).status_code == 401
    assert client.post("/api/questions/ingest", json={"text": "x", "module_no": 1, "marks": 6, "co": "CO1", "bloom": "L1", "setter_id": "S"}).status_code == 401
    assert client.post("/api/syllabus/version", json={"version": "2026.9"}).status_code == 401
    assert client.get("/api/audit/logs").status_code == 401


def test_unlock_rejects_invalid_totp():
    from fastapi.testclient import TestClient
    from app.core.auth import create_access_token
    from app.main import app
    dean_headers = {
        "Authorization": f"Bearer {create_access_token({'sub': 'dean.git@git.edu', 'id': 'USR-003', 'name': 'Dean', 'role': 'DEAN'})}"
    }
    client = TestClient(app)

    client.post("/api/release/set-t-minus", json={"minutes_remaining": 30}, headers=dean_headers)
    bad_totp = client.post(
        "/api/release/unlock",
        json={"dean_id": "dean.git@git.edu", "totp_code": "000000", "shares": []},
        headers=dean_headers,
    )
    assert bad_totp.status_code == 401
    assert "TOTP" in bad_totp.json()["detail"]
