"""RozgarAI: Streamlit interface (modern design).

Design idea: every page is a friendly front door to the SAME agent.
Forms on the pages turn into a natural-language request, the agent decides which tools to
use, and the answer appears in one shared conversation. The Application Tracker page is the
exception: it edits the database directly with ordinary buttons (the agent can also do this
through chat, and both use the same tool and the same data).

All visual styling (colours, fonts, illustrations, CSS) lives in ui.py.

Run:  streamlit run app.py
"""

import json
import re
import uuid
from pathlib import Path

import pandas as pd
import streamlit as st

import config
import ui
from agent import RozgarAgent
from tools.application_tracker import (VALID_STATUSES, delete_all_applications,
                                       get_application_stats, manage_applications)
from tools.career_guidance import ROLES

st.set_page_config(page_title="RozgarAI | Career assistant for Pakistan", page_icon="💼",
                   layout="wide", initial_sidebar_state="auto")

PAGES = ["Dashboard", "Find Jobs", "Analyze My CV", "Job Matching", "Career Roadmap",
         "Interview Preparation", "Application Tracker"]

CITIES = ["Pakistan (any city)", "Islamabad", "Rawalpindi", "Lahore", "Karachi", "Peshawar", "Quetta",
          "Multan", "Faisalabad", "Abbottabad", "Haripur", "Sialkot", "Gujranwala", "Hyderabad", "Remote"]

MIME_TYPES = {".pdf": "application/pdf",
              ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}
FILE_SIGNATURES = {".pdf": b"%PDF", ".docx": b"PK"}  # first bytes of real PDF / DOCX files

AVATARS = {}  # default avatars are used; ui.py recolours them to match the brand
SEARCH_SUFFIX = " Show the source and application link for each result."


# ------------------------------------------------------------------ session state
def init_state():
    defaults = {
        "messages": [],          # what the chat window shows
        "pending_prompt": None,  # (display_text, prompt_for_agent) waiting to be processed
        "cv_files": {},          # saved file name -> original file name (this session only)
        "active_cv": None,
        "seen_uploads": set(),
        "last_jobs": [],         # most recent search_jobs results, for the dashboard
        "flash": None,           # (kind, text) message shown once after a tracker action
        "agent": None,
        "agent_error": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def queue_prompt(prompt, display=None):
    """Ask the agent something. The prompt is processed further down this same run."""
    st.session_state.pending_prompt = (display or prompt, prompt)


def flash(kind, text):
    st.session_state.flash = (kind, text)


def show_flash():
    if st.session_state.flash:
        kind, text = st.session_state.flash
        {"success": st.success, "error": st.error, "warning": st.warning}.get(kind, st.info)(text)
        st.session_state.flash = None


def get_agent():
    """Create the agent on first use. Returns None (and remembers why) if the API key is missing."""
    if st.session_state.agent is None and st.session_state.agent_error is None:
        try:
            st.session_state.agent = RozgarAgent()
        except ValueError as error:
            st.session_state.agent_error = str(error)
    agent = st.session_state.agent
    if agent is not None:
        agent.set_uploaded_files(list(st.session_state.cv_files))
    return agent


def section(title, subtitle=None):
    sub = f"<p>{subtitle}</p>" if subtitle else ""
    st.markdown(f'<div class="rz-section"><h3>{title}</h3>{sub}</div>', unsafe_allow_html=True)


# ------------------------------------------------------------------ CV upload handling
def save_uploaded_cv(uploaded):
    """Validate and store an uploaded CV in uploads/. Returns (saved_name, error_message)."""
    extension = Path(uploaded.name).suffix.lower()
    if extension not in config.ALLOWED_CV_EXTENSIONS:
        return None, "Only PDF and DOCX files are accepted."
    data = uploaded.getvalue()
    if len(data) > config.MAX_UPLOAD_MB * 1024 * 1024:
        return None, f"The file is larger than {config.MAX_UPLOAD_MB} MB."
    if not data.startswith(FILE_SIGNATURES[extension]):
        return None, f"This file does not look like a real {extension[1:].upper()} document."
    safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(uploaded.name).stem)[:40] or "cv"
    saved_name = f"{uuid.uuid4().hex[:8]}_{safe_stem}{extension}"
    (config.UPLOADS_DIR / saved_name).write_bytes(data)
    return saved_name, None


