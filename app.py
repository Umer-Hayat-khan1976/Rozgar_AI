import json
import streamlit as st
import pandas as pd
from pathlib import Path
from datetime import date
from config import BASE_DIR, GEMINI_API_KEY, MAX_UPLOAD_MB, UPLOAD_DIR, OUTPUT_DIR
import ui
from agent import RozgarAgent
from tools.application_tracker import manage_applications, STATUSES, init_database
from tools.cv_reader import read_cv
from tools.job_matcher import match_candidate_to_job
from tools.job_search import search_jobs
from tools.career_guidance import generate_career_roadmap
from tools.cv_builder import generate_cv

st.set_page_config(page_title="RozgarAI | Career Assistant", page_icon="🇵🇰", layout="wide", initial_sidebar_state="expanded")
st.markdown(ui.css(), unsafe_allow_html=True)
init_database()

def html(content):
    st.markdown(content, unsafe_allow_html=True)

def banner(title, subtitle, spot):
    html(ui.page_banner(title, subtitle, spot))

def save_upload(uploaded):
    if uploaded is None:
        return None
    suffix = Path(uploaded.name).suffix.lower()
    if suffix not in [".pdf", ".docx"]:
        st.error("Please upload a PDF or DOCX file.")
        return None
    if uploaded.size > MAX_UPLOAD_MB * 1024 * 1024:
        st.error(f"File is too large. Maximum size is {MAX_UPLOAD_MB} MB.")
        return None
    safe_name = f"current_cv{suffix}"
    path = UPLOAD_DIR / safe_name
    path.write_bytes(uploaded.getvalue())
    return str(path)

def tracker_rows():
    result = manage_applications("list")
    return result.get("applications", [])

# Sidebar navigation
with st.sidebar:
    html(ui.sidebar_brand())
    page = st.radio(
        "Navigation",
        ["Dashboard", "Find Jobs", "Analyze My CV", "Job Matching", "Career Roadmap",
         "Interview Preparation", "Application Tracker", "AI Assistant"],
        label_visibility="collapsed",
        key="navigation",
    )
    st.divider()
    st.markdown("**Your CV**")
    cv_upload = st.file_uploader("Upload PDF or DOCX", type=["pdf", "docx"], key="global_cv_upload")
    if cv_upload:
        cv_path = save_upload(cv_upload)
        if cv_path:
            st.session_state["cv_path"] = cv_path
            st.success("CV ready for analysis")
    st.caption("Your CV stays in this app's local uploads folder.")
    st.divider()
    if not GEMINI_API_KEY:
        st.warning("Gemini API key is not configured.")
    else:
        st.caption("Gemini connection: API key detected")
    html(ui.sidebar_footer())

cv_path = st.session_state.get("cv_path")
if cv_upload and cv_path:
    pass

def show_job_results(result):
    if result.get("error"):
        st.error(result["error"])
        return
    st.markdown(result.get("results", "No results returned."))
    if result.get("sources"):
        st.markdown("**Grounding sources**")
        for source in result["sources"]:
            st.markdown(f"- [{source['title']}]({source['url']})")
    st.caption(result.get("notice", "Verify details on the employer's official page."))

def agent_reply(prompt):
    if not GEMINI_API_KEY:
        st.error("Add GEMINI_API_KEY to .env and restart RozgarAI.")
        return
    try:
        agent = RozgarAgent(cv_path=st.session_state.get("cv_path"))
        result = agent.run(prompt, st.session_state.get("agent_history", []))
        st.session_state["agent_history"] = result["history"]
        for item in result.get("activity", []):
            st.caption(f"Tool used: {item['tool']}")
        st.markdown(result["response"])
    except Exception as exc:
        st.error(f"Agent could not run: {exc}")

