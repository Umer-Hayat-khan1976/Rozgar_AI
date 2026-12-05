"""Tool 3: generate_cv

Builds a clean, plain, single-page CV as a PDF (reportlab) and a DOCX (python-docx).

Honesty rule: the CV contains ONLY what the candidate dictionary contains.
The tool never invents summaries, jobs, dates, grades or certifications. If something
important is missing it is listed under "missing_information" so the agent can ask the user.
The target job is used only to put the most relevant skills first.
"""

import re
from datetime import datetime
from xml.sax.saxutils import escape

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer

import config
from tools.job_matcher import SKILL_ALIASES, find_skills_in_text


# ---------------------------------------------------------------- helpers
def _error(message):
    return {"status": "error", "message": message}


def _text(value):
    return str(value).strip() if value is not None else ""


def _as_list(value):
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return list(value)
    return [value]


def _safe_filename(name):
    base = re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_") or "candidate"
    return f"CV_{base}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"


def _order_skills(skills, target_job):
    """Put skills that appear in the target job first (nothing is added or removed)."""
    if not target_job:
        return skills
    wanted = find_skills_in_text(target_job)

    def is_relevant(skill):
        name = str(skill).strip().lower()
        return SKILL_ALIASES.get(name, name) in wanted

    return sorted(skills, key=lambda s: 0 if is_relevant(s) else 1)  # stable sort


def _normalise(candidate, target_job):
    """Turn the flexible input into one predictable structure."""
    include_cgpa = candidate.get("include_cgpa") is True

    education = []
    for item in _as_list(candidate.get("education")):
        if isinstance(item, str):
            education.append({"title": item, "details": ""})
            continue
        degree = _text(item.get("degree"))
        institution = _text(item.get("institution"))
        years = _text(item.get("years") or item.get("dates"))
        title = ", ".join(part for part in (degree, institution) if part)
        details = _text(item.get("details"))
        if include_cgpa and item.get("cgpa"):  # CGPA only when the user asked for it
            details = (details + f" CGPA: {_text(item.get('cgpa'))}").strip()
        education.append({"title": title, "years": years, "details": details})

    experience = []
    for item in _as_list(candidate.get("experience")):
        if isinstance(item, str):
            experience.append({"title": item, "bullets": []})
            continue
        title = ", ".join(p for p in (_text(item.get("title")), _text(item.get("company"))) if p)
        meta = " | ".join(p for p in (_text(item.get("location")), _text(item.get("dates"))) if p)
        experience.append({"title": title, "meta": meta,
                           "bullets": [_text(b) for b in _as_list(item.get("bullets")) if _text(b)]})

    projects = []
    for item in _as_list(candidate.get("projects")):
        if isinstance(item, str):
            projects.append({"title": item, "bullets": []})
            continue
        bullets = [_text(b) for b in _as_list(item.get("bullets")) if _text(b)]
        if item.get("description") and not bullets:
            bullets = [_text(item["description"])]
        tech = _text(item.get("tech") if not isinstance(item.get("tech"), list)
                     else ", ".join(map(str, item["tech"])))
        projects.append({"title": _text(item.get("name")), "tech": tech, "bullets": bullets})

    skills_input = candidate.get("skills")
    skill_groups = []  # list of (label, [skills])
    if isinstance(skills_input, dict):
        for label, items in skills_input.items():
            skill_groups.append((_text(label), _order_skills([_text(s) for s in _as_list(items)], target_job)))
    else:
        flat = [_text(s) for s in _as_list(skills_input) if _text(s)]
        if flat:
            skill_groups.append(("", _order_skills(flat, target_job)))

    contact_parts = [_text(candidate.get("email")), _text(candidate.get("phone")),
                     _text(candidate.get("location"))]
    contact_parts += [_text(link) for link in _as_list(candidate.get("links"))]

    return {
        "name": _text(candidate.get("name")),
        "contact": " | ".join(p for p in contact_parts if p),
        "summary": _text(candidate.get("summary")),
        "education": education,
        "experience": experience,
        "projects": projects,
        "skills": skill_groups,
        "certifications": [_text(c) for c in _as_list(candidate.get("certifications")) if _text(c)],
    }


