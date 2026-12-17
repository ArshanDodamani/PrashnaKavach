"""Local PDF/image loading, gentle OpenCV preprocessing, and PaddleOCR 3.x extraction."""

from __future__ import annotations

import base64
import os
import threading
from typing import Any

import cv2
import numpy as np
import pymupdf


class UnsupportedFileError(ValueError):
    """Raised when uploaded bytes do not match supported PDF/image magic bytes."""


class FileTooLargeError(ValueError):
    """Raised when uploaded file exceeds OCR_MAX_FILE_MB."""


class TooManyPagesError(ValueError):
    """Raised when PDF page count exceeds OCR_MAX_PAGES."""


_PIPELINE_LOCK = threading.Lock()
_STRUCTURE_PIPELINE: Any = None
_OCR_PIPELINE: Any = None
_VL_PIPELINE: Any = None


def is_vl_enabled() -> bool:
    return os.getenv("ENABLE_PADDLEOCR_VL", "false").strip().lower() in {"1", "true", "yes"}


def is_tables_enabled() -> bool:
    return os.getenv("OCR_ENABLE_TABLES", "false").strip().lower() in {"1", "true", "yes"}


def is_formulas_enabled() -> bool:
    return os.getenv("OCR_ENABLE_FORMULAS", "false").strip().lower() in {"1", "true", "yes"}


def is_mkldnn_enabled() -> bool:
    return os.getenv("OCR_ENABLE_MKLDNN", "true").strip().lower() in {"1", "true", "yes"}


def get_max_file_mb() -> int:
    return max(1, int(os.getenv("OCR_MAX_FILE_MB", "20")))


def get_max_pages() -> int:
    return max(1, int(os.getenv("OCR_MAX_PAGES", "15")))


def get_pipeline_status() -> dict[str, bool]:
    """Return whether lazy OCR pipelines are loaded without triggering downloads."""
    return {
        "structure_loaded": _STRUCTURE_PIPELINE is not None,
        "ocr_loaded": _OCR_PIPELINE is not None,
        "vl_loaded": _VL_PIPELINE is not None,
    }


def detect_file_type(data: bytes) -> str:
    """Validate uploaded bytes strictly via magic bytes."""
    if not data:
        raise UnsupportedFileError("Uploaded file is empty.")
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    raise UnsupportedFileError(
        "Unsupported file signature. Only valid PDF, JPEG, PNG, and WebP files are accepted."
    )


def load_pages_from_bytes(data: bytes, dpi: int = 200) -> tuple[str, list[np.ndarray]]:
    """Decode PDF or image bytes into in-memory BGR NumPy arrays."""
    max_bytes = get_max_file_mb() * 1024 * 1024
    if len(data) > max_bytes:
        raise FileTooLargeError(f"File exceeds maximum allowed size of {get_max_file_mb()} MB.")

    file_type = detect_file_type(data)
    if file_type == "pdf":
        doc = pymupdf.open(stream=data, filetype="pdf")
        try:
            page_count = len(doc)
            if page_count == 0:
                raise UnsupportedFileError("PDF contains zero pages.")
            max_pages = get_max_pages()
            if page_count > max_pages:
                raise TooManyPagesError(
                    f"PDF has {page_count} pages, exceeding OCR_MAX_PAGES={max_pages}."
                )
            pages: list[np.ndarray] = []
            for page in doc:
                pix = page.get_pixmap(dpi=dpi, alpha=False)
                rgb = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
                bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
                pages.append(bgr)
            return file_type, pages
        finally:
            doc.close()

    arr = np.frombuffer(data, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise UnsupportedFileError("Could not decode image bytes.")
    return file_type, [img]


def _estimate_skew_angle(gray: np.ndarray) -> float:
    """Estimate small skew angle in degrees using foreground pixel minAreaRect."""
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    coords = np.column_stack(np.where(thresh > 0))
    if len(coords) < 200:
        return 0.0
    rect = cv2.minAreaRect(coords[:, ::-1].astype(np.float32))
    angle = rect[-1]
    if angle < -45:
        angle = 90 + angle
    elif angle > 45:
        angle = angle - 90
    return float(angle)


def preprocess_page_image(bgr: np.ndarray) -> np.ndarray:
    """Apply gentle deskewing, light denoising, and subtle CLAHE without hard binarization."""
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    angle = _estimate_skew_angle(gray)

    processed = bgr
    if 0.5 <= abs(angle) <= 15.0:
        h, w = bgr.shape[:2]
        center = (w / 2.0, h / 2.0)
        matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
        processed = cv2.warpAffine(
            bgr, matrix, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
        )

    # Light bilateral filter preserves thin handwritten pen strokes while smoothing sensor noise.
    denoised = cv2.bilateralFilter(processed, d=5, sigmaColor=35, sigmaSpace=35)

    # Subtle CLAHE on luminance channel only.
    lab = cv2.cvtColor(denoised, cv2.COLOR_BGR2LAB)
    l_chan, a_chan, b_chan = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(8, 8))
    l_enhanced = clahe.apply(l_chan)
    merged = cv2.merge((l_enhanced, a_chan, b_chan))
    return cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)


