"""Read PDF and DOCX CV files without sending them anywhere automatically."""
from pathlib import Path
from pypdf import PdfReader
from docx import Document


def read_cv(file_path):
    path = Path(file_path)
    if not path.is_file():
        return {"error": "The uploaded CV file could not be found."}
    try:
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            reader = PdfReader(str(path))
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        elif suffix == ".docx":
            doc = Document(str(path))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            tables = []
            for table in doc.tables:
                for row in table.rows:
                    tables.append(" | ".join(cell.text.strip() for cell in row.cells))
            text = "\n".join(paragraphs + tables)
        else:
            return {"error": "Unsupported CV format. Please upload a PDF or DOCX file."}
        text = text.strip()
        if not text:
            return {"error": "No readable text was found. The PDF may be scanned; try a text-based PDF or DOCX."}
        return {"file_name": path.name, "characters": len(text), "cv_text": text}
    except Exception as exc:
        return {"error": f"Could not read this CV: {exc}"}
