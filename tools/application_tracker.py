"""SQLite-backed job application tracker."""
import sqlite3
from datetime import date
from config import DATABASE_PATH

STATUSES = ["Interested", "Preparing Application", "Applied",
            "Interview Scheduled", "Rejected", "Selected"]


def _connect():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_database():
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                application_id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_title TEXT NOT NULL,
                company TEXT NOT NULL,
                location TEXT DEFAULT '',
                application_date TEXT DEFAULT '',
                application_url TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Interested',
                interview_date TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)


def manage_applications(action, job_title="", company="", location="", application_date="",
                        application_url="", status="Interested", interview_date="", notes="",
                        application_id=None, search_query=""):
    init_database()
    try:
        with _connect() as conn:
            if action == "add":
                if not job_title.strip() or not company.strip():
                    return {"error": "Job title and company are required to add an application."}
                if status not in STATUSES:
                    return {"error": f"Invalid status. Choose one of: {', '.join(STATUSES)}"}
                duplicate = conn.execute(
                    "SELECT application_id FROM applications WHERE lower(job_title)=lower(?) AND lower(company)=lower(?)",
                    (job_title.strip(), company.strip())
                ).fetchone()
                if duplicate:
                    return {"message": "A similar application already exists.", "application_id": duplicate["application_id"]}
                cursor = conn.execute("""
                    INSERT INTO applications
                    (job_title, company, location, application_date, application_url, status, interview_date, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (job_title.strip(), company.strip(), location.strip(),
                      application_date or date.today().isoformat(), application_url.strip(),
                      status, interview_date.strip(), notes.strip()))
                return {"message": "Application saved.", "application_id": cursor.lastrowid}
            if action in ("list", "search"):
                if action == "search" and search_query.strip():
                    rows = conn.execute("""
                        SELECT * FROM applications
                        WHERE lower(job_title) LIKE ? OR lower(company) LIKE ? OR lower(location) LIKE ?
                        ORDER BY created_at DESC
                    """, tuple([f"%{search_query.lower()}%"] * 3)).fetchall()
                else:
                    rows = conn.execute("SELECT * FROM applications ORDER BY created_at DESC").fetchall()
                return {"applications": [dict(row) for row in rows], "count": len(rows)}
            if action == "update":
                if not application_id:
                    return {"error": "application_id is required for update."}
                if status not in STATUSES:
                    return {"error": f"Invalid status. Choose one of: {', '.join(STATUSES)}"}
                cursor = conn.execute(
                    "UPDATE applications SET status=?, interview_date=?, notes=? WHERE application_id=?",
                    (status, interview_date.strip(), notes.strip(), int(application_id))
                )
                return {"message": "Application updated." if cursor.rowcount else "Application ID not found."}
            if action == "delete":
                if not application_id:
                    return {"error": "application_id is required for delete."}
                cursor = conn.execute("DELETE FROM applications WHERE application_id=?", (int(application_id),))
                return {"message": "Application deleted." if cursor.rowcount else "Application ID not found."}
            return {"error": "Unsupported action. Use add, list, search, update or delete."}
    except sqlite3.Error as exc:
        return {"error": f"Database operation failed: {exc}"}
