"""Forensic Watermarked PDF Generator matching KLS GIT / VTU Semester End Examination format."""

import io
import time
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


def _draw_page_watermark_and_footer(
    c: canvas.Canvas,
    width: float,
    height: float,
    college_code: str,
    college_name: str,
    dean_id: str,
    paper_id: str,
    page_num: int,
) -> None:
    """Draw diagonal institutional watermark and forensic footer on every page."""
    c.saveState()
    c.setFont("Helvetica-Bold", 26)
    c.setFillColor(colors.Color(0.82, 0.82, 0.82, alpha=0.28))
    c.translate(width / 2, height / 2)
    c.rotate(38)
    c.drawCentredString(0, 15, college_name.upper())
    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(0, -18, f"PRASHNAKAVACH SECURE - {college_code} | T-40 | {dean_id}")
    c.restoreState()

    c.setFont("Helvetica", 7)
    c.setFillColor(colors.HexColor("#64748b"))
    c.drawString(45, 26, f"Forensic Stamp: {college_code} | {dean_id} | {paper_id}")
    c.drawRightString(width - 45, 26, f"Page {page_num}")


def _draw_column_headers(c: canvas.Canvas, width: float, y: float) -> None:
    """Draw right-aligned L CO PO M column headers."""
    c.setFont("Helvetica-Bold", 8.5)
    c.setFillColor(colors.HexColor("#0f172a"))
    c.drawRightString(width - 135, y, "L")
    c.drawRightString(width - 105, y, "CO")
    c.drawRightString(width - 72, y, "PO")
    c.drawRightString(width - 45, y, "M")


