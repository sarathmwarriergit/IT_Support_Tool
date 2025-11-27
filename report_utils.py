# report_utils.py
from typing import Dict
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

def generate_pdf_report(path: str, title: str, sections: Dict[str, str]) -> None:
    """
    Create a simple but readable PDF report with headings and monospaced section text.
    sections = { "Section title": "big text block", ... }
    """
    c = canvas.Canvas(path, pagesize=A4)
    width, height = A4

    # Title
    c.setFont("Helvetica-Bold", 16)
    c.drawString(40, height - 40, title)
    y = height - 70

    for heading, text in sections.items():
        # New page if needed
        if y < 80:
            c.showPage()
            c.setFont("Helvetica-Bold", 16)
            c.drawString(40, height - 40, title + " (cont.)")
            y = height - 70

        # Section heading
        c.setFont("Helvetica-Bold", 12)
        c.drawString(40, y, heading)
        y -= 18

        # Section body
        c.setFont("Courier", 8)  # monospaced for log-like text

        for line in text.splitlines():
            if y < 40:
                c.showPage()
                c.setFont("Helvetica-Bold", 16)
                c.drawString(40, height - 40, title + " (cont.)")
                y = height - 70
                c.setFont("Courier", 8)

            # trim extremely long lines so they don't run off the page
            c.drawString(40, y, line[:160])
            y -= 10

        y -= 12  # extra space between sections

    c.save()