def cv_upload_widget(key):
    """File uploader + 'which CV is active' picker. Returns the active saved file name or None."""
    uploaded = st.file_uploader(f"Upload your CV (PDF or DOCX, up to {config.MAX_UPLOAD_MB} MB)",
                                type=["pdf", "docx"], key=key)
    if uploaded is not None:
        upload_id = getattr(uploaded, "file_id", None) or (uploaded.name, uploaded.size)
        if upload_id not in st.session_state.seen_uploads:
            st.session_state.seen_uploads.add(upload_id)
            saved, error = save_uploaded_cv(uploaded)
            if error:
                st.error(error)
            else:
                st.session_state.cv_files[saved] = uploaded.name
                st.session_state.active_cv = saved

    files = st.session_state.cv_files
    if len(files) > 1:
        st.session_state.active_cv = st.selectbox(
            "CV to use", list(files), index=list(files).index(st.session_state.active_cv),
            format_func=lambda name: files[name], key=f"{key}_picker")
    if st.session_state.active_cv:
        st.caption(f"Using: {files[st.session_state.active_cv]}")
    return st.session_state.active_cv


def remove_my_cvs():
    for saved in list(st.session_state.cv_files):
        (config.UPLOADS_DIR / saved).unlink(missing_ok=True)
    st.session_state.cv_files = {}
    st.session_state.active_cv = None
    st.session_state.seen_uploads = set()


def cv_reference():
    cv = st.session_state.active_cv
    return f"my uploaded CV (file name: {cv})" if cv else None


# ------------------------------------------------------------------ chat rendering
def safe_output_file(name):
    """Return a Path only if it is a real file inside outputs/ (blocks any path tricks)."""
    path = (config.OUTPUTS_DIR / name).resolve()
    if config.OUTPUTS_DIR.resolve() in path.parents and path.is_file():
        return path
    return None


def render_downloads(files, key_prefix):
    shown = [(name, safe_output_file(name)) for name in files]
    shown = [(name, path) for name, path in shown if path]
    if not shown:
        return
    columns = st.columns(len(shown))
    for column, (name, path) in zip(columns, shown):
        column.download_button(f"Download {path.suffix[1:].upper()}", data=path.read_bytes(),
                               file_name=name, mime=MIME_TYPES.get(path.suffix, "application/octet-stream"),
                               key=f"{key_prefix}_{name}")


def render_activity(activity):
    if not activity:
        return
    with st.expander(f"Tool activity ({len(activity)})"):
        for item in activity:
            state = "failed" if item["failed"] else "done"
            st.markdown(f"**{item['name']}**: {state} in {item['seconds']}s")
            st.code(item["input"], language="json")


def render_message(message, index):
    with st.chat_message(message["role"], avatar=AVATARS.get(message["role"])):
        st.markdown(message["content"])
        render_activity(message.get("activity"))
        render_downloads(message.get("files", []), f"dl_{index}")


def render_conversation():
    for index, message in enumerate(st.session_state.messages):
        render_message(message, index)


def summarise_input(tool_input):
    text = json.dumps(tool_input, ensure_ascii=False, indent=1)
    return text if len(text) <= 700 else text[:700] + "\n... (shortened)"


