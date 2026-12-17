"""Forensic Watermarked PDF Generator for T-40 Exam Center Release."""

import io
import time
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


class PaperWatermarker:
    """Renders official VTU exam PDFs stamped with center code, Dean ID, and Ed25519 preview."""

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

        c.saveState()
        c.setFont("Helvetica-Bold", 42)
        c.setFillColor(colors.Color(0.85, 0.85, 0.85, alpha=0.25))
        c.translate(width / 2, height / 2)
        c.rotate(35)
        c.drawCentredString(0, 0, f"PRASHNAKAVACH SECURE - {college_code}")
        c.drawCentredString(0, -60, f"RELEASED T-40 | {dean_id}")
        c.restoreState()

        c.setStrokeColor(colors.HexColor("#0f172a"))
        c.setLineWidth(1.5)
        c.line(40, height - 40, width - 40, height - 40)
        c.line(40, height - 105, width - 40, height - 105)

        c.setFont("Helvetica-Bold", 12)
        c.drawString(45, height - 55, "VISVESVARAYA TECHNOLOGICAL UNIVERSITY, BELAGAVI")
        c.setFont("Helvetica", 9)
        c.drawString(45, height - 70, f"Autonomous Center: {college_name} (Code: {college_code})")
        c.drawString(
            45,
            height - 83,
            f"Subject: {paper_data.get('course_title', 'Software Project Management')} "
            f"[Code: {paper_data.get('course_code', '21CS51')}]",
        )
        c.setFont("Helvetica-Bold", 9)
        c.drawString(45, height - 97, f"Exam: B.E. 5th Semester | Max Marks: {paper_data.get('max_marks', 100)} | 3 Hours")

        set_type = paper_data.get("set_type", "SET A")
        c.setFont("Helvetica-Bold", 11)
        c.setFillColor(colors.HexColor("#b91c1c") if set_type == "SET B" else colors.HexColor("#0369a1"))
        c.drawRightString(width - 45, height - 55, f"[{set_type}] - CONFIDENTIAL")

        c.setFont("Helvetica", 8)
        c.setFillColor(colors.black)
        c.drawRightString(width - 45, height - 70, f"Release: T-40 ({time.strftime('%H:%M:%S IST')})")
        c.drawRightString(width - 45, height - 83, f"Dean/CoE: {dean_id}")
        c.drawRightString(width - 45, height - 97, f"Sig: {paper_data.get('signature_preview', 'ED25519')[:16]}...")

        y = height - 135
        for section in paper_data.get("sections", []):
            if y < 100:
                c.showPage()
                y = height - 50
            c.setFont("Helvetica-Bold", 10)
            c.setFillColor(colors.HexColor("#0f172a"))
            c.drawString(45, y, section.get("title", "SECTION"))
            y -= 18

            for q in section.get("questions", []):
                if y < 80:
                    c.showPage()
                    y = height - 50
                q_num = q.get("q_no", "")
                q_text = q.get("text", "")
                marks = q.get("marks", 0)
                co = q.get("co", "")
                bloom = q.get("bloom", "")

                c.setFont("Helvetica-Bold", 9)
                c.setFillColor(colors.HexColor("#0f172a"))
                c.drawString(45, y, f"{q_num}.")
                label_width = c.stringWidth(f"{q_num}.", "Helvetica-Bold", 9)
                text_x = max(92, 45 + label_width + 8)

                c.setFont("Helvetica", 9)
                c.setFillColor(colors.black)
                line = ""
                for w in q_text.split(" "):
                    if len(line + " " + w) > 66:
                        c.drawString(text_x, y, line)
                        y -= 13
                        line = w
                    else:
                        line = f"{line} {w}" if line else w
                if line:
                    c.drawString(text_x, y, line)

                c.setFont("Helvetica-Bold", 8)
                c.setFillColor(colors.HexColor("#475569"))
                c.drawRightString(width - 45, y, f"[{marks} M | {co} | {bloom}]")
                y -= 18

                if q.get("or_choice"):
                    c.setFont("Helvetica-Bold", 9)
                    c.setFillColor(colors.HexColor("#b91c1c"))
                    c.drawCentredString(width / 2, y, "--- OR ---")
                    y -= 16

        c.setFont("Helvetica", 7)
        c.setFillColor(colors.HexColor("#64748b"))
        c.drawString(45, 30, f"Forensic Stamp: {college_code}-{dean_id}-{paper_data.get('paper_id', 'PK-2026')}")
        c.drawRightString(width - 45, 30, "PrashnaKavach Just-In-Time Release")
        c.save()
        buffer.seek(0)
        return buffer.getvalue()
