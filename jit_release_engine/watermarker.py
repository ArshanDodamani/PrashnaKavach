"""Forensic Watermarked PDF Generator in KLS GIT bordered table format."""

import io
import re
import time
from typing import Optional
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


# Table geometry (letter = 612 x 792 pt, margins = 40 pt -> table width = 532 pt)
LEFT_X = 40
RIGHT_X = 572
COL_QNO_W = 40
COL_TEXT_W = 362
COL_L_W = 28
COL_CO_W = 30
COL_PO_W = 38
COL_M_W = 34

X_QNO = LEFT_X
X_TEXT = X_QNO + COL_QNO_W
X_L = X_TEXT + COL_TEXT_W
X_CO = X_L + COL_L_W
X_PO = X_CO + COL_CO_W
X_M = X_PO + COL_PO_W


def _draw_page_watermark_and_footer(
    c: canvas.Canvas,
    width: float,
    height: float,
    college_code: str,
    college_name: str,
    dean_id: str,
    paper_id: str,
    page_num: int,
    issued_at: Optional[str] = None,
    trace_id: Optional[str] = None,
) -> None:
    """Draw diagonal institutional watermark and forensic footer on every page."""
    release_ts = issued_at or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    trace_label = trace_id or release_ts

    c.saveState()
    c.setFont("Helvetica-Bold", 24)
    c.setFillColor(colors.Color(0.84, 0.84, 0.84, alpha=0.28))
    c.translate(width / 2, height / 2)
    c.rotate(38)
    c.drawCentredString(0, 14, college_name.upper())
    c.setFont("Helvetica-Bold", 15)
    c.drawCentredString(0, -16, f"PRASHNAKAVACH SECURE - {college_code} | {trace_label} | {dean_id}")
    c.restoreState()

    c.setFont("Helvetica", 7)
    c.setFillColor(colors.HexColor("#64748b"))
    c.drawString(LEFT_X, 24, f"Forensic Stamp: {college_code} | {dean_id} | {paper_id} | Trace: {trace_label} | Issued: {release_ts}")
    c.drawRightString(RIGHT_X, 24, f"Page {page_num}")


def _draw_table_header(c: canvas.Canvas, y: float) -> float:
    """Draw the bordered table header row: Q. No. | Question | [L] | [CO] | [PO] | [M]."""
    row_h = 22
    c.setStrokeColor(colors.HexColor("#334155"))
    c.setLineWidth(0.8)
    c.setFillColor(colors.HexColor("#f1f5f9"))
    c.rect(LEFT_X, y - row_h, RIGHT_X - LEFT_X, row_h, stroke=1, fill=1)

    for vx in (X_TEXT, X_L, X_CO, X_PO, X_M):
        c.line(vx, y, vx, y - row_h)

    c.setFont("Helvetica-Bold", 8.5)
    c.setFillColor(colors.HexColor("#0f172a"))
    c.drawCentredString(X_QNO + COL_QNO_W / 2, y - 14, "Q. No.")
    c.drawString(X_TEXT + 6, y - 14, "Question")
    c.drawCentredString(X_L + COL_L_W / 2, y - 14, "[L]")
    c.drawCentredString(X_CO + COL_CO_W / 2, y - 14, "[CO]")
    c.drawCentredString(X_PO + COL_PO_W / 2, y - 14, "[PO]")
    c.drawCentredString(X_M + COL_M_W / 2, y - 14, "[M]")
    return y - row_h


def _draw_banner_row(
    c: canvas.Canvas,
    y: float,
    label: str,
    fill_hex: str = "#e2e8f0",
    font_size: float = 9.5,
    centered: bool = False,
) -> float:
    """Draw a full-width bordered section or module banner row."""
    row_h = 20
    c.setStrokeColor(colors.HexColor("#334155"))
    c.setLineWidth(0.8)
    c.setFillColor(colors.HexColor(fill_hex))
    c.rect(LEFT_X, y - row_h, RIGHT_X - LEFT_X, row_h, stroke=1, fill=1)
    c.setFont("Helvetica-Bold", font_size)
    c.setFillColor(colors.HexColor("#0f172a"))
    if centered:
        c.drawCentredString((LEFT_X + RIGHT_X) / 2, y - 13.5, label)
    else:
        c.drawString(LEFT_X + 6, y - 13.5, label)
    return y - row_h