# ------------------------------------------------------------------ PDF
def _build_pdf(cv, path, base_size):
    name_style = ParagraphStyle("name", fontName="Helvetica-Bold", fontSize=base_size + 8,
                                leading=base_size + 11, alignment=TA_CENTER, spaceAfter=2)
    contact_style = ParagraphStyle("contact", fontName="Helvetica", fontSize=base_size - 0.5,
                                   leading=base_size + 2, alignment=TA_CENTER, spaceAfter=4)
    heading_style = ParagraphStyle("heading", fontName="Helvetica-Bold", fontSize=base_size + 0.5,
                                   leading=base_size + 3, spaceBefore=7, spaceAfter=1)
    body_style = ParagraphStyle("body", fontName="Helvetica", fontSize=base_size, leading=base_size + 2.5)
    bold_style = ParagraphStyle("bold", parent=body_style, fontName="Helvetica-Bold", spaceBefore=2)
    bullet_style = ParagraphStyle("bullet", parent=body_style, leftIndent=12, bulletIndent=2)

    story = [Paragraph(escape(cv["name"]), name_style)]
    if cv["contact"]:
        story.append(Paragraph(escape(cv["contact"]), contact_style))

    def heading(title):
        story.append(Paragraph(title.upper(), heading_style))
        story.append(HRFlowable(width="100%", thickness=0.6, color=colors.black, spaceAfter=3))

    if cv["summary"]:
        heading("Summary")
        story.append(Paragraph(escape(cv["summary"]), body_style))

    if cv["education"]:
        heading("Education")
        for item in cv["education"]:
            line = escape(item["title"]) + (f"  ({escape(item['years'])})" if item.get("years") else "")
            story.append(Paragraph(line, bold_style))
            if item.get("details"):
                story.append(Paragraph(escape(item["details"]), body_style))

    if cv["experience"]:
        heading("Experience")
        for item in cv["experience"]:
            story.append(Paragraph(escape(item["title"]), bold_style))
            if item.get("meta"):
                story.append(Paragraph(escape(item["meta"]), body_style))
            for bullet in item["bullets"]:
                story.append(Paragraph(escape(bullet), bullet_style, bulletText="\u2022"))

    if cv["projects"]:
        heading("Projects")
        for item in cv["projects"]:
            title = escape(item["title"]) + (f" ({escape(item['tech'])})" if item.get("tech") else "")
            story.append(Paragraph(title, bold_style))
            for bullet in item["bullets"]:
                story.append(Paragraph(escape(bullet), bullet_style, bulletText="\u2022"))

    if cv["skills"]:
        heading("Skills")
        for label, items in cv["skills"]:
            joined = escape(", ".join(items))
            story.append(Paragraph(f"<b>{escape(label)}:</b> {joined}" if label else joined, body_style))

    if cv["certifications"]:
        heading("Certifications")
        for cert in cv["certifications"]:
            story.append(Paragraph(escape(cert), bullet_style, bulletText="\u2022"))

    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=0.75 * inch, rightMargin=0.75 * inch,
                            topMargin=0.6 * inch, bottomMargin=0.6 * inch, title=f"CV - {cv['name']}",
                            author=cv["name"])
    doc.build(story)
    return len(PdfReader(str(path)).pages)


def _build_pdf_fitting_one_page(cv, path):
    """Try 10pt, then 9.5pt, then 9pt. Report the page count honestly."""
    pages, used_size = None, None
    for size in (10, 9.5, 9):
        pages = _build_pdf(cv, path, size)
        used_size = size
        if pages == 1:
            break
    return pages, used_size


# ----------------------------------------------------------------- DOCX
def _bottom_border(paragraph):
    props = paragraph._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    for key, value in (("w:val", "single"), ("w:sz", "6"), ("w:space", "1"), ("w:color", "000000")):
        bottom.set(qn(key), value)
    borders.append(bottom)
    props.append(borders)


