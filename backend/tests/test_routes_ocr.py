"""Isolated unit/integration tests for backend OCR proxy and confirm routes."""

from unittest.mock import MagicMock, patch

import httpx
from fastapi.testclient import TestClient

from app.core.auth import create_access_token
from app.main import app

client = TestClient(app)


def _auth_header(role: str) -> dict[str, str]:
    token = create_access_token(
        {
            "sub": f"{role.lower()}@vtu.ac.in",
            "id": f"USR-{role}",
            "name": f"Test {role}",
            "role": role,
        }
    )
    return {"Authorization": f"Bearer {token}"}


def test_ocr_endpoints_require_auth():
    assert client.get("/api/questions/ocr/health").status_code == 401
    assert (
        client.post(
            "/api/questions/ocr/extract",
            files={"file": ("scan.png", b"\x89PNG\r\n\x1a\n...", "image/png")},
        ).status_code
        == 401
    )
    assert client.post("/api/questions/ocr/confirm", json={"questions": []}).status_code == 401


def test_ocr_endpoints_reject_non_controller_roles():
    for role in ("SETTER", "DEAN"):
        headers = _auth_header(role)
        assert client.get("/api/questions/ocr/health", headers=headers).status_code == 403
        assert (
            client.post(
                "/api/questions/ocr/extract",
                files={"file": ("scan.png", b"\x89PNG\r\n\x1a\n...", "image/png")},
                headers=headers,
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/api/questions/ocr/confirm",
                json={"questions": []},
                headers=headers,
            ).status_code
            == 403
        )


def test_ocr_health_when_sidecar_offline():
    with patch("app.api.routes_ocr.httpx.get", side_effect=httpx.ConnectError("Connection refused")):
        resp = client.get("/api/questions/ocr/health", headers=_auth_header("CONTROLLER"))

    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "offline"
    assert "8090" in body["detail"]


def test_ocr_extract_returns_503_when_sidecar_offline():
    with patch("app.api.routes_ocr.httpx.post", side_effect=httpx.ConnectError("Connection refused")):
        resp = client.post(
            "/api/questions/ocr/extract",
            files={"file": ("scan.png", b"\x89PNG\r\n\x1a\n123", "image/png")},
            headers=_auth_header("CONTROLLER"),
        )

    assert resp.status_code == 503
    assert "unavailable" in resp.json()["detail"].lower()


def test_ocr_extract_forwards_secret_and_returns_preview(monkeypatch):
    monkeypatch.setenv("OCR_SERVICE_SECRET", "shared-secret-xyz")
    captured = {}

    fake_resp = MagicMock()
    fake_resp.status_code = 200
    fake_resp.json.return_value = {
        "status": "preview",
        "file_type": "png",
        "page_count": 1,
        "engine_used": "pp_structure_v3",
        "draft_questions": [
            {
                "temp_id": "draft-1",
                "text": "Explain Risk Management.",
                "module_no": 1,
                "marks": 6,
                "co": "CO1",
                "bloom": "L2",
                "setter_id": "SETTER_SHARMA",
                "needs_review": False,
                "warnings": [],
            }
        ],
    }

    def _fake_post(url, files=None, data=None, headers=None, timeout=None):
        captured["url"] = url
        captured["headers"] = headers
        captured["data"] = data
        return fake_resp

    with patch("app.api.routes_ocr.httpx.post", side_effect=_fake_post):
        resp = client.post(
            "/api/questions/ocr/extract",
            files={"file": ("scan.png", b"\x89PNG\r\n\x1a\n123", "image/png")},
            data={"default_setter_id": "SETTER_SHARMA"},
            headers=_auth_header("CONTROLLER"),
        )

    assert resp.status_code == 200
    assert captured["url"].endswith("/extract")
    assert captured["headers"] == {"X-OCR-Secret": "shared-secret-xyz"}
    assert captured["data"]["default_setter_id"] == "SETTER_SHARMA"
    assert resp.json()["draft_questions"][0]["text"] == "Explain Risk Management."


def test_ocr_confirm_saves_valid_rows_and_reports_invalid_per_row():
    saved_calls = []

    def _fake_add_question(payload):
        saved_calls.append(payload)
        return {
            "id": f"SPM-Q90{len(saved_calls)}",
            "is_duplicate_cluster": False,
            "concept_cluster_id": "CONCEPT-NEW",
            "difficulty_label": "MEDIUM",
        }

    payload = {
        "questions": [
            {
                "text": "Explain Project Management in detail.",
                "module_no": 1,
                "marks": 6,
                "co": "CO1",
                "bloom": "L2",
                "setter_id": "SETTER_SHARMA",
            },
            {
                "text": "Invalid marks row",
                "module_no": 1,
                "marks": 3,
                "co": "CO1",
                "bloom": "L2",
                "setter_id": "SETTER_SHARMA",
            },
            {
                "text": "Missing module row",
                "module_no": None,
                "marks": 10,
                "co": "CO2",
                "bloom": "L3",
                "setter_id": "SETTER_SHARMA",
            },
        ]
    }

    with patch("app.api.routes_ocr.db.add_question", side_effect=_fake_add_question):
        resp = client.post(
            "/api/questions/ocr/confirm",
            json=payload,
            headers=_auth_header("CONTROLLER"),
        )

    assert resp.status_code == 200
    body = resp.json()
    assert body["saved_count"] == 1
    assert body["failed_count"] == 2
    assert len(saved_calls) == 1
    assert body["results"][0]["status"] == "saved"
    assert body["results"][0]["question_id"] == "SPM-Q901"
    assert body["results"][1]["status"] == "failed"
    assert "marks" in body["results"][1]["error"]
    assert body["results"][2]["status"] == "failed"
    assert "module_no" in body["results"][2]["error"]
