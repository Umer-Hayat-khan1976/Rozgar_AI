"""Tool 2: read_cv

Reads an uploaded CV (PDF or DOCX), extracts the text, and splits it into sections
(education, experience, skills, projects, certifications...).

The section splitting is a simple heading-based heuristic. It will not be perfect for
every CV layout, so the full text is also returned and Claude does the deeper analysis.

Security: only files inside the uploads/ folder can be read, so a prompt can never
make the agent read arbitrary files from the computer.
"""

import re
from pathlib import Path

from docx import Document
from pypdf import PdfReader
from pypdf.errors import PdfReadError

import config

MAX_TEXT_CHARS = 15000  # keeps the tool result a reasonable size for Claude

# heading text (lowercase) -> section key
SECTION_HEADINGS = {
    "summary": "summary", "professional summary": "summary", "profile": "summary",
    "objective": "summary", "career objective": "summary", "about me": "summary",
    "education": "education", "academic background": "education",
    "academic qualifications": "education", "qualifications": "education",
    "experience": "experience", "work experience": "experience",
    "professional experience": "experience", "employment history": "experience",
    "employment": "experience", "internships": "experience", "work history": "experience",
    "skills": "skills", "technical skills": "skills", "key skills": "skills",
    "core competencies": "skills", "skills and tools": "skills", "tools and technologies": "skills",
    "projects": "projects", "academic projects": "projects", "personal projects": "projects",
    "key projects": "projects", "selected projects": "projects",
    "certifications": "certifications", "certificates": "certifications",
    "courses": "certifications", "training": "certifications",
    "licenses and certifications": "certifications", "courses and certifications": "certifications",
    "achievements": "achievements", "awards": "achievements", "honors": "achievements",
    "honors and awards": "achievements",
    "leadership": "other", "leadership and activities": "other", "extracurricular": "other",
    "extracurricular activities": "other", "volunteering": "other", "volunteer experience": "other",
    "publications": "other", "languages": "other", "interests": "other", "references": "other",
}

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?:\+?92|0)[\s-]?3\d{2}[\s-]?\d{7}|\+?\d[\d\s().-]{8,}\d")


def _error(message):
    return {"status": "error", "message": message}


def _resolve_path(file_path):
    """Return (Path, error). Only files inside uploads/ are allowed."""
    path = Path(str(file_path))
    if not path.is_absolute():
        path = config.UPLOADS_DIR / path
    path = path.resolve()
    uploads = config.UPLOADS_DIR.resolve()
    if uploads not in path.parents:
        return None, "For security, CV files must be inside the uploads folder."
    if not path.exists() or not path.is_file():
        return None, f"File not found: {path.name}. Ask the user to upload their CV again."
    return path, None


def _extract_pdf(path):
    try:
        reader = PdfReader(str(path))
        if reader.is_encrypted:
            return None, 0, "The PDF is password-protected. Ask the user to upload an unlocked copy."
        pages = [(page.extract_text() or "") for page in reader.pages]
        return "\n".join(pages), len(reader.pages), None
    except PdfReadError as error:
        return None, 0, f"The PDF appears to be corrupted or invalid ({error})."
    except Exception as error:  # pypdf can raise several different errors
        return None, 0, f"Could not read the PDF: {error}"


def _extract_docx(path):
    try:
        document = Document(str(path))
    except Exception as error:
        return None, 0, f"Could not open the DOCX file ({error}). It may be corrupted."
    lines = [p.text for p in document.paragraphs]
    # CVs often put content in tables, so read those too
    for table in document.tables:
        for row in table.rows:
            seen = set()
            for cell in row.cells:
                if cell._tc not in seen:  # merged cells repeat; skip duplicates
                    seen.add(cell._tc)
                    lines.append(cell.text)
    return "\n".join(lines), None, None


def _heading_key(line):
    """If a line looks like a section heading, return its section key."""
    cleaned = re.sub(r"[^a-zA-Z& ]", " ", line).strip().lower()
    cleaned = re.sub(r"\s+", " ", cleaned).replace("&", "and")
    if len(cleaned) > 40 or not cleaned:
        return None
    return SECTION_HEADINGS.get(cleaned)


def _split_sections(text):
    sections = {}
    current = "header"
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        key = _heading_key(line)
        if key:
            current = key
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)
    return {key: "\n".join(lines) for key, lines in sections.items() if lines}


def _guess_name(text):
    """The name is almost always the first line. If the PDF merged the name and contact
    details into one line, keep only the leading words before an email, number or '|'."""
    for line in text.splitlines()[:5]:
        line = line.strip()
        if not line or _heading_key(line):
            continue
        words = []
        for token in line.split():
            if any(ch.isdigit() for ch in token) or any(ch in token for ch in "@|+/:,"):
                break
            words.append(token)
        candidate = " ".join(words)
        if 2 <= len(words) <= 5 and len(candidate) <= 50 and re.fullmatch(r"[A-Za-z.'\- ]+", candidate):
            return candidate
    return None


def _parse_skills(skills_text):
    skills = []
    for line in skills_text.splitlines():
        if ":" in line:
            line = line.split(":", 1)[1]  # drop labels like "Programming:"
        for item in re.split(r"[,;|•·●▪\u2022]", line):
            item = item.strip(" -–*\t")
            if 1 < len(item) <= 40:
                skills.append(item)
    seen, unique = set(), []
    for skill in skills:
        if skill.lower() not in seen:
            seen.add(skill.lower())
            unique.append(skill)
    return unique


def read_cv(file_path):
    """Entry point called by the agent. Returns a dict (never raises)."""
    path, error = _resolve_path(file_path)
    if error:
        return _error(error)

    extension = path.suffix.lower()
    if extension not in config.ALLOWED_CV_EXTENSIONS:
        return _error(f"Unsupported file type '{extension}'. Please upload a PDF or DOCX file.")

    size_mb = path.stat().st_size / (1024 * 1024)
    if size_mb > config.MAX_UPLOAD_MB:
        return _error(f"File is {size_mb:.1f} MB; the limit is {config.MAX_UPLOAD_MB} MB.")

    if extension == ".pdf":
        text, page_count, error = _extract_pdf(path)
    else:
        text, page_count, error = _extract_docx(path)
    if error:
        return _error(error)

    text = (text or "").strip()
    if len(text) < 50:
        return _error("Almost no text could be extracted. The file may be a scanned image. "
                      "Ask the user for a text-based PDF or a DOCX version.")

    sections = _split_sections(text)
    email = EMAIL_RE.search(text)
    phone = PHONE_RE.search(text)

    expected = ["education", "experience", "skills", "projects", "certifications"]
    missing_sections = [name for name in expected if name not in sections]
    warnings = []
    if not email:
        warnings.append("No email address found.")
    if not phone:
        warnings.append("No phone number found.")
    if "summary" not in sections:
        warnings.append("No summary/objective section found.")

    return {
        "status": "success",
        "file": path.name,
        "page_count": page_count,
        "word_count": len(text.split()),
        "candidate_name": _guess_name(text),
        "email": email.group(0) if email else None,
        "phone": phone.group(0).strip() if phone else None,
        "sections": sections,
        "skills_list": _parse_skills(sections.get("skills", "")),
        "sections_not_found": missing_sections,
        "warnings": warnings,
        "note": "Sections are detected from headings and may be imperfect; check raw_text if a "
                "section looks missing.",
        "raw_text": text[:MAX_TEXT_CHARS],
        "raw_text_truncated": len(text) > MAX_TEXT_CHARS,
    }