if page == "Dashboard":
    html(ui.hero())
    with st.container(key="hero_search"):
        with st.form("dashboard_search"):
            q1, q2, q3 = st.columns([3, 1.3, 1.2])
            with q1:
                role = st.text_input("What role are you looking for?", placeholder="e.g. Python Developer, AI Engineer")
            with q2:
                city = st.selectbox("Location", ["Pakistan", "Islamabad", "Rawalpindi", "Lahore", "Karachi", "Peshawar", "Abbottabad", "Haripur", "Remote"])
            with q3:
                level = st.selectbox("Experience", ["Any", "Internship", "Entry-level", "Mid-level", "Senior"])
            submitted = st.form_submit_button("Search opportunities", type="primary")
        if submitted and role.strip():
            st.session_state["quick_job_query"] = (role, city, level)
            st.session_state["navigation"] = "Find Jobs"
            st.rerun()
    apps = tracker_rows()
    counts = {s: sum(1 for a in apps if a["status"] == s) for s in STATUSES}
    html('<div class="rz-section"><h3>Your job search at a glance</h3><p>Keep your next career move organised.</p></div>')
    html(ui.stat_tiles([
        ("Saved / interested", counts["Interested"], "interested"),
        ("Applications sent", counts["Applied"], "applied"),
        ("Interviews", counts["Interview Scheduled"], "interview"),
        ("Selected", counts["Selected"], "selected"),
    ]))
    html('<div class="rz-section"><h3>Explore opportunities by industry</h3><p>Choose a sector to start a focused search.</p></div>')
    for row in [ui.INDUSTRIES[:3], ui.INDUSTRIES[3:]]:
        cols = st.columns(3)
        for col, item in zip(cols, row):
            key, title, blurb, button, query = item
            with col:
                with st.container(key=f"ind_{key}"):
                    html(ui.industry_card_body(key, title, blurb))
                    if st.button(button, key=f"industry_btn_{key}", use_container_width=True):
                        st.session_state["industry_query"] = query
                        st.session_state["navigation"] = "Find Jobs"
                        st.rerun()
    html('<div class="rz-section"><h3>Start with RozgarAI</h3><p>Ask for help with a job search, your CV or interview preparation.</p></div>')
    prompts = ["Find Python Developer jobs in Islamabad", "Review my CV and identify weaknesses", "Create a six-month AI Engineer roadmap"]
    cols = st.columns(3)
    for col, prompt in zip(cols, prompts):
        with col:
            if st.button(prompt, use_container_width=True):
                st.session_state["suggested_prompt"] = prompt
                st.session_state["navigation"] = "AI Assistant"
                st.rerun()

elif page == "Find Jobs":
    banner("Find your next opportunity", "Search job openings across Pakistan with source links and grounded search results.", "search")
    default = st.session_state.pop("quick_job_query", ("", "Pakistan", "Any"))
    industry = st.session_state.pop("industry_query", "")
    with st.form("job_search_form"):
        role = st.text_input("Job title or keywords", value=industry or default[0], placeholder="e.g. AI Engineer, Network Engineer")
        c1, c2, c3 = st.columns(3)
        with c1: location = st.selectbox("Location", ["Pakistan", "Islamabad", "Rawalpindi", "Lahore", "Karachi", "Peshawar", "Abbottabad", "Haripur", "Remote"], index=["Pakistan", "Islamabad", "Rawalpindi", "Lahore", "Karachi", "Peshawar", "Abbottabad", "Haripur", "Remote"].index(default[1]) if default[1] in ["Pakistan", "Islamabad", "Rawalpindi", "Lahore", "Karachi", "Peshawar", "Abbottabad", "Haripur", "Remote"] else 0)
        with c2: level = st.selectbox("Experience level", ["Any", "Internship", "Entry-level", "Mid-level", "Senior"], index=["Any", "Internship", "Entry-level", "Mid-level", "Senior"].index(default[2]) if default[2] in ["Any", "Internship", "Entry-level", "Mid-level", "Senior"] else 0)
        with c3: employment = st.selectbox("Employment type", ["Any", "Full-time", "Part-time", "Contract", "Internship", "Remote"])
        go = st.form_submit_button("Search jobs", type="primary")
    if go and role.strip():
        with st.status("Searching public job sources...", expanded=True) as status:
            st.write("Using Gemini Google Search grounding to look for real vacancies.")
            result = search_jobs(role, location, level, employment)
            status.update(label="Search completed", state="complete")
        st.session_state["last_job_results"] = result
    if st.session_state.get("last_job_results"):
        show_job_results(st.session_state["last_job_results"])
    else:
        st.info("Enter a role and search. Results are web-grounded, but always verify the vacancy on the employer's site.")

