"""Isolated FastAPI OCR sidecar running on Python 3.11.x (127.0.0.1:8090)."""

from __future__ import annotations

import hmac
import importlib.metadata as md
import os
import sys
from typing import Optional

from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile, status

from ocr_service.ocr_extractor import (
    FileTooLargeError,
    TooManyPagesError,
    UnsupportedFileError,
    extract_document_blocks,
    get_pipeline_status,
    is_vl_enabled,
)
from ocr_service.vtu_question_parser import parse_blocks_to_draft_questions

app = FastAPI(
    title="PrashnaKavach Local OCR Sidecar",
    version="1.0.0",
    description="Isolated Python 3.11.x PaddleOCR 3.x + PP-StructureV3 extraction service.",
)


def _pkg_version(name: str) -> str:
    try:
        return md.version(name)
    except md.PackageNotFoundError:
        return "not-installed"


def _verify_secret(x_ocr_secret: Optional[str]) -> None:
    expected = os.getenv("OCR_SERVICE_SECRET", "").strip()
    if not expected:
        return
    if not x_ocr_secret or not hmac.compare_digest(x_ocr_secret, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-OCR-Secret header.",
        )


@app.get("/health")
def health():
    """Lightweight status check without triggering model weight downloads."""
    return {
        "status": "ok",
        "python_version": sys.version.split()[0],
        "paddle_version": _pkg_version("paddlepaddle"),
        "paddleocr_version": _pkg_version("paddleocr"),
        "models_loaded": get_pipeline_status(),
        "vl_enabled": is_vl_enabled(),
    }


@app.post("/extract")
async def extract_questions(
    file: UploadFile = File(...),
    default_setter_id: Optional[str] = Form(None),
    use_vl: bool = Form(False),
    x_ocr_secret: Optional[str] = Header(None, alias="X-OCR-Secret"),
):
    """Extract VTU draft questions from uploaded PDF/image bytes (zero DB writes)."""
    _verify_secret(x_ocr_secret)

    raw_bytes = await file.read()
    try:
        extracted = extract_document_blocks(raw_bytes, use_vl=use_vl)
    except FileTooLargeError as exc:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=str(exc)) from exc
    except (UnsupportedFileError, TooManyPagesError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    drafts = parse_blocks_to_draft_questions(
        extracted["blocks"],
        default_setter_id=default_setter_id,
    )

    return {
        "status": "preview",
        "file_type": extracted["file_type"],
        "page_count": extracted["page_count"],
        "engine_used": extracted["engine_used"],
        "draft_questions": drafts,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("ocr_service.app:app", host="127.0.0.1", port=8090, reload=False)
