"""Offline unit & API tests for the isolated Python 3.11.x OCR sidecar."""

from __future__ import annotations

import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import cv2
from fastapi.testclient import TestClient
import numpy as np

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import ocr_service.ocr_extractor as ocr_extractor
from ocr_service.app import app
from ocr_service.ocr_extractor import (
    FileTooLargeError,
    UnsupportedFileError,
    detect_file_type,
    encode_crop_jpeg_data_uri,
    load_pages_from_bytes,
)
from ocr_service.vtu_question_parser import parse_blocks_to_draft_questions


def _make_sample_png_bytes(width: int = 400, height: int = 200) -> bytes:
    img = np.full((height, width, 3), 255, dtype=np.uint8)
    cv2.putText(img, "Q1. Explain Risk Management [10]", (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
    ok, buf = cv2.imencode(".png", img)
    assert ok
    return buf.tobytes()


class TestMagicBytesAndLimits(unittest.TestCase):
    def test_valid_magic_bytes(self):
        self.assertEqual(detect_file_type(b"%PDF-1.7\n..."), "pdf")
        self.assertEqual(detect_file_type(b"\xff\xd8\xff\xe0..."), "jpeg")
        self.assertEqual(detect_file_type(b"\x89PNG\r\n\x1a\n..."), "png")
        self.assertEqual(detect_file_type(b"RIFF\x00\x00\x00\x00WEBP..."), "webp")

    def test_fake_pdf_rejected(self):
        with self.assertRaises(UnsupportedFileError):
            detect_file_type(b"This is plain text pretending to be a PDF")

    def test_empty_rejected(self):
        with self.assertRaises(UnsupportedFileError):
            detect_file_type(b"")

    def test_file_size_cap_enforced(self):
        with patch.dict(os.environ, {"OCR_MAX_FILE_MB": "1"}):
            oversized = b"%PDF-" + (b"0" * (1024 * 1024 + 10))
            with self.assertRaises(FileTooLargeError):
                load_pages_from_bytes(oversized)


class TestVTUQuestionParser(unittest.TestCase):
    def test_parses_numbered_questions_or_and_metadata(self):
        blocks = [
            {"text": "MODULE 2", "page_index": 1, "bbox": [10, 10, 200, 30], "confidence": 0.96, "crop_image": "data:image/jpeg;base64,abc"},
            {"text": "Q1. Explain Project Scheduling in detail. CO2 L2 [10]", "page_index": 1, "bbox": [10, 40, 380, 90], "confidence": 0.95, "crop_image": "data:image/jpeg;base64,q1"},
            {"text": "OR", "page_index": 1, "bbox": [180, 100, 220, 120], "confidence": 0.99, "crop_image": None},
            {"text": "2a. Compare Agile and Waterfall models. (06 Marks)", "page_index": 1, "bbox": [10, 130, 380, 180], "confidence": 0.91, "crop_image": "data:image/jpeg;base64,q2"},
        ]
        drafts = parse_blocks_to_draft_questions(blocks, default_setter_id="SETTER_SHARMA")
        self.assertEqual(len(drafts), 2)

        q1 = drafts[0]
        self.assertEqual(q1["module_no"], 2)
        self.assertEqual(q1["marks"], 10)
        self.assertEqual(q1["co"], "CO2")
        self.assertEqual(q1["bloom"], "L2")
        self.assertEqual(q1["setter_id"], "SETTER_SHARMA")
        self.assertFalse(q1["needs_review"])
        self.assertEqual(q1["warnings"], [])

        q2 = drafts[1]
        self.assertEqual(q2["module_no"], 2)
        self.assertEqual(q2["marks"], 6)
        self.assertIsNone(q2["co"])
        self.assertIsNone(q2["bloom"])
        self.assertTrue(q2["needs_review"])
        self.assertGreaterEqual(len(q2["warnings"]), 2)

    def test_low_confidence_flagged(self):
        blocks = [
            {"text": "1(a) Define Risk Register. [10] CO1 L1", "page_index": 1, "bbox": [10, 20, 300, 60], "confidence": 0.65, "crop_image": "data:image/jpeg;base64,x"},
        ]
        drafts = parse_blocks_to_draft_questions(blocks, default_setter_id="SETTER_SHARMA")
        self.assertEqual(len(drafts), 1)
        self.assertTrue(drafts[0]["needs_review"])
        self.assertTrue(any("Low OCR confidence" in w for w in drafts[0]["warnings"]))

    def test_filters_headers_and_splits_merged_table_subquestions(self):
        blocks = [
            {"text": "KLS Gogte Institute of Technology, Belagavi IA Test - I Course Title: SPM Code: 22CS51", "page_index": 1, "bbox": [10, 5, 600, 80], "confidence": 0.95, "crop_image": "data:image/jpeg;base64,hdr"},
            {"text": "1 Missing data, if any, may be suitable assumed. Q.No", "page_index": 1, "bbox": [10, 90, 400, 120], "confidence": 0.96, "crop_image": "data:image/jpeg;base64,ins"},
            {
                "text": "[L] [Co] [PO] [M] 1a. Name the POs for planning 2 1b. Explain Project Management in detail 2 1 1 3 1c. Explain Project Scheduling 2 1 1 5",
                "page_index": 1,
                "bbox": [10, 130, 600, 260],
                "confidence": 0.95,
                "crop_image": "data:image/jpeg;base64,tbl",
            },
        ]
        drafts = parse_blocks_to_draft_questions(blocks, default_setter_id="SETTER_SHARMA")
        self.assertEqual(len(drafts), 3)

        self.assertEqual(drafts[0]["text"], "Name the POs for planning")
        self.assertEqual(drafts[0]["marks"], 2)
        self.assertEqual(drafts[0]["crop_image"], "data:image/jpeg;base64,tbl")

        self.assertEqual(drafts[1]["text"], "Explain Project Management in detail")
        self.assertEqual(drafts[1]["bloom"], "L2")
        self.assertEqual(drafts[1]["co"], "CO1")
        self.assertEqual(drafts[1]["marks"], 3)
        self.assertTrue(drafts[1]["needs_review"])
        self.assertTrue(any("outside backend allowed set" in w for w in drafts[1]["warnings"]))

        self.assertEqual(drafts[2]["text"], "Explain Project Scheduling")
        self.assertEqual(drafts[2]["marks"], 5)
        self.assertTrue(drafts[2]["needs_review"])

    def test_preserves_1a_with_po_and_does_not_split_on_bare_counts(self):
        blocks = [
            {"text": "[L] [Co] [PO] [M]", "page_index": 1, "bbox": [10, 10, 600, 30], "confidence": 0.95, "crop_image": "data:image/jpeg;base64,hdr"},
            {"text": "1a. Name the program outcomes (POs) associated with the tools utilized for project planning 2", "page_index": 1, "bbox": [10, 40, 600, 80], "confidence": 0.97, "crop_image": "data:image/jpeg;base64,q1a"},
            {"text": "2. You are the Project Manager. The development team consists of:", "page_index": 1, "bbox": [10, 100, 500, 140], "confidence": 0.96, "crop_image": "data:image/jpeg;base64,q2"},
            {"text": "3", "page_index": 1, "bbox": [520, 110, 535, 130], "confidence": 0.99, "crop_image": None},
            {"text": "4 Software Developers", "page_index": 1, "bbox": [10, 145, 220, 165], "confidence": 0.97, "crop_image": "data:image/jpeg;base64,q2b"},
            {"text": "1 UI/UX Designer", "page_index": 1, "bbox": [10, 170, 220, 190], "confidence": 0.97, "crop_image": "data:image/jpeg;base64,q2c"},
        ]
        drafts = parse_blocks_to_draft_questions(blocks, default_setter_id="SETTER_SHARMA")
        self.assertEqual(len(drafts), 2)
        self.assertEqual(drafts[0]["text"], "Name the program outcomes (POs) associated with the tools utilized for project planning")
        self.assertEqual(drafts[0]["marks"], 2)
        self.assertIn("4 Software Developers", drafts[1]["text"])
        self.assertIn("1 UI/UX Designer", drafts[1]["text"])


class TestOcrSidecarAPI(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health_does_not_load_models(self):
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "ok")
        self.assertIn("3.11", data["python_version"])
        self.assertFalse(data["models_loaded"]["structure_loaded"])
        self.assertFalse(data["models_loaded"]["ocr_loaded"])
        self.assertFalse(data["models_loaded"]["vl_loaded"])
        self.assertFalse(data["vl_enabled"])

    def test_secret_header_enforced_when_configured(self):
        png_bytes = _make_sample_png_bytes()
        with patch.dict(os.environ, {"OCR_SERVICE_SECRET": "top-secret-123"}):
            resp_missing = self.client.post(
                "/extract",
                files={"file": ("scan.png", png_bytes, "image/png")},
            )
            self.assertEqual(resp_missing.status_code, 401)

            resp_wrong = self.client.post(
                "/extract",
                files={"file": ("scan.png", png_bytes, "image/png")},
                headers={"X-OCR-Secret": "wrong"},
            )
            self.assertEqual(resp_wrong.status_code, 401)

    def test_extract_rejects_fake_pdf(self):
        with patch.dict(os.environ, {"OCR_SERVICE_SECRET": ""}):
            resp = self.client.post(
                "/extract",
                files={"file": ("fake.pdf", b"not actually a pdf", "application/pdf")},
            )
            self.assertEqual(resp.status_code, 400)

    def test_extract_rejects_oversized_file(self):
        with patch.dict(os.environ, {"OCR_SERVICE_SECRET": "", "OCR_MAX_FILE_MB": "1"}):
            big_bytes = b"%PDF-" + (b"A" * (1024 * 1024 + 5))
            resp = self.client.post(
                "/extract",
                files={"file": ("big.pdf", big_bytes, "application/pdf")},
            )
            self.assertEqual(resp.status_code, 413)

    def test_extract_mocked_pipeline_returns_jpeg_crops(self):
        png_bytes = _make_sample_png_bytes()
        fake_struct_result = [
            {
                "parsing_res_list": [
                    {
                        "block_label": "text",
                        "block_content": "Q1. Explain Risk Management. [10] CO1 L2",
                        "block_bbox": [15, 40, 380, 110],
                        "score": 0.93,
                    }
                ]
            }
        ]

        class _FakeStructPipe:
            def predict(self, img):
                return fake_struct_result

        with patch.dict(os.environ, {"OCR_SERVICE_SECRET": "demo-secret"}):
            with patch("ocr_service.ocr_extractor._get_structure_pipeline", return_value=_FakeStructPipe()):
                resp = self.client.post(
                    "/extract",
                    files={"file": ("scan.png", png_bytes, "image/png")},
                    data={"default_setter_id": "SETTER_SHARMA"},
                    headers={"X-OCR-Secret": "demo-secret"},
                )

        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["status"], "preview")
        self.assertEqual(body["file_type"], "png")
        self.assertEqual(body["page_count"], 1)
        self.assertEqual(body["engine_used"], "pp_structure_v3")
        self.assertNotIn("page_images", body)

        self.assertEqual(len(body["draft_questions"]), 1)
        q = body["draft_questions"][0]
        self.assertEqual(q["marks"], 10)
        self.assertEqual(q["co"], "CO1")
        self.assertEqual(q["bloom"], "L2")
        self.assertIsNone(q["module_no"])
        self.assertTrue(q["needs_review"])
        self.assertTrue(q["crop_image"].startswith("data:image/jpeg;base64,"))

    def test_encode_crop_jpeg_respects_max_width(self):
        wide = np.zeros((200, 1600, 3), dtype=np.uint8)
        uri = encode_crop_jpeg_data_uri(wide, [0, 0, 1600, 200], max_width=1000, quality=80)
        self.assertIsNotNone(uri)
        self.assertTrue(uri.startswith("data:image/jpeg;base64,"))

    def test_structure_pipeline_uses_lean_cpu_flags_by_default(self):
        captured_kwargs = {}

        class _FakePPStructureV3:
            def __init__(self, **kwargs):
                captured_kwargs.update(kwargs)

        with patch.dict(os.environ, {"OCR_ENABLE_TABLES": "false", "OCR_ENABLE_FORMULAS": "false", "OCR_ENABLE_MKLDNN": "true"}):
            with patch.object(ocr_extractor, "_STRUCTURE_PIPELINE", None):
                with patch("paddleocr.PPStructureV3", _FakePPStructureV3):
                    ocr_extractor._get_structure_pipeline()

        self.assertEqual(
            captured_kwargs,
            {
                "text_detection_model_name": "PP-OCRv5_mobile_det",
                "text_recognition_model_name": "PP-OCRv5_mobile_rec",
                "use_doc_orientation_classify": False,
                "use_doc_unwarping": False,
                "use_textline_orientation": False,
                "use_seal_recognition": False,
                "use_table_recognition": False,
                "use_formula_recognition": False,
                "use_chart_recognition": False,
                "use_region_detection": False,
                "enable_mkldnn": True,
            },
        )

    def test_ocr_fallback_pipeline_uses_mobile_and_mkldnn_by_default(self):
        captured_kwargs = {}

        class _FakePaddleOCR:
            def __init__(self, **kwargs):
                captured_kwargs.update(kwargs)

        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("OCR_ENABLE_MKLDNN", None)
            with patch.object(ocr_extractor, "_OCR_PIPELINE", None):
                with patch("paddleocr.PaddleOCR", _FakePaddleOCR):
                    ocr_extractor._get_ocr_pipeline()

        self.assertTrue(captured_kwargs["enable_mkldnn"])
        self.assertEqual(captured_kwargs["text_detection_model_name"], "PP-OCRv5_mobile_det")
        self.assertEqual(captured_kwargs["text_recognition_model_name"], "PP-OCRv5_mobile_rec")

    def test_structure_pipeline_enables_tables_when_env_set(self):
        captured_kwargs = {}

        class _FakePPStructureV3:
            def __init__(self, **kwargs):
                captured_kwargs.update(kwargs)

        with patch.dict(os.environ, {"OCR_ENABLE_TABLES": "true"}):
            with patch.object(ocr_extractor, "_STRUCTURE_PIPELINE", None):
                with patch("paddleocr.PPStructureV3", _FakePPStructureV3):
                    ocr_extractor._get_structure_pipeline()

        self.assertTrue(captured_kwargs["use_table_recognition"])
        self.assertFalse(captured_kwargs["use_formula_recognition"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
