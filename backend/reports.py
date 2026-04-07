"""
E-Challan PDF generator using FPDF2.
Produces a professional, government-style traffic violation challan.
"""
import base64
import io
import os
import random
import string
import tempfile
from datetime import datetime, timedelta
from typing import Optional

from fpdf import FPDF
from PIL import Image


# ── Challan number ─────────────────────────────────────────────────────────────

def generate_challan_number() -> str:
    suffix = "".join(random.choices(string.digits, k=10))
    return f"TP{suffix}"


# ── PDF class ──────────────────────────────────────────────────────────────────

class ChallanPDF(FPDF):
    """Custom FPDF subclass with fixed header and footer."""

    _DARK  = (20,  40,  80)
    _RED   = (180,  0,   0)
    _ORANGE= (180, 80,   0)
    _WHITE = (255, 255, 255)
    _LIGHT = (240, 245, 255)
    _GREY  = (100, 100, 100)

    def header(self):
        # Navy banner
        self.set_fill_color(*self._DARK)
        self.rect(0, 0, 210, 36, "F")
        self.set_text_color(*self._WHITE)

        self.set_font("Helvetica", "B", 17)
        self.set_xy(0, 4)
        self.cell(210, 10, "GOVERNMENT OF INDIA", align="C")

        self.set_font("Helvetica", "B", 12)
        self.set_xy(0, 14)
        self.cell(210, 8, "MINISTRY OF ROAD TRANSPORT & HIGHWAYS", align="C")

        self.set_font("Helvetica", "B", 10)
        self.set_xy(0, 23)
        self.cell(210, 8, "ELECTRONIC TRAFFIC VIOLATION CHALLAN  (e-Challan)", align="C")

        self.ln(16)

    def footer(self):
        self.set_y(-18)
        self.set_draw_color(*self._DARK)
        self.line(10, self.get_y(), 200, self.get_y())
        self.set_font("Helvetica", "I", 7)
        self.set_text_color(*self._GREY)
        self.set_x(10)
        self.cell(130, 6,
            "This is a computer-generated document and does not require a signature.",
            align="L")
        self.cell(60, 6,
            f"ANPR Traffic Intelligence  |  Page {self.page_no()}",
            align="R")

    # ── Helpers ────────────────────────────────────────────────────────────────

    def section_header(self, title: str, color):
        self.set_fill_color(*color)
        self.set_text_color(*self._WHITE)
        self.set_font("Helvetica", "B", 11)
        self.cell(190, 9, f"  {title}", fill=True, new_x="LMARGIN", new_y="NEXT")
        self.ln(1)

    def kv_row(self, label: str, value: str, fill_color=(248, 250, 255)):
        self.set_fill_color(*fill_color)
        self.set_text_color(30, 30, 30)
        self.set_font("Helvetica", "", 9)
        self.cell(60, 7, label + ":", fill=True)
        self.set_font("Helvetica", "B", 9)
        self.cell(130, 7, str(value)[:80], fill=True, new_x="LMARGIN", new_y="NEXT")


# ── Generator ──────────────────────────────────────────────────────────────────