def encode_crop_jpeg_data_uri(
    bgr: np.ndarray,
    bbox: list[int] | None,
    max_width: int = 1000,
    quality: int = 80,
    pad: int = 12,
) -> str | None:
    """Crop a region from the original page image and encode as a compact JPEG data URI."""
    if bgr is None or bgr.size == 0:
        return None
    h, w = bgr.shape[:2]
    if bbox and len(bbox) == 4:
        x1, y1, x2, y2 = [int(v) for v in bbox]
        x1 = max(0, min(x1 - pad, w - 1))
        y1 = max(0, min(y1 - pad, h - 1))
        x2 = max(x1 + 1, min(x2 + pad, w))
        y2 = max(y1 + 1, min(y2 + pad, h))
        crop = bgr[y1:y2, x1:x2]
    else:
        crop = bgr

    if crop.size == 0:
        return None

    ch, cw = crop.shape[:2]
    if cw > max_width:
        scale = max_width / float(cw)
        crop = cv2.resize(crop, (max_width, max(1, int(ch * scale))), interpolation=cv2.INTER_AREA)

    ok, buf = cv2.imencode(".jpg", crop, [int(cv2.IMWRITE_JPEG_QUALITY), int(quality)])
    if not ok:
        return None
    b64 = base64.b64encode(buf.tobytes()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def _get_structure_pipeline():
    global _STRUCTURE_PIPELINE
    if _STRUCTURE_PIPELINE is None:
        with _PIPELINE_LOCK:
            if _STRUCTURE_PIPELINE is None:
                mkldnn = is_mkldnn_enabled()
                if not mkldnn:
                    os.environ.setdefault("FLAGS_use_mkldnn", "0")
                from paddleocr import PPStructureV3

                _STRUCTURE_PIPELINE = PPStructureV3(
                    text_detection_model_name="PP-OCRv5_mobile_det",
                    text_recognition_model_name="PP-OCRv5_mobile_rec",
                    use_doc_orientation_classify=False,
                    use_doc_unwarping=False,
                    use_textline_orientation=False,
                    use_seal_recognition=False,
                    use_table_recognition=is_tables_enabled(),
                    use_formula_recognition=is_formulas_enabled(),
                    use_chart_recognition=False,
                    use_region_detection=False,
                    enable_mkldnn=mkldnn,
                )
    return _STRUCTURE_PIPELINE


def _get_ocr_pipeline():
    global _OCR_PIPELINE
    if _OCR_PIPELINE is None:
        with _PIPELINE_LOCK:
            if _OCR_PIPELINE is None:
                mkldnn = is_mkldnn_enabled()
                if not mkldnn:
                    os.environ.setdefault("FLAGS_use_mkldnn", "0")
                from paddleocr import PaddleOCR

                _OCR_PIPELINE = PaddleOCR(
                    lang="en",
                    text_detection_model_name="PP-OCRv5_mobile_det",
                    text_recognition_model_name="PP-OCRv5_mobile_rec",
                    use_doc_orientation_classify=False,
                    use_doc_unwarping=False,
                    use_textline_orientation=False,
                    enable_mkldnn=mkldnn,
                )
    return _OCR_PIPELINE


def _get_vl_pipeline():
    global _VL_PIPELINE
    if _VL_PIPELINE is None:
        with _PIPELINE_LOCK:
            if _VL_PIPELINE is None:
                from paddleocr import PaddleOCRVL

                _VL_PIPELINE = PaddleOCRVL(
                    pipeline_version="v1.8",
                    use_layout_detection=True,
                )
    return _VL_PIPELINE


def _unwrap_result_payload(item: Any) -> dict[str, Any]:
    """Normalize PaddleOCR 3.x Result objects or dicts into a plain dict."""
    if isinstance(item, dict):
        return item.get("res", item) if "res" in item and isinstance(item["res"], dict) else item
    json_attr = getattr(item, "json", None)
    if callable(json_attr):
        json_attr = json_attr()
    if isinstance(json_attr, dict):
        return json_attr.get("res", json_attr) if isinstance(json_attr.get("res"), dict) else json_attr
    if hasattr(item, "__getitem__"):
        try:
            res = item["res"]
            if isinstance(res, dict):
                return res
        except Exception:
            pass
    return {}


def _poly_to_bbox(poly: Any) -> list[int] | None:
    if poly is None:
        return None
    pts = np.asarray(poly).reshape(-1, 2)
    if len(pts) == 0:
        return None
    return [
        int(np.min(pts[:, 0])),
        int(np.min(pts[:, 1])),
        int(np.max(pts[:, 0])),
        int(np.max(pts[:, 1])),
    ]


def _extract_blocks_from_structure(results: list[Any], page_index: int) -> list[dict[str, Any]]:
    blocks: list[dict[str, Any]] = []
    for raw in results or []:
        payload = _unwrap_result_payload(raw)
        parsing_list = payload.get("parsing_res_list") or []
        for blk in parsing_list:
            if not isinstance(blk, dict):
                continue
            text = (blk.get("block_content") or "").strip()
            if not text:
                continue
            bbox = blk.get("block_bbox")
            blocks.append(
                {
                    "text": text,
                    "label": blk.get("block_label", "text"),
                    "bbox": [int(v) for v in bbox] if bbox and len(bbox) == 4 else None,
                    "confidence": float(blk.get("score", 0.90)) if "score" in blk else None,
                    "page_index": page_index,
                }
            )

        # If parsing_res_list is empty, fall back to overall_ocr_res inside structure payload
        if not blocks and isinstance(payload.get("overall_ocr_res"), dict):
            blocks.extend(_extract_lines_from_ocr([payload["overall_ocr_res"]], page_index))
    return blocks


def _extract_lines_from_ocr(results: list[Any], page_index: int) -> list[dict[str, Any]]:
    lines: list[dict[str, Any]] = []
    for raw in results or []:
        payload = _unwrap_result_payload(raw)
        texts = payload.get("rec_texts") or []
        scores = payload.get("rec_scores") or []
        boxes = payload.get("rec_boxes")
        polys = payload.get("rec_polys")

        for idx, text in enumerate(texts):
            cleaned = str(text).strip()
            if not cleaned:
                continue
            conf = float(scores[idx]) if idx < len(scores) and scores[idx] is not None else None
            bbox = None
            if boxes is not None and idx < len(boxes):
                b = boxes[idx]
                if len(b) == 4:
                    bbox = [int(v) for v in b]
            elif polys is not None and idx < len(polys):
                bbox = _poly_to_bbox(polys[idx])
            lines.append(
                {
                    "text": cleaned,
                    "label": "text",
                    "bbox": bbox,
                    "confidence": conf,
                    "page_index": page_index,
                }
            )
    return lines


def extract_document_blocks(data: bytes, use_vl: bool = False) -> dict[str, Any]:
    """Run local PyMuPDF + OpenCV + PaddleOCR 3.x extraction on uploaded bytes."""
    file_type, raw_pages = load_pages_from_bytes(data)
    vl_active = bool(use_vl and is_vl_enabled())

    all_blocks: list[dict[str, Any]] = []
    engines_used: list[str] = []

    for page_idx, orig_bgr in enumerate(raw_pages, start=1):
        preprocessed = preprocess_page_image(orig_bgr)

        if vl_active:
            vl_pipe = _get_vl_pipeline()
            vl_res = list(vl_pipe.predict(preprocessed))
            page_blocks = _extract_blocks_from_structure(vl_res, page_idx)
            engine_tag = "paddleocr_vl_1.8"
        else:
            struct_pipe = _get_structure_pipeline()
            struct_res = list(struct_pipe.predict(preprocessed))
            page_blocks = _extract_blocks_from_structure(struct_res, page_idx)
            engine_tag = "pp_structure_v3"

            if not page_blocks:
                ocr_pipe = _get_ocr_pipeline()
                ocr_res = list(ocr_pipe.predict(preprocessed))
                page_blocks = _extract_lines_from_ocr(ocr_res, page_idx)
                engine_tag = "paddleocr_3x"

        if engine_tag not in engines_used:
            engines_used.append(engine_tag)

        for blk in page_blocks:
            blk["crop_image"] = encode_crop_jpeg_data_uri(orig_bgr, blk.get("bbox"))
            all_blocks.append(blk)

    return {
        "file_type": file_type,
        "page_count": len(raw_pages),
        "engine_used": "+".join(engines_used) if engines_used else "pp_structure_v3",
        "blocks": all_blocks,
    }