def process_pending():
    """Run the agent on the queued prompt and show its progress live."""
    pending = st.session_state.pending_prompt
    if not pending:
        return
    st.session_state.pending_prompt = None
    display, prompt = pending

    shown = display if len(display) <= 1500 else display[:1500] + "\n\n... (long text shortened here)"
    st.session_state.messages.append({"role": "user", "content": shown})
    with st.chat_message("user", avatar=AVATARS.get("user")):
        st.markdown(shown)

    agent = get_agent()
    with st.chat_message("assistant", avatar=AVATARS.get("assistant")):
        if agent is None:
            text = (f"{st.session_state.agent_error}\n\nAdd your key to the `.env` file and restart the app "
                    "with `streamlit run app.py`.")
            st.error(text)
            st.session_state.messages.append({"role": "assistant", "content": text})
            return

        status_box = st.status("Working on your request...", expanded=True)

        def on_event(kind, text):
            if kind == "tool_start":
                status_box.write(text)

        outcome = agent.run(prompt, on_event=on_event)
        status_box.update(label="Finished" if not outcome["error"] else "Stopped with a problem",
                          state="complete" if not outcome["error"] else "error", expanded=False)

        activity = [{"name": call["name"], "failed": call["failed"], "seconds": call["seconds"],
                     "input": summarise_input(call["input"])} for call in outcome["tool_calls"]]
        files = []
        jobs_changed = False
        for call in outcome["tool_calls"]:
            result = call["result"]
            if not isinstance(result, dict) or result.get("status") != "success":
                continue
            if call["name"] == "generate_cv":
                files.extend(result.get("files", {}).values())
            if call["name"] == "search_jobs":
                st.session_state.last_jobs = result.get("jobs", [])
                jobs_changed = True

        st.markdown(outcome["text"])
        message = {"role": "assistant", "content": outcome["text"], "activity": activity, "files": files}
        st.session_state.messages.append(message)
        render_activity(activity)
        render_downloads(files, f"dl_{len(st.session_state.messages) - 1}")

    if jobs_changed:
        st.rerun()  # redraw the page so the dashboard's "recent job results" table shows the new results


# ------------------------------------------------------------------ pages
def page_dashboard():
    st.markdown(ui.hero(), unsafe_allow_html=True)

    # search card that overlaps the bottom of the hero
    with st.container(key="hero_search"):
        with st.form("dashboard_search"):
            left, right = st.columns([5, 1.3])
            query = left.text_input("What job are you looking for?", label_visibility="collapsed",
                                    placeholder="Entry-level AI Engineer jobs in Islamabad")
            submitted = right.form_submit_button("Search jobs", type="primary")
            if submitted and query.strip():
                queue_prompt(f"Find jobs: {query.strip()}.{SEARCH_SUFFIX}", display=f"Find jobs: {query.strip()}")
        with st.container(key="chips"):
            quick = [("AI Engineer in Islamabad", "Find AI Engineer jobs in Islamabad."),
                     ("Python Developer in Lahore", "Find Python Developer jobs in Lahore."),
                     ("Data Analyst in Karachi", "Find Data Analyst jobs in Karachi."),
                     ("Remote tech jobs", "Find remote technology jobs open to people in Pakistan.")]
            for column, (label, prompt) in zip(st.columns(len(quick)), quick):
                if column.button(label, key=f"chip_{label}"):
                    queue_prompt(prompt + SEARCH_SUFFIX, display=label)

    stats = get_application_stats()
    by_status = stats["by_status"]
    st.markdown(ui.stat_tiles([
        ("Applications saved", stats["total"], "saved"),
        ("Applied", by_status.get("Applied", 0), "applied"),
        ("Interviews scheduled", by_status.get("Interview Scheduled", 0), "interview"),
        ("Selected", by_status.get("Selected", 0), "selected"),
    ]), unsafe_allow_html=True)

    left, right = st.columns(2, gap="large")
    with left:
        with st.container(key="cv_card"):
            st.markdown("### Your CV")
            cv_upload_widget("dashboard_cv")
    with right:
        with st.container(key="next_card"):
            st.markdown("### Suggested next steps")
            suggestions = []
            if st.session_state.active_cv:
                suggestions.append(("Analyze my CV", f"Analyze {cv_reference()}. Identify strengths, weaknesses and "
                                    "missing information, and suggest specific improvements."))
            else:
                st.caption("Upload your CV to unlock CV analysis and job matching.")
            suggestions += [
                ("Roadmap to become a Machine Learning Engineer",
                 "Create a roadmap to become a Machine Learning Engineer."),
                ("Show my pending applications", "Show my job applications that are not yet Rejected or Selected."),
                ("Prepare me for a Python Developer interview",
                 "Help me prepare for a Python Developer interview with a few technical and HR questions."),
            ]
            for number, (label, prompt) in enumerate(suggestions):
                if st.button(label, key=f"suggest_{number}"):
                    queue_prompt(prompt, display=label)

    section("Explore jobs by industry", "Pick an industry to search entry-level openings across Pakistan.")
    for row_start in (0, 3):
        for column, (key, title, blurb, label, prompt) in zip(st.columns(3, gap="medium"),
                                                              ui.INDUSTRIES[row_start:row_start + 3]):
            with column:
                with st.container(key=f"ind_{key}"):
                    st.markdown(ui.industry_card_body(key, title, blurb), unsafe_allow_html=True)
                    if st.button(label, key=f"go_{key}"):
                        queue_prompt(prompt + SEARCH_SUFFIX, display=label)

    section("Recent job results")
    jobs = st.session_state.last_jobs
    if jobs:
        table = pd.DataFrame([{"Title": j["job_title"], "Company": j["company"] or "Not stated",
                               "Location": j["location"] or "Not stated", "Level": j["job_level"],
                               "Source": j["source"], "Link": j["application_url"]} for j in jobs])
        st.dataframe(table, hide_index=True,
                     column_config={"Link": st.column_config.LinkColumn("Link", display_text="Open")})
        st.caption("Results come from a web search and are not verified. Check the posting before you apply.")
    else:
        st.caption("No searches yet. Search above, or pick an industry, and the latest results will appear here.")


