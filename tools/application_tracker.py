"""Tool 6: manage_applications

Stores job applications in a local SQLite database.
Supported operations: add, view, update, search, delete (delete needs confirmation).

Security notes:
- Every query is parameterized (no string-built SQL), so user text cannot inject SQL.
- Nothing is ever deleted unless confirmed=True is passed.
"""

import sqlite3
from datetime import date, datetime

import config

VALID_STATUSES = [
    "Interested",
    "Preparing Application",
    "Applied",
    "Interview Scheduled",
    "Rejected",
    "Selected",
]

_STATUS_LOOKUP = {s.lower(): s for s in VALID_STATUSES}

_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS applications (
    application_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    job_title        TEXT NOT NULL,
    company          TEXT NOT NULL,
    location         TEXT,
    application_date TEXT,
    application_url  TEXT,
    status           TEXT NOT NULL DEFAULT 'Interested',
    interview_date   TEXT,
    notes            TEXT,
    created_at       TEXT NOT NULL
)
"""


# ---------------------------------------------------------------- helpers
def _connect():
    """Open a connection and make sure the table exists."""
    config.DATABASE_DIR.mkdir(exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(_CREATE_TABLE_SQL)
    return conn


def _clean(value):
    """Strip text values; turn empty strings into None."""
    if value is None:
        return None
    value = str(value).strip()
    return value or None


def _normalise_date(value, field_name):
    """Accept YYYY-MM-DD or the word 'today'. Returns (iso_date, error)."""
    value = _clean(value)
    if value is None:
        return None, None
    if value.lower() == "today":
        return date.today().isoformat(), None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date().isoformat(), None
    except ValueError:
        return None, f"{field_name} must be in YYYY-MM-DD format (or 'today'), got '{value}'."


def _normalise_status(value):
    """Match a status case-insensitively. Returns (status, error)."""
    value = _clean(value)
    if value is None:
        return None, None
    status = _STATUS_LOOKUP.get(value.lower())
    if status is None:
        return None, f"Invalid status '{value}'. Valid statuses: {', '.join(VALID_STATUSES)}."
    return status, None


def _valid_url(url):
    return url is None or url.lower().startswith(("http://", "https://"))


def _row_to_dict(row):
    return dict(row) if row else None


def _error(message):
    return {"status": "error", "message": message}


# ------------------------------------------------------------- operations
def _add(conn, args):
    job_title = _clean(args.get("job_title"))
    company = _clean(args.get("company"))
    if not job_title or not company:
        return _error("job_title and company are required to add an application.")

    location = _clean(args.get("location"))
    url = _clean(args.get("application_url"))
    notes = _clean(args.get("notes"))
    if not _valid_url(url):
        return _error("application_url must start with http:// or https://")

    app_date, err = _normalise_date(args.get("application_date"), "application_date")
    if err:
        return _error(err)
    interview_date, err = _normalise_date(args.get("interview_date"), "interview_date")
    if err:
        return _error(err)
    status, err = _normalise_status(args.get("status"))
    if err:
        return _error(err)
    status = status or "Interested"

    # Avoid duplicates: same title + company + location (case-insensitive)
    existing = conn.execute(
        """SELECT * FROM applications
           WHERE lower(job_title) = lower(?) AND lower(company) = lower(?)
             AND lower(COALESCE(location, '')) = lower(?)""",
        (job_title, company, location or ""),
    ).fetchone()
    if existing:
        return {
            "status": "duplicate",
            "message": "An application for this job already exists. Use the 'update' operation to change it.",
            "existing_record": _row_to_dict(existing),
        }

    cursor = conn.execute(
        """INSERT INTO applications
           (job_title, company, location, application_date, application_url,
            status, interview_date, notes, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (job_title, company, location, app_date, url, status, interview_date,
         notes, datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()
    record = conn.execute(
        "SELECT * FROM applications WHERE application_id = ?", (cursor.lastrowid,)
    ).fetchone()
    return {"status": "success", "message": "Application saved.", "record": _row_to_dict(record)}


def _view(conn, args):
    status, err = _normalise_status(args.get("status"))
    if err:
        return _error(err)

    application_id = args.get("application_id")
    if application_id is not None:
        rows = conn.execute(
            "SELECT * FROM applications WHERE application_id = ?", (application_id,)
        ).fetchall()
    elif status:
        rows = conn.execute(
            "SELECT * FROM applications WHERE status = ? ORDER BY application_id DESC", (status,)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM applications ORDER BY application_id DESC").fetchall()

    return {
        "status": "success",
        "count": len(rows),
        "applications": [_row_to_dict(r) for r in rows],
        "message": "No applications found." if not rows else f"Found {len(rows)} application(s).",
    }


def _update(conn, args):
    application_id = args.get("application_id")
    if application_id is None:
        return _error("application_id is required for update. Use 'search' or 'view' to find it first.")

    existing = conn.execute(
        "SELECT * FROM applications WHERE application_id = ?", (application_id,)
    ).fetchone()
    if not existing:
        return _error(f"No application found with id {application_id}.")

    updates = {}
    status, err = _normalise_status(args.get("status"))
    if err:
        return _error(err)
    if status:
        updates["status"] = status

    for field in ("application_date", "interview_date"):
        if args.get(field) is not None:
            value, err = _normalise_date(args.get(field), field)
            if err:
                return _error(err)
            updates[field] = value

    if args.get("application_url") is not None:
        url = _clean(args.get("application_url"))
        if not _valid_url(url):
            return _error("application_url must start with http:// or https://")
        updates["application_url"] = url

    for field in ("job_title", "company", "location", "notes"):
        if args.get(field) is not None:
            updates[field] = _clean(args.get(field))

    if not updates:
        return _error("Nothing to update. Provide status, interview_date, notes, or another field.")

    # Column names come from our own fixed list above, never from user input.
    set_clause = ", ".join(f"{column} = ?" for column in updates)
    conn.execute(
        f"UPDATE applications SET {set_clause} WHERE application_id = ?",
        (*updates.values(), application_id),
    )
    conn.commit()
    record = conn.execute(
        "SELECT * FROM applications WHERE application_id = ?", (application_id,)
    ).fetchone()
    return {"status": "success", "message": "Application updated.", "record": _row_to_dict(record)}


def _search(conn, args):
    term = _clean(args.get("search_term"))
    if not term:
        return _error("search_term is required for search.")
    pattern = f"%{term}%"
    rows = conn.execute(
        """SELECT * FROM applications
           WHERE job_title LIKE ? OR company LIKE ? OR location LIKE ?
              OR notes LIKE ? OR status LIKE ?
           ORDER BY application_id DESC""",
        (pattern, pattern, pattern, pattern, pattern),
    ).fetchall()
    return {
        "status": "success",
        "count": len(rows),
        "applications": [_row_to_dict(r) for r in rows],
        "message": f"No applications match '{term}'." if not rows else f"Found {len(rows)} match(es).",
    }


def _delete(conn, args):
    application_id = args.get("application_id")
    if application_id is None:
        return _error("application_id is required for delete.")

    existing = conn.execute(
        "SELECT * FROM applications WHERE application_id = ?", (application_id,)
    ).fetchone()
    if not existing:
        return _error(f"No application found with id {application_id}.")

    if args.get("confirmed") is not True:
        return {
            "status": "confirmation_required",
            "message": "Deletion is permanent. Ask the user to confirm, then call delete again with confirmed=true.",
            "record_to_delete": _row_to_dict(existing),
        }

    conn.execute("DELETE FROM applications WHERE application_id = ?", (application_id,))
    conn.commit()
    return {"status": "success", "message": f"Application {application_id} deleted."}


_OPERATIONS = {
    "add": _add,
    "view": _view,
    "update": _update,
    "search": _search,
    "delete": _delete,
}


# ------------------------------------------------------------ public API
def manage_applications(operation, **kwargs):
    """Entry point called by the agent.

    operation: 'add' | 'view' | 'update' | 'search' | 'delete'
    kwargs: job_title, company, location, application_date, application_url, status,
            interview_date, notes, application_id, search_term, confirmed
    """
    handler = _OPERATIONS.get(str(operation).strip().lower())
    if handler is None:
        return _error(f"Unknown operation '{operation}'. Use one of: {', '.join(_OPERATIONS)}.")

    try:
        conn = _connect()
        try:
            return handler(conn, kwargs)
        finally:
            conn.close()
    except sqlite3.Error as error:
        return _error(f"Database error: {error}. Check that the database folder is writable.")


def get_application_stats():
    """Counts per status, used by the dashboard (not a Claude tool)."""
    try:
        conn = _connect()
        try:
            rows = conn.execute(
                "SELECT status, COUNT(*) AS total FROM applications GROUP BY status"
            ).fetchall()
        finally:
            conn.close()
    except sqlite3.Error:
        return {"total": 0, "by_status": {}}
    by_status = {row["status"]: row["total"] for row in rows}
    return {"total": sum(by_status.values()), "by_status": by_status}


def delete_all_applications():
    """Lets a user wipe their stored records (used by a UI button, never by Claude)."""
    try:
        conn = _connect()
        try:
            conn.execute("DELETE FROM applications")
            conn.commit()
        finally:
            conn.close()
        return {"status": "success", "message": "All application records deleted."}
    except sqlite3.Error as error:
        return _error(f"Database error: {error}")