def _build_docx(cv, path):
    document = Document()
    section = document.sections[0]
    section.page_width, section.page_height = Inches(8.27), Inches(11.69)  # A4
    section.left_margin = section.right_margin = Inches(0.75)
    section.top_margin = section.bottom_margin = Inches(0.6)

    normal = document.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(10)
    normal.paragraph_format.space_after = Pt(0)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")

    def add_line(text, bold=False, size=None, center=False, space_before=0, style=None):
        paragraph = document.add_paragraph(style=style)
        run = paragraph.add_run(text)
        run.bold = bold
        if size:
            run.font.size = Pt(size)
        if center:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_before = Pt(space_before)
        return paragraph

    def heading(title):
        paragraph = add_line(title.upper(), bold=True, size=10.5, space_before=8)
        paragraph.paragraph_format.keep_with_next = True
        _bottom_border(paragraph)

    def bullet(text):
        paragraph = add_line(text, style="List Bullet")
        paragraph.paragraph_format.space_after = Pt(0)

    add_line(cv["name"], bold=True, size=18, center=True)
    if cv["contact"]:
        add_line(cv["contact"], size=9.5, center=True)

    if cv["summary"]:
        heading("Summary")
        add_line(cv["summary"])

    if cv["education"]:
        heading("Education")
        for item in cv["education"]:
            add_line(item["title"] + (f"  ({item['years']})" if item.get("years") else ""),
                     bold=True, space_before=2)
            if item.get("details"):
                add_line(item["details"])

    if cv["experience"]:
        heading("Experience")
        for item in cv["experience"]:
            add_line(item["title"], bold=True, space_before=2)
            if item.get("meta"):
                add_line(item["meta"])
            for text in item["bullets"]:
                bullet(text)

    if cv["projects"]:
        heading("Projects")
        for item in cv["projects"]:
            add_line(item["title"] + (f" ({item['tech']})" if item.get("tech") else ""),
                     bold=True, space_before=2)
            for text in item["bullets"]:
                bullet(text)

    if cv["skills"]:
        heading("Skills")
        for label, items in cv["skills"]:
            paragraph = document.add_paragraph()
            if label:
                paragraph.add_run(f"{label}: ").bold = True
            paragraph.add_run(", ".join(items))

    if cv["certifications"]:
        heading("Certifications")
        for cert in cv["certifications"]:
            bullet(cert)

    document.save(str(path))


# ------------------------------------------------------------ public API
def generate_cv(candidate, target_job=None, output_format="both"):
    """Entry point called by the agent.

    candidate: dict with name, email, phone, location, links, summary, education,
               experience, projects, skills, certifications (all optional except name).
               Set include_cgpa=true only if the user wants grades shown.
    target_job: optional job description text; only used to order skills.
    output_format: 'pdf', 'docx' or 'both' (default).
    """
    if not isinstance(candidate, dict) or not _text(candidate.get("name")):
        return _error("candidate must be an object that includes the candidate's name.")
    if output_format not in ("pdf", "docx", "both"):
        return _error("output_format must be 'pdf', 'docx' or 'both'.")

    cv = _normalise(candidate, target_job)
    if not any((cv["education"], cv["experience"], cv["projects"], cv["skills"])):
        return _error("Not enough content to build a CV. Provide at least education, experience, "
                      "projects or skills. Ask the user for these; do not invent them.")

    missing = []
    if not candidate.get("email"):
        missing.append("email")
    if not candidate.get("phone"):
        missing.append("phone")
    if not cv["summary"]:
        missing.append("summary (optional; only add one the user approves)")
    for needed in ("education", "experience", "skills"):
        if not cv[needed]:
            missing.append(needed)

    config.OUTPUTS_DIR.mkdir(exist_ok=True)
    base = config.OUTPUTS_DIR / _safe_filename(cv["name"])
    files, warnings = {}, []

    try:
        if output_format in ("pdf", "both"):
            pdf_path = base.with_suffix(".pdf")
            pages, size = _build_pdf_fitting_one_page(cv, pdf_path)
            files["pdf"] = pdf_path.name
            if size != 10:
                warnings.append(f"Font size was reduced to {size}pt to fit the page.")
            if pages > 1:
                warnings.append(f"The CV runs to {pages} pages. Consider shortening the content.")
        if output_format in ("docx", "both"):
            docx_path = base.with_suffix(".docx")
            _build_docx(cv, docx_path)
            files["docx"] = docx_path.name
    except OSError as error:
        return _error(f"Could not write the CV file: {error}")

    return {
        "status": "success",
        "message": "CV generated from the information provided. Nothing was added or invented.",
        "files": files,
        "output_folder": "outputs",
        "missing_information": missing,
        "warnings": warnings,
        "cgpa_included": candidate.get("include_cgpa") is True,
        "tailored_to_job": bool(target_job),
    }