def page_find_jobs():
    st.markdown(ui.page_banner("Find jobs", "Search live openings by title, city, level and type. "
                               "Every result shows its source and link.", "search"), unsafe_allow_html=True)
    with st.form("find_jobs_form"):
        title = st.text_input("Job title", placeholder="Python Developer")
        col1, col2, col3 = st.columns(3)
        city = col1.selectbox("Location", CITIES)
        level = col2.selectbox("Experience level", ["Any", "Entry-level", "Mid-level", "Senior"])
        job_type = col3.selectbox("Employment type", ["Any", "Full-time", "Internship", "Contract", "Remote"])
        extra = st.text_input("Anything else? (optional)", placeholder="Salary between PKR 50,000 and 150,000")
        if st.form_submit_button("Search jobs", type="primary"):
            if not title.strip():
                st.warning("Enter a job title to search.")
            else:
                parts = [f"Find {title.strip()} jobs"]
                if job_type != "Any":
                    parts.append(f"({job_type.lower()})")
                if level != "Any":
                    parts.append(f"at {level.lower()} level")
                parts.append("in Pakistan" if city.startswith("Pakistan") else f"in {city}")
                request = " ".join(parts) + "."
                if extra.strip():
                    request += f" Also: {extra.strip()}."
                request += SEARCH_SUFFIX
                queue_prompt(request, display=request)


def page_analyze_cv():
    st.markdown(ui.page_banner("Analyze my CV", "Upload your CV to see its strengths and gaps, then get an "
                               "improved single-page version.", "cv"), unsafe_allow_html=True)
    with st.container(key="cv_card"):
        cv = cv_upload_widget("analyze_cv")
    if not cv:
        st.info("Upload a PDF or DOCX CV to begin.")
        return

    target = st.text_area("Target job description (optional, used to tailor the improved CV)", height=120)
    col1, col2 = st.columns(2)
    if col1.button("Analyze my CV", type="primary"):
        queue_prompt(f"Analyze {cv_reference()}. Identify my strengths and weaknesses, missing information, "
                     "structure and readability problems, and suggest specific improvements. Rewrite any weak "
                     "bullet points professionally without inventing facts.", display="Analyze my CV")
    if col2.button("Create an improved CV"):
        request = (f"Create an improved, single-page CV from {cv_reference()}. Use only facts that are in my CV. "
                   "If important information is missing, tell me what is missing instead of inventing it.")
        if target.strip():
            request += f"\n\nTailor it to this job:\n{target.strip()}"
        queue_prompt(request, display="Create an improved CV" + (" tailored to the job description" if target.strip() else ""))


