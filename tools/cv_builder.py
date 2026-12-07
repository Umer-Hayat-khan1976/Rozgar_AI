"""Create a clean, editable DOCX CV from candidate information supplied by the user."""
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from config import OUTPUT_DIR


def generate_cv(candidate_information, target_job_description=""):
    if not str(candidate_information).strip():
        return {"error": "Candidate information is required. Upload a CV or provide your details first."}
    try:
        doc = Document()
        section = doc.sections[0]
        section.top_margin = Inches(0.55)
        section.bottom_margin = Inches(0.55)
        styles = doc.styles
        styles["Normal"].font.name = "Aptos"
        styles["Normal"].font.size = Pt(9)
        styles["Normal"].font.color.rgb = RGBColor(35, 48, 43)

        title = doc.add_heading("Professional Curriculum Vitae", 0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title.runs[0].font.color.rgb = RGBColor(11, 61, 54)
        doc.add_paragraph(
            "Draft generated from the candidate information provided. "
            "Review all details before submitting."
        )
        doc.add_heading("Candidate Information", level=1)
        for line in str(candidate_information).splitlines():
            if line.strip():
                doc.add_paragraph(line.strip(), style="List Bullet" if line.strip().startswith(("-", "•")) else "Normal")
        if target_job_description.strip():
            doc.add_heading("Target Role Notes", level=1)
            doc.add_paragraph(
                "This CV draft was prepared with the following target job description in mind. "
                "Check that every highlighted skill and qualification is accurate:"
            )
            doc.add_paragraph(target_job_description[:5000])
        output = OUTPUT_DIR / "RozgarAI_Professional_CV.docx"
        doc.save(output)
        return {"file_path": str(output), "file_name": output.name,
                "message": "CV document created. Review it carefully; no missing qualifications were invented."}
    except Exception as exc:
        return {"error": f"CV generation failed: {exc}"}