def _wrap_question_lines(c: canvas.Canvas, q_text: str) -> list[tuple[str, float]]:
    """Wrap question text and indent sub-parts (a), b), i), ii)) inside COL_TEXT_W."""
    sub_parts = re.split(r"\s+(?=(?:[a-d]|i{1,3}|iv)\)\s)", q_text.strip())
    lines: list[tuple[str, float]] = []
    for sp_idx, sp in enumerate(sub_parts):
        indent = 0.0 if sp_idx == 0 else 12.0
        max_w = COL_TEXT_W - 14 - indent
        cur = ""
        for word in sp.split(" "):
            candidate = f"{cur} {word}".strip()
            if c.stringWidth(candidate, "Helvetica", 9.0) <= max_w:
                cur = candidate
            else:
                if cur:
                    lines.append((cur, indent))
                cur = word
        if cur:
            lines.append((cur, indent))
    return lines or [("", 0.0)]


class PaperWatermarker:
    """Renders official KLS GIT bordered-table exam PDFs with forensic watermarking."""

    @staticmethod
    def generate_exam_pdf(
        paper_data: dict,
        college_code: str = "2GI",
        college_name: str = "KLS Gogte Institute of Technology, Belagavi",
        dean_id: str = "dean.git@git.edu",
        issued_at: Optional[str] = None,
        trace_id: Optional[str] = None,
    ) -> bytes:
        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize=letter)
        width, height = letter
        paper_id = paper_data.get("paper_id", "PK-2026")
        set_type = paper_data.get("set_type", "SET A")
        release_ts = issued_at or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        c.setTitle(f"{paper_id}_{college_code}")
        c.setAuthor(dean_id)
        c.setSubject(f"PrashnaKavach Sealed Paper Release ({paper_id}, {set_type})")
        c.setKeywords(f"paper_id={paper_id},college={college_code},trace_id={trace_id or 'LOCAL'},issued_at={release_ts}")
        page_num = 1

        def new_page(with_table_header: bool = True) -> float:
            nonlocal page_num
            c.showPage()
            page_num += 1
            _draw_page_watermark_and_footer(
                c, width, height, college_code, college_name, dean_id, paper_id, page_num,
                issued_at=release_ts, trace_id=trace_id,
            )
            top_y = height - 42
            if with_table_header:
                return _draw_table_header(c, top_y)
            return top_y

        _draw_page_watermark_and_footer(
            c, width, height, college_code, college_name, dean_id, paper_id, page_num,
            issued_at=release_ts, trace_id=trace_id,
        )

        # --- Top University / Autonomous Header ---
        y = height - 40
        c.setFont("Helvetica-Bold", 9.5)
        c.setFillColor(colors.black)
        c.drawString(LEFT_X, y, "USN :")
        box_x = LEFT_X + 34
        for _ in range(10):
            c.rect(box_x, y - 4, 14, 14, stroke=1, fill=0)
            box_x += 14

        c.setFont("Helvetica-Bold", 10)
        c.drawRightString(
            RIGHT_X,
            y,
            f"COURSE CODE : {paper_data.get('course_code', '21CS51')}  [{set_type}]",
        )

        y -= 20
        c.setFont("Helvetica-Bold", 9.5)
        c.drawCentredString(
            width / 2,
            y,
            "FIFTH SEMESTER B.E. Semester End Examination, DECEMBER-JANUARY 2026-27",
        )

        y -= 17
        c.setFont("Helvetica-Bold", 12.5)
        c.drawCentredString(
            width / 2,
            y,
            paper_data.get("course_title", "Software Project Management").upper(),
        )

        y -= 17
        c.setFont("Helvetica-Bold", 9)
        c.drawString(LEFT_X, y, "Time: 3 Hours.")
        c.drawRightString(RIGHT_X, y, f"Maximum Marks : {paper_data.get('max_marks', 100)}")

        y -= 14
        c.setFont("Helvetica-Bold", 8.5)
        c.drawString(LEFT_X, y, "Instructions:")
        y -= 11
        c.drawString(LEFT_X + 20, y, "1. Part A: Answer any FIVE questions and each question carries 6 marks.")
        y -= 11
        c.drawString(LEFT_X + 20, y, "2. Part B: Answer any ONE full question from each module and each question carries 10 marks.")
        y -= 11
        c.drawString(LEFT_X + 20, y, "3. Part C: Answer any ONE full question and each question carries 20 marks.")

        y -= 10
        y = _draw_table_header(c, y)

        # --- Sections: PART A (Page 1), PART B (Page 2+), PART C (New Page) ---
        section_banners = {
            "PART_A": "PART A: ANSWER ANY FIVE QUESTIONS (6 Marks each = 30 Marks)",
            "PART_B": "PART B: ANSWER ANY ONE FULL QUESTION FROM EACH MODULE (10 Marks each = 50 Marks)",
            "PART_C": "PART C: ANSWER ANY ONE FULL QUESTION (20 Marks)",
        }

        for section in paper_data.get("sections", []):
            section_code = section.get("section_code", "")
            banner = section_banners.get(section_code, section.get("title", "SECTION").upper())
            sec_questions = section.get("questions", [])
            first_q_h = (
                max(24, len(_wrap_question_lines(c, sec_questions[0].get("text", ""))) * 12.5 + 10)
                if sec_questions
                else 40
            )
            extra_mod_h = 20 if section_code == "PART_B" else 0

            if y - 20 - extra_mod_h - first_q_h < 46:
                y = new_page(with_table_header=True)

            y = _draw_banner_row(c, y, banner, fill_hex="#e2e8f0", font_size=9.5)

            last_module = None
            for q in sec_questions:
                lines = _wrap_question_lines(c, q.get("text", ""))
                row_h = max(24, len(lines) * 12.5 + 10)

                mod_no = q.get("module_no")
                if section_code == "PART_B" and mod_no and mod_no != last_module:
                    if y - 20 - row_h < 46:
                        y = new_page(with_table_header=True)
                    y = _draw_banner_row(c, y, f"MODULE {mod_no}", fill_hex="#f8fafc", font_size=9, centered=True)
                    last_module = mod_no

                q_num = f"{q.get('q_no', '')}."
                q_text = q.get("text", "")
                marks = q.get("marks", 0)
                co = str(q.get("co", "CO1")).replace("CO", "")
                bloom = str(q.get("bloom", "L2")).replace("L", "")
                po_list = q.get("po_tags") or [1, 2]
                po_str = ",".join(str(p).replace("PO", "") for p in po_list[:3])

                if y - row_h < 46:
                    y = new_page(with_table_header=True)

                # Draw bordered row + vertical column dividers
                c.setStrokeColor(colors.HexColor("#334155"))
                c.setLineWidth(0.7)
                c.rect(LEFT_X, y - row_h, RIGHT_X - LEFT_X, row_h, stroke=1, fill=0)
                for vx in (X_TEXT, X_L, X_CO, X_PO, X_M):
                    c.line(vx, y, vx, y - row_h)

                # Q. No.
                c.setFont("Helvetica-Bold", 9)
                c.setFillColor(colors.HexColor("#0f172a"))
                c.drawCentredString(X_QNO + COL_QNO_W / 2, y - 14, q_num)

                # Question text lines
                c.setFont("Helvetica", 9)
                c.setFillColor(colors.black)
                text_y = y - 13
                for line_str, indent in lines:
                    c.drawString(X_TEXT + 6 + indent, text_y, line_str)
                    text_y -= 12.5

                # [L], [CO], [PO], [M] columns
                c.setFont("Helvetica-Bold", 8.5)
                c.setFillColor(colors.HexColor("#1e293b"))
                c.drawCentredString(X_L + COL_L_W / 2, y - 14, bloom)
                c.drawCentredString(X_CO + COL_CO_W / 2, y - 14, co)
                c.drawCentredString(X_PO + COL_PO_W / 2, y - 14, po_str)
                c.drawCentredString(X_M + COL_M_W / 2, y - 14, f"{marks} M")

                y -= row_h

                if q.get("or_choice"):
                    if y < 64:
                        y = new_page(with_table_header=True)
                    or_h = 16
                    c.setStrokeColor(colors.HexColor("#334155"))
                    c.setLineWidth(0.7)
                    c.setFillColor(colors.HexColor("#f8fafc"))
                    c.rect(LEFT_X, y - or_h, RIGHT_X - LEFT_X, or_h, stroke=1, fill=1)
                    c.setFont("Helvetica-Bold", 8.5)
                    c.setFillColor(colors.HexColor("#0f172a"))
                    c.drawCentredString(width / 2, y - 11.5, "OR")
                    y -= or_h

        c.save()
        buffer.seek(0)
        return buffer.getvalue()