def page_job_matching():
    st.markdown(ui.page_banner("Job matching", "Paste a job description to see how well your profile fits, "
                               "which skills match and what is missing.", "match"), unsafe_allow_html=True)
    with st.container(key="cv_card"):
        cv = cv_upload_widget("matching_cv")
    profile_text = ""
    if not cv:
        profile_text = st.text_area("No CV? Describe your skills, education and experience instead", height=100)
    title = st.text_input("Job title (optional)")
    description = st.text_area("Paste the full job description", height=220,
                               placeholder="Paste the whole posting for the most accurate result.")
    if st.button("Calculate my match", type="primary"):
        if not description.strip():
            st.warning("Paste the job description first.")
        elif not cv and not profile_text.strip():
            st.warning("Upload your CV or describe your profile first.")
        else:
            who = cv_reference() or f"my profile: {profile_text.strip()}"
            request = (f"Compare {who} against the job description below and calculate my match percentage. "
                       "Show the score breakdown, matching skills, missing skills, and what I should improve. "
                       f"Job title: {title.strip() or 'not given'}.\n\nJob description:\n{description.strip()}")
            queue_prompt(request, display=f"Calculate my match for: {title.strip() or 'the pasted job description'}")


def page_roadmap():
    st.markdown(ui.page_banner("Career roadmap", "Tell us where you want to go. Get a step-by-step plan with "
                               "projects and real learning links.", "roadmap"), unsafe_allow_html=True)
    roles = list(ROLES) + ["Other (type below)"]
    role = st.selectbox("Target career", roles)
    other = st.text_input("Your target career") if role.startswith("Other") else ""
    skills = st.text_input("Skills you already have (comma-separated)", placeholder="Python, SQL, basic machine learning")
    col1, col2 = st.columns(2)
    level = col1.selectbox("Experience level", ["Beginner", "Entry", "Intermediate", "Experienced"])
    months = col2.slider("Months you can give this", 1, 24, 6)
    education = st.text_input("Education (optional)", placeholder="BS Computer Science")
    if st.button("Create my roadmap", type="primary"):
        target = other.strip() if role.startswith("Other") else role
        if not target:
            st.warning("Tell me which career you are aiming for.")
        else:
            request = (f"I want to become a {target}. My current skills: {skills.strip() or 'none listed'}. "
                       f"Experience level: {level.lower()}."
                       + (f" Education: {education.strip()}." if education.strip() else "")
                       + f" I want to reach this goal in {months} months. Create a personalised learning "
                         "roadmap with practical projects, certifications and learning resources.")
            queue_prompt(request, display=f"Create a roadmap to become a {target} in {months} months")