elif page == "Analyze My CV":
    banner("Understand your CV", "Get a clear review of your experience, skills, projects and presentation.", "cv")
    if cv_path:
        result = read_cv(cv_path)
        if result.get("error"):
            st.error(result["error"])
        else:
            st.success(f"Read {result['file_name']} ({result['characters']:,} characters).")
            with st.expander("Extracted CV text", expanded=False):
                st.text(result["cv_text"])
            if st.button("Analyze my CV with Gemini", type="primary"):
                with st.spinner("Reviewing your CV..."):
                    agent_reply("Analyze my uploaded CV. Identify strengths, weaknesses, missing information, and specific improvements. Do not invent facts.")
            if st.button("Create an editable CV draft"):
                draft = generate_cv(result["cv_text"])
                if draft.get("file_path"):
                    st.success(draft["message"])
                    st.download_button("Download CV draft (.docx)", Path(draft["file_path"]).read_bytes(), file_name=draft["file_name"])
                else:
                    st.error(draft.get("error"))
    else:
        st.info("Upload your CV using the left sidebar to begin.")

elif page == "Job Matching":
    banner("Check your job match", "Compare a candidate profile with a job description using a transparent estimate.", "match")
    profile_text = ""
    if cv_path:
        cv_result = read_cv(cv_path)
        if not cv_result.get("error"):
            profile_text = cv_result["cv_text"]
            st.success("Using your uploaded CV as the candidate profile.")
    profile = st.text_area("Candidate profile", value=profile_text, height=180, placeholder="Paste your CV/profile here if you have not uploaded one.")
    jd = st.text_area("Job description", height=220, placeholder="Paste the complete job description here...")
    if st.button("Calculate match", type="primary"):
        result = match_candidate_to_job(profile, jd)
        if result.get("error"):
            st.error(result["error"])
        else:
            st.metric("Indicative profile match", f"{result['match_percentage']}%")
            st.progress(result["match_percentage"] / 100)
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**Matching skills**")
                st.write(", ".join(result["matching_skills"]) or "No matching skill terms detected.")
            with c2:
                st.markdown("**Missing or unmentioned skills**")
                st.write(", ".join(result["missing_or_unmentioned_skills"]) or "No gaps detected in the tracked terms.")
            st.json(result["scoring"])
            st.info(result["assessment"] + " " + result["important"])

elif page == "Career Roadmap":
    banner("Plan your next career step", "Build a practical learning sequence around your current skills and target role.", "roadmap")
    with st.form("roadmap_form"):
        target = st.text_input("Target career", placeholder="e.g. AI Engineer")
        skills = st.text_area("Current skills", placeholder="e.g. Python, basic ML, SQL")
        education = st.text_input("Education", placeholder="e.g. BS Computer Systems Engineering")
        level = st.selectbox("Experience level", ["Beginner", "Student", "Fresh graduate", "Junior", "Experienced"])
        submitted = st.form_submit_button("Generate my roadmap", type="primary")
    if submitted:
        with st.spinner("Building your career roadmap..."):
            result = generate_career_roadmap(skills, education, target, level)
        if result.get("error"): st.error(result["error"])
        else: st.markdown(result["roadmap"])

