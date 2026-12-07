# RozgarAI
**Your Intelligent Career and Employment Assistant for Pakistan**

RozgarAI is a Streamlit-based, Gemini-powered agent that helps job seekers search for vacancies, review CVs, compare a profile with a job description, plan career development, practise interviews and track applications.

## Features
- Gemini native function calling with an iterative tool-use loop
- Grounded web job search through Gemini Google Search
- PDF and DOCX CV extraction
- Editable DOCX CV draft generation
- Transparent profile-to-job matching estimate
- Personalized career roadmap generation
- SQLite application tracker
- Interview preparation through the agent
- Custom responsive Streamlit UI and original vector illustrations

## Architecture
`app.py` provides the Streamlit interface. `agent.py` manages Gemini function declarations, tool selection, execution and responses. The `tools/` package contains the six Python tools. `ui.py` is the supplied visual design module and is retained as provided. SQLite stores application records locally.

## Setup (Windows PowerShell)
```powershell
cd RozgarAI
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```
Open `.env` and add your Gemini API key:
```env
GEMINI_API_KEY=your_real_key_here
GEMINI_MODEL=gemini-2.5-flash
```
Get a key from https://aistudio.google.com/apikey

## Run
```powershell
streamlit run app.py
```

## Google Search grounding
The job search tool uses Gemini's Google Search grounding. It does not require a separate Tavily key. Search results are source-grounded, but job availability can change; always verify on the employer's own page.

## CV privacy
CV files are stored locally in `uploads/`. Application records are stored locally in `database/applications.db`. Do not commit `.env`, CVs, outputs or the database to GitHub. This starter version is intended for one local user. Do not deploy it as a multi-user service without adding authentication and per-user data isolation.

## Tool list
1. `search_jobs`: web-grounded job search
2. `read_cv`: PDF/DOCX text extraction
3. `generate_cv`: editable DOCX creation
4. `match_candidate_to_job`: transparent matching estimate
5. `generate_career_roadmap`: Gemini-generated roadmap
6. `manage_applications`: SQLite add/list/search/update/delete

## Testing checklist
- Search a real role and inspect source URLs.
- Upload a text-based PDF or DOCX and extract its content.
- Compare a CV/profile with a pasted job description.
- Generate a roadmap for a target role.
- Add an application, update its status, then delete only after confirmation.
- Ask the AI Assistant to combine tasks, for example: "Read my CV and compare it with this job description: ..."

## Limitations
- A match percentage is an indicative heuristic, not a hiring probability.
- Scanned/image-only PDFs may not contain extractable text; use OCR before uploading.
- Google Search grounding availability and results depend on Gemini API/model access and the network.
- No applications or emails are submitted automatically.