def generate_echallan_pdf(
    detection,
    stolen_info=None,
    violation_info=None,
) -> str:
    """
    Build and return a base64-encoded PDF for the given detection.

    Parameters
    ----------
    detection    : Detection ORM object
    stolen_info  : StolenVehicle ORM object or None
    violation_info: Violation ORM object or None
    """
    challan_no = generate_challan_number()
    issued_at  = datetime.utcnow()
    due_date   = issued_at + timedelta(days=30)

    pdf = ChallanPDF(orientation="P", unit="mm", format="A4")
    pdf.set_margins(10, 10, 10)
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    # ── Challan meta row ───────────────────────────────────────────────────────
    pdf.set_fill_color(235, 242, 255)
    pdf.set_text_color(20, 40, 80)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(95, 7, f"Challan No: {challan_no}", fill=True)
    pdf.cell(95, 7, f"Date: {issued_at.strftime('%d %B %Y  %H:%M UTC')}", fill=True,
             new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 9)
    pdf.cell(95, 7, "Issuing Authority: AI Traffic Enforcement Unit", fill=True)
    pdf.cell(95, 7, f"Due Date: {due_date.strftime('%d %B %Y')}", fill=True,
             new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # ── Vehicle details section ────────────────────────────────────────────────
    pdf.section_header("VEHICLE DETAILS", ChallanPDF._DARK)

    # Inline plate crop image (right-aligned thumbnail)
    if detection.plate_crop_b64:
        try:
            img_bytes = base64.b64decode(detection.plate_crop_b64)
            pil_img   = Image.open(io.BytesIO(img_bytes))
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tf:
                pil_img.save(tf.name, "JPEG")
                tmp_path = tf.name
            # Place thumbnail at top-right of section
            pdf.image(tmp_path, x=148, y=pdf.get_y() + 1, w=52, h=22)
            os.unlink(tmp_path)
        except Exception:
            pass

    veh_rows = [
        ("License Plate",          detection.plate),
        ("Vehicle Type",           detection.vehicle_type),
        ("Plate Format Valid",      "Yes ✓" if detection.is_valid_plate else "No (low confidence)"),
        ("Detection Confidence",   f"{detection.detection_conf * 100:.1f}%"),
        ("OCR Confidence",         f"{detection.ocr_conf * 100:.1f}%"),
        ("Hash Lookup Time",       f"{detection.hash_lookup_ns} ns"),
        ("Source",                 detection.source or "upload"),
        ("Detection Timestamp",    issued_at.strftime("%d/%m/%Y  %H:%M:%S UTC")),
    ]
    for i, (lbl, val) in enumerate(veh_rows):
        fill = (248, 250, 255) if i % 2 == 0 else (255, 255, 255)
        pdf.kv_row(lbl, val, fill_color=fill)

    pdf.ln(4)

    # ── Stolen vehicle section ─────────────────────────────────────────────────
    if stolen_info:
        pdf.section_header("⚠  STOLEN VEHICLE ALERT", ChallanPDF._RED)
        stolen_rows = [
            ("Registered Owner",   stolen_info.owner),
            ("Contact Number",     stolen_info.phone  or "N/A"),
            ("Address",            stolen_info.address or "N/A"),
            ("FIR Case ID",        stolen_info.case_id),
            ("Reporting Station",  stolen_info.police_station or "N/A"),
            ("Report Date",        stolen_info.report_date or "N/A"),
        ]
        for i, (lbl, val) in enumerate(stolen_rows):
            fill = (255, 240, 240) if i % 2 == 0 else (255, 248, 248)
            pdf.kv_row(lbl, val, fill_color=fill)
        pdf.ln(4)

    # ── Violation section ──────────────────────────────────────────────────────
    if violation_info:
        pdf.section_header("TRAFFIC VIOLATION DETAILS", ChallanPDF._ORANGE)
        viol_rows = [
            ("Violation Type",  violation_info.type),
            ("Legal Section",   violation_info.section),
            ("Severity",        f"{violation_info.severity} / 10"),
            ("Description",     violation_info.description or "N/A"),
        ]
        for i, (lbl, val) in enumerate(viol_rows):
            fill = (255, 248, 235) if i % 2 == 0 else (255, 252, 245)
            pdf.kv_row(lbl, val, fill_color=fill)

        pdf.ln(3)
        # Fine box
        pdf.set_fill_color(20, 40, 80)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 14)
        pdf.cell(
            190, 14,
            f"  FINE AMOUNT:  Rs. {violation_info.fine_amount:,}"
            f"   |   PAY BY: {due_date.strftime('%d %B %Y')}",
            fill=True, align="C", new_x="LMARGIN", new_y="NEXT",
        )
        pdf.ln(4)

    # ── Payment instructions ───────────────────────────────────────────────────
    pdf.set_fill_color(230, 240, 255)
    pdf.set_text_color(20, 40, 80)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(190, 8, "  PAYMENT INSTRUCTIONS", fill=True, new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(50, 50, 50)
    instructions = [
        f"1.  Pay online at: https://echallan.parivahan.gov.in",
        f"2.  Challan Reference Number: {challan_no}",
        "3.  Payment must be completed within 30 days of this notice.",
        "4.  Late payment attracts an additional penalty of 10% per month.",
        "5.  For disputes, visit the issuing authority with this document and valid ID.",
        "6.  Partial payments are not accepted.  Pay the full amount in one transaction.",
    ]
    for line in instructions:
        pdf.set_x(12)
        pdf.cell(186, 6, line, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(3)

    # ── QR placeholder ─────────────────────────────────────────────────────────
    pdf.set_fill_color(245, 245, 245)
    pdf.rect(10, pdf.get_y(), 35, 35, "F")
    pdf.set_text_color(150, 150, 150)
    pdf.set_font("Helvetica", "I", 7)
    pdf.set_xy(10, pdf.get_y() + 13)
    pdf.cell(35, 6, "QR CODE", align="C")
    pdf.set_xy(10, pdf.get_y() + 6)
    pdf.cell(35, 6, "(payment link)", align="C")

    pdf.set_xy(50, pdf.get_y() - 22)
    pdf.set_text_color(80, 80, 80)
    pdf.set_font("Helvetica", "", 8)
    pdf.cell(150, 5,
        "Scan the QR code or visit echallan.parivahan.gov.in to pay online.",
        new_x="LMARGIN", new_y="NEXT")

    # Serialize
    raw_bytes = bytes(pdf.output())
    return base64.b64encode(raw_bytes).decode()