def page_interview():
    st.markdown(ui.page_banner("Interview preparation", "Practise with questions and suggested answers, or run "
                               "a mock interview and get feedback on every answer.", "interview"),
                unsafe_allow_html=True)
    role = st.text_input("Job title", placeholder="Python Developer")
    description = st.text_area("Job description (optional)", height=140)
    kind = st.radio("Focus", ["Technical and HR", "Technical only", "HR only"], horizontal=True)
    use_cv = False
    if st.session_state.active_cv:
        use_cv = st.checkbox("Personalise using my uploaded CV", value=True)
    else:
        st.caption("Upload a CV on the Analyze My CV page if you want questions based on your own background.")

    def context():
        text = f"Role: {role.strip()}."
        if description.strip():
            text += f"\n\nJob description:\n{description.strip()}"
        if use_cv:
            text += f"\n\nPersonalise it using {cv_reference()}."
        return text

    col1, col2 = st.columns(2)
    if col1.button("Get questions and suggested answers", type="primary"):
        if not role.strip():
            st.warning("Enter the job title first.")
        else:
            queue_prompt(f"Prepare me for an interview. Focus: {kind.lower()}. Give questions with suggested "
                         f"answers, point out what I should study, and keep it relevant to employers in "
                         f"Pakistan.\n\n{context()}", display=f"Interview preparation for {role.strip()} ({kind.lower()})")
    if col2.button("Start a mock interview"):
        if not role.strip():
            st.warning("Enter the job title first.")
        else:
            queue_prompt("Run a mock interview with me. Ask ONE question at a time and wait for my answer. After "
                         "each answer, give a score out of 10, what was good, and how to improve, then ask the "
                         f"next question. Focus: {kind.lower()}. Start with question 1.\n\n{context()}",
                         display=f"Start a mock interview for {role.strip()}")
    st.caption("When the mock interview starts, type your answers in the chat box at the bottom of the page.")


def page_tracker():
    st.markdown(ui.page_banner("Application tracker", "Keep every application, interview date and note in one "
                               "place.", "tracker"), unsafe_allow_html=True)
    show_flash()

    stats = get_application_stats()
    icon_for = {"Interested": "interested", "Preparing Application": "preparing", "Applied": "applied",
                "Interview Scheduled": "interview", "Rejected": "rejected", "Selected": "selected"}
    st.markdown(ui.stat_tiles([(status, stats["by_status"].get(status, 0), icon_for[status])
                               for status in VALID_STATUSES], columns=3), unsafe_allow_html=True)

    filter_col, search_col = st.columns([1, 2])
    status_filter = filter_col.selectbox("Status", ["All"] + VALID_STATUSES)
    search_term = search_col.text_input("Search", placeholder="Company, job title, city or notes")

    if search_term.strip():
        result = manage_applications("search", search_term=search_term.strip())
    else:
        result = manage_applications("view")
    if result["status"] == "error":
        st.error(result["message"])
        return
    applications = result["applications"]
    if status_filter != "All":
        applications = [a for a in applications if a["status"] == status_filter]

    if applications:
        table = pd.DataFrame(applications).rename(columns={
            "application_id": "ID", "job_title": "Job title", "company": "Company", "location": "Location",
            "application_date": "Applied on", "application_url": "Link", "status": "Status",
            "interview_date": "Interview", "notes": "Notes"})
        table = table[["ID", "Job title", "Company", "Location", "Applied on", "Status", "Interview", "Link", "Notes"]]
        table = table.fillna("")  # show empty cells as blank instead of "None"
        st.dataframe(table, hide_index=True,
                     column_config={"Link": st.column_config.LinkColumn("Link", display_text="Open")})
    else:
        st.info("No applications to show. Add your first one below, or ask the assistant to save it for you.")

    add_tab, update_tab, delete_tab = st.tabs(["Add", "Update", "Delete"])

    with add_tab:
        with st.form("add_application", clear_on_submit=True):
            col1, col2 = st.columns(2)
            job_title = col1.text_input("Job title")
            company = col2.text_input("Company")
            location = col1.text_input("Location")
            url = col2.text_input("Application link (optional)")
            applied_on = col1.date_input("Application date (optional)", value=None)
            status = col2.selectbox("Status", VALID_STATUSES, index=0)
            interview = col1.date_input("Interview date (optional)", value=None)
            notes = st.text_area("Notes (optional)", height=80)
            if st.form_submit_button("Save application", type="primary"):
                result = manage_applications(
                    "add", job_title=job_title, company=company, location=location,
                    application_url=url, status=status, notes=notes,
                    application_date=applied_on.isoformat() if applied_on else None,
                    interview_date=interview.isoformat() if interview else None)
                if result["status"] == "success":
                    flash("success", "Application saved.")
                    st.rerun()
                elif result["status"] == "duplicate":
                    st.warning("You already saved this job. Use the Update tab to change it.")
                else:
                    st.error(result["message"])

    def record_label(app):
        return f"#{app['application_id']}  {app['job_title']} at {app['company']} ({app['status']})"

    with update_tab:
        if not applications:
            st.caption("Nothing to update yet.")
        else:
            with st.form("update_application"):
                chosen = st.selectbox("Application", applications, format_func=record_label)
                new_status = st.selectbox("New status", VALID_STATUSES,
                                          index=VALID_STATUSES.index(chosen["status"]))
                interview = st.date_input("Interview date (optional)", value=None)
                notes = st.text_area("Replace notes (leave empty to keep the current notes)", height=80)
                if st.form_submit_button("Save changes", type="primary"):
                    changes = {"status": new_status}
                    if interview:
                        changes["interview_date"] = interview.isoformat()
                    if notes.strip():
                        changes["notes"] = notes.strip()
                    result = manage_applications("update", application_id=chosen["application_id"], **changes)
                    if result["status"] == "success":
                        flash("success", "Application updated.")
                        st.rerun()
                    else:
                        st.error(result["message"])

    with delete_tab:
        if applications:
            with st.form("delete_application"):
                chosen = st.selectbox("Application to delete", applications, format_func=record_label)
                sure = st.checkbox("I understand this permanently deletes the record")
                if st.form_submit_button("Delete application"):
                    if not sure:
                        st.warning("Tick the box to confirm.")
                    else:
                        result = manage_applications("delete", application_id=chosen["application_id"], confirmed=True)
                        flash("success" if result["status"] == "success" else "error", result["message"])
                        st.rerun()
        st.markdown("**Delete all of my application records**")
        with st.form("delete_all"):
            sure_all = st.checkbox("I understand this deletes every saved application")
            if st.form_submit_button("Delete everything"):
                if sure_all:
                    result = delete_all_applications()
                    flash("success" if result["status"] == "success" else "error", result["message"])
                    st.rerun()
                else:
                    st.warning("Tick the box to confirm.")


