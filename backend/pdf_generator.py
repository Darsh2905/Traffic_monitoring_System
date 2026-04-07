import os
import tempfile
import base64
from io import BytesIO
from fpdf import FPDF
from datetime import datetime

class ChallanPDF(FPDF):
    def header(self):
        self.set_font("helvetica", "B", 18)
        self.set_text_color(26, 32, 44)
        self.cell(0, 10, "OFFICIAL TRAFFIC e-CHALLAN", new_x="LMARGIN", new_y="NEXT", align="C")
        self.set_font("helvetica", "I", 10)
        self.set_text_color(160, 174, 192)
        self.cell(0, 6, "Automated Number Plate Recognition System", new_x="LMARGIN", new_y="NEXT", align="C")
        self.ln(10)

    def footer(self):
        self.set_y(-15)
        self.set_font("helvetica", "I", 8)
        self.set_text_color(160, 174, 192)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")

def generate_pdf_b64(challan_no: str, det: dict, viol: dict, stolen: dict = None) -> str:
    pdf = ChallanPDF()
    pdf.add_page()
    
    # 1. Info block
    pdf.set_font("helvetica", "B", 12)
    pdf.set_text_color(45, 55, 72)
    pdf.cell(100, 8, f"Challan Number: {challan_no}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(100, 8, f"Issued Date: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    # 2. Vehicle Details
    pdf.set_font("helvetica", "B", 14)
    pdf.set_fill_color(240, 244, 248)
    pdf.cell(0, 10, "Vehicle Information", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("helvetica", "", 11)
    
    pdf.cell(50, 8, "License Plate:", ln=0)
    pdf.set_font("helvetica", "B", 12)
    pdf.cell(0, 8, det.get("plate", "UNKNOWN"), new_x="LMARGIN", new_y="NEXT")
    
    pdf.set_font("helvetica", "", 11)
    pdf.cell(50, 8, "Vehicle Class:", ln=0)
    pdf.cell(0, 8, det.get("vehicle_type", "Unknown"), new_x="LMARGIN", new_y="NEXT")
    
    pdf.cell(50, 8, "Country / Format:", ln=0)
    pdf.cell(0, 8, det.get("country_name", "Unknown Format"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    # 3. Violation Details
    pdf.set_font("helvetica", "B", 14)
    if stolen:
        pdf.set_fill_color(254, 226, 226) # Redish
        pdf.cell(0, 10, "CRITICAL: STOLEN VEHICLE ALERT", fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("helvetica", "", 11)
        pdf.cell(50, 8, "Owner / FIR:", ln=0)
        pdf.cell(0, 8, f"{stolen.get('owner')} | Case: {stolen.get('case_id')}", new_x="LMARGIN", new_y="NEXT")
    else:
        pdf.set_fill_color(255, 237, 213) # Orange
        pdf.cell(0, 10, "Violation & Penalty", fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("helvetica", "", 11)
        pdf.cell(50, 8, "Infraction:", ln=0)
        pdf.set_text_color(220, 38, 38)
        pdf.cell(0, 8, viol.get("type", "Traffic Violation"), new_x="LMARGIN", new_y="NEXT")
        
        pdf.set_text_color(45, 55, 72)
        pdf.cell(50, 8, "Legal Section:", ln=0)
        pdf.cell(0, 8, viol.get("section", "N/A"), new_x="LMARGIN", new_y="NEXT")
        
        pdf.cell(50, 8, "Fine Amount:", ln=0)
        pdf.set_font("helvetica", "B", 12)
        pdf.cell(0, 8, f"INR {viol.get('fine_amount', 0)}", new_x="LMARGIN", new_y="NEXT")
        
    pdf.ln(10)

    # 4. Image Evidence
    pdf.set_font("helvetica", "B", 14)
    pdf.set_fill_color(240, 244, 248)
    pdf.cell(0, 10, "Captured Evidence (Plate Crop)", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)
    
    b64_img = det.get("plate_crop_b64")
    if b64_img:
        try:
            img_data = base64.b64decode(b64_img)
            with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp:
                tmp.write(img_data)
                tmp_path = tmp.name
            
            pdf.image(tmp_path, x=10, w=50)
            os.remove(tmp_path)
        except Exception:
            pdf.set_font("helvetica", "I", 10)
            pdf.cell(0, 10, "[Image Data Corrupted]", new_x="LMARGIN", new_y="NEXT")
    else:
        pdf.set_font("helvetica", "I", 10)
        pdf.cell(0, 10, "[No image evidence attached]", new_x="LMARGIN", new_y="NEXT")
        
    # Generate Output
    pdf_bytes = pdf.output()
    return base64.b64encode(pdf_bytes).decode('utf-8')