class PaperWatermarker:
    """Renders official KLS GIT / VTU Semester End Examination PDFs with forensic watermarking."""

    @staticmethod
    def generate_exam_pdf(
        paper_data: dict,
        college_code: str = "2GI",
        college_name: str = "KLS Gogte Institute of Technology, Belagavi",
        dean_id: str = "dean.git@git.edu",
    ) -> bytes:
        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize=letter)
        width, height = letter
        paper_id = paper_data.get("paper_id", "PK-2026")
        set_type = paper_data.get("set_type", "SET A")
        c.setTitle(f"{paper_id}_{college_code}")
        page_num = 1

        def new_page() -> float:
            nonlocal page_num
            c.showPage()
            page_num += 1
            _draw_page_watermark_and_footer(
                c, width, height, college_code, college_name, dean_id, paper_id, page_num
            )
            return height - 48

        _draw_page_watermark_and_footer(
            c, width, height, college_code, college_name, dean_id, paper_id, page_num
        )

        # --- Top University / Autonomous Header (matching KLS GIT format) ---
        y = height - 42
        c.setFont("Helvetica-Bold", 10)
        c.setFillColor(colors.black)
        c.drawString(45, y, "USN :")
        # 10-cell USN grid
        box_x = 80
        for _ in range(10):
            c.rect(box_x, y - 4, 15, 15, stroke=1, fill=0)
            box_x += 15

        c.setFont("Helvetica-Bold", 10.5)
        c.drawRightString(
            width - 45,
            y,
            f"COURSE CODE : {paper_data.get('course_code', '21CS51')}  [{set_type}]",
        )

        y -= 22
        c.setFont("Helvetica-Bold", 10)
        c.drawCentredString(
            width / 2,
            y,
            "FIFTH SEMESTER B.E. Semester End Examination, DECEMBER-JANUARY 2026-27",
        )

        y -= 20
        c.setFont("Helvetica-Bold", 13.5)
        c.drawCentredString(
            width / 2,
            y,
            paper_data.get("course_title", "Software Project Management").upper(),
        )

        y -= 20
        c.setFont("Helvetica-Bold", 9.5)
        c.drawString(45, y, "Time: 3 Hours.")
        c.drawRightString(width - 45, y, f"Maximum Marks : {paper_data.get('max_marks', 100)}")

        y -= 16
        c.setFont("Helvetica-Bold", 9)
        c.drawString(45, y, "Instructions:")
        y -= 13
        c.setFont("Helvetica-Bold", 8.5)
        c.drawString(70, y, "1. Part A: Answer any FIVE questions and each question carries 6 marks.")
        y -= 12
        c.drawString(70, y, "2. Part B: Answer any ONE full question from each module and each question carries 10 marks.")
        y -= 12
        c.drawString(70, y, "3. Part C: Answer any ONE full question and each question carries 20 marks.")

        y -= 8
        c.setStrokeColor(colors.HexColor("#94a3b8"))
        c.setLineWidth(0.7)
        c.line(45, y, width - 45, y)
        y -= 18

        # --- Sections: PART A, PART B, PART C ---
        for sec_idx, section in enumerate(paper_data.get("sections", [])):
            section_code = section.get("section_code", "")
            short_title = {
                "PART_A": "PART A",
                "PART_B": "PART B",
                "PART_C": "PART C",
            }.get(section_code, section.get("title", "SECTION"))

            if sec_idx > 0:
                y = new_page()
            elif y < 120:
                y = new_page()

            c.setFont("Helvetica-Bold", 15)
            c.setFillColor(colors.HexColor("#0f172a"))
            c.drawCentredString(width / 2, y, short_title)
            y -= 18

            c.setFont("Helvetica-Bold", 8.5)
            instr_text = f"Instructions: {section.get('instructions', '')}"
            max_instr_width = width - 205
            instr_lines = []
            cur = ""
            for word in instr_text.split(" "):
                candidate = f"{cur} {word}".strip()
                if c.stringWidth(candidate, "Helvetica-Bold", 8.5) <= max_instr_width:
                    cur = candidate
                else:
                    if cur:
                        instr_lines.append(cur)
                    cur = word
            if cur:
                instr_lines.append(cur)

            for idx, iline in enumerate(instr_lines):
                c.drawString(45, y, iline)
                if idx == 0:
                    _draw_column_headers(c, width, y)
                y -= 12
            y -= 4

            last_module = None
            for q in section.get("questions", []):
                if y < 90:
                    y = new_page()

                mod_no = q.get("module_no")
                if section_code == "PART_B" and mod_no and mod_no != last_module:
                    if last_module is not None:
                        y -= 4
                    c.setFont("Helvetica-Bold", 10)
                    c.setFillColor(colors.HexColor("#0f172a"))
                    c.drawCentredString(width / 2, y, f"MODULE {mod_no}")
                    if last_module is not None:
                        _draw_column_headers(c, width, y)
                    y -= 15
                    last_module = mod_no

                q_num = q.get("q_no", "")
                q_text = q.get("text", "")
                marks = q.get("marks", 0)
                co = str(q.get("co", "CO1")).replace("CO", "")
                bloom = str(q.get("bloom", "L2")).replace("L", "")
                po_list = q.get("po_tags") or [1, 2]
                po_str = ",".join(str(p).replace("PO", "") for p in po_list[:3])

                c.setFont("Helvetica-Bold", 9.5)
                c.setFillColor(colors.HexColor("#0f172a"))
                c.drawString(45, y, f"{q_num}.")
                label_width = c.stringWidth(f"{q_num}.", "Helvetica-Bold", 9.5)
                text_x = max(86, 45 + label_width + 8)

                c.setFont("Helvetica", 9.5)
                c.setFillColor(colors.black)
                line = ""
                for w in q_text.split(" "):
                    if len(line + " " + w) > 76:
                        if y < 60:
                            y = new_page()
                        c.drawString(text_x, y, line)
                        y -= 13
                        line = w
                    else:
                        line = f"{line} {w}" if line else w
                if line:
                    c.drawString(text_x, y, line)
                    y -= 13

                # Right-aligned [L] [CO] [PO] [M] bracketed columns under question
                c.setFont("Helvetica-Bold", 8.5)
                c.setFillColor(colors.HexColor("#1e293b"))
                c.drawRightString(width - 132, y, f"[{bloom}]")
                c.drawRightString(width - 102, y, f"[{co}]")
                c.drawRightString(width - 68, y, f"[{po_str}]")
                c.drawRightString(width - 45, y, f"[{marks}]")
                y -= 16

                if q.get("or_choice"):
                    if y < 60:
                        y = new_page()
                    c.setFont("Helvetica-Bold", 9.5)
                    c.setFillColor(colors.HexColor("#0f172a"))
                    c.drawCentredString(width / 2, y, "OR")
                    y -= 15

        c.save()
        buffer.seek(0)
        return buffer.getvalue()