elif page == "Interview Preparation":
    banner("Prepare with confidence", "Practise technical and HR questions tailored to the role you want.", "interview")
    role = st.text_input("Target job title", placeholder="e.g. Junior Python Developer")
    jd = st.text_area("Job description (optional)", height=140)
    mode = st.selectbox("Preparation type", ["Technical questions", "HR questions", "Mixed mock interview", "Evaluate my answer"])
    answer = st.text_area("Your answer (for evaluation only)", height=120) if mode == "Evaluate my answer" else ""
    if st.button("Prepare interview", type="primary") and role.strip():
        prompt = f"Prepare me for {role}. Type: {mode}. Job description: {jd}. My answer to evaluate: {answer}. Give realistic Pakistan-market interview practice, suggested answers and improvement tips."
        agent_reply(prompt)

elif page == "Application Tracker":
    banner("Track every application", "Save job details, update progress and keep interview dates in one place.", "match")
    with st.expander("Add a job application", expanded=True):
        with st.form("add_application"):
            c1, c2 = st.columns(2)
            with c1:
                title = st.text_input("Job title *")
                company = st.text_input("Company *")
                location = st.text_input("Location")
                app_date = st.date_input("Application date", value=date.today())
            with c2:
                url = st.text_input("Application URL")
                status = st.selectbox("Status", STATUSES)
                interview_date = st.text_input("Interview date (optional)", placeholder="YYYY-MM-DD")
                notes = st.text_area("Notes")
            add = st.form_submit_button("Save application", type="primary")
        if add:
            result = manage_applications("add", title, company, location, app_date.isoformat(), url, status, interview_date, notes)
            if result.get("error"): st.error(result["error"])
            else: st.success(result["message"])
    records = tracker_rows()
    st.markdown(f"### Your applications ({len(records)})")
    if records:
        df = pd.DataFrame(records)
        st.dataframe(df.drop(columns=["created_at"], errors="ignore"), use_container_width=True, hide_index=True)
        with st.expander("Update or delete a record"):
            ids = [r["application_id"] for r in records]
            selected_id = st.selectbox("Application ID", ids)
            selected = next(r for r in records if r["application_id"] == selected_id)
            new_status = st.selectbox("New status", STATUSES, index=STATUSES.index(selected["status"]))
            new_interview = st.text_input("Interview date", value=selected["interview_date"] or "")
            new_notes = st.text_area("Notes", value=selected["notes"] or "")
            if st.button("Update application"):
                result = manage_applications("update", application_id=selected_id, status=new_status, interview_date=new_interview, notes=new_notes)
                st.success(result["message"]); st.rerun()
            confirm_delete = st.checkbox("I confirm that I want to permanently delete this record.")
            if st.button("Delete application", disabled=not confirm_delete):
                result = manage_applications("delete", application_id=selected_id)
                st.success(result["message"]); st.rerun()
    else:
        st.info("No applications saved yet. Add your first application above.")

elif page == "AI Assistant":
    banner("Talk to RozgarAI", "Ask naturally. RozgarAI decides which tools to use and reports the actions it took.", "roadmap")
    if "chat_messages" not in st.session_state:
        st.session_state["chat_messages"] = []
    suggested = st.session_state.pop("suggested_prompt", "")
    for message in st.session_state["chat_messages"]:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    if suggested:
        st.info(f"Suggested prompt: {suggested}")
    prompt = st.chat_input("Ask about jobs, your CV, career plans or applications...")
    if suggested and not prompt:
        prompt = suggested
    if prompt:
        st.session_state["chat_messages"].append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("RozgarAI is planning and using tools where needed..."):
                if not GEMINI_API_KEY:
                    answer = "Gemini API key is missing. Add GEMINI_API_KEY to your .env file."
                else:
                    try:
                        agent = RozgarAgent(cv_path=st.session_state.get("cv_path"))
                        result = agent.run(prompt, st.session_state.get("agent_history", []))
                        st.session_state["agent_history"] = result["history"]
                        for item in result.get("activity", []):
                            st.caption(f"Used tool: {item['tool']}")
                        answer = result["response"]
                    except Exception as exc:
                        answer = f"Agent error: {exc}"
                st.markdown(answer)
        st.session_state["chat_messages"].append({"role": "assistant", "content": answer})

html(ui.footer())