PAGE_FUNCTIONS = {
    "Dashboard": page_dashboard, "Find Jobs": page_find_jobs, "Analyze My CV": page_analyze_cv,
    "Job Matching": page_job_matching, "Career Roadmap": page_roadmap,
    "Interview Preparation": page_interview, "Application Tracker": page_tracker,
}


# ------------------------------------------------------------------ main
def main():
    init_state()
    st.markdown(ui.css(), unsafe_allow_html=True)

    with st.sidebar:
        st.markdown(ui.sidebar_brand(), unsafe_allow_html=True)
        page = st.radio("Navigate", PAGES, label_visibility="collapsed")
        st.divider()
        if st.button("Clear conversation"):
            st.session_state.messages = []
            if st.session_state.agent:
                st.session_state.agent.reset()
        if st.session_state.cv_files and st.button("Remove my uploaded CVs"):
            remove_my_cvs()
            st.rerun()
        st.caption("Your CV is saved only on this computer. When you ask for help with it, its text is sent "
                   "to the Claude API to produce an answer. RozgarAI never applies to jobs or sends emails "
                   "for you.")
        st.markdown(ui.sidebar_footer(), unsafe_allow_html=True)

    # The chat box is read first so a typed message is handled in this same run.
    typed = st.chat_input("Ask about jobs, your CV, interviews or your career")
    if typed:
        queue_prompt(typed)

    PAGE_FUNCTIONS[page]()

    if st.session_state.messages or st.session_state.pending_prompt:
        st.markdown('<div class="rz-chat-title"><h3>Conversation</h3></div>', unsafe_allow_html=True)
        render_conversation()
        process_pending()

    st.markdown(ui.footer(), unsafe_allow_html=True)


main()
