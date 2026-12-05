# RozgarAI

**Your Intelligent Career and Employment Assistant for Pakistan**

RozgarAI is an agentic AI assistant for Pakistani students, fresh graduates and professionals. It searches
for jobs, analyses CVs, estimates how well you match a role, plans your learning, helps you practise
interviews and tracks your applications.

It is a tool-using agent, not a plain chatbot: Claude reads each request, decides which tools are needed,
runs real Python functions, checks their output and then answers. It only reads and assists. It never
submits applications, sends emails or shares your data for you.

## Features and tools

| Feature | Tool | Notes |
|---|---|---|
| Job search | `search_jobs` | Live web search through the Tavily API. Needs a Tavily key. |
| CV analysis | `read_cv` | Reads PDF and DOCX files, then Claude analyses them |
| CV creation | `generate_cv` | Builds a single-page PDF and DOCX from facts you supply; never invents anything |
| Job matching | `match_candidate_to_job` | Transparent score: skills 40%, experience 25%, education 20%, certifications/projects 15% |
| Career guidance | `generate_career_roadmap` | Curated roadmaps with real links for 7 roles |
| Application tracking | `manage_applications` | SQLite: add, view, update, search, delete (after confirmation) |
| Interview preparation | none | Claude does it directly: questions, answers, mock interview, feedback |

## Quick start

You need **Python 3.11 or newer**.

```bash
# 1. Create and activate a virtual environment
python -m venv venv
venv\Scripts\Activate.ps1          # Windows PowerShell
source venv/bin/activate           # macOS / Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create your settings file from the template
copy .env.example .env             # Windows
cp .env.example .env               # macOS / Linux
```

Open `.env` and paste your keys (no quotes, no spaces around `=`):

```text
ANTHROPIC_API_KEY=your_key
TAVILY_API_KEY=your_key
```

- **Anthropic key (required):** console.anthropic.com, section *API Keys*. The API needs prepaid credits.
- **Tavily key (needed for job search only):** tavily.com, free tier is enough. Without it everything else
  still works and job search reports a clear error.
- Optional: set `CLAUDE_MODEL=` in `.env` to use a different Claude model.

```bash
# 4. Run
streamlit run app.py
```

Open the address shown in the terminal (usually http://localhost:8501).

## Using it

Upload your CV on the Dashboard, then use the pages in the sidebar or just type in the chat box:

- *Find five entry-level Python Developer jobs in Islamabad.*
- *Analyze my uploaded CV and identify my weaknesses.*
- *Compare my CV with this job description and calculate my match percentage.* (paste the description)
- *I know Python. Create a roadmap to become a Machine Learning Engineer in 6 months.*
- *Add my application for AI Engineer at ABC Technologies in Islamabad. I applied today.*
- *Show my pending job applications.*

Open **Tool activity** under any answer to see which tools the agent chose. A terminal version is available
with `python agent.py`.

## Design

The interface uses a deep "Margalla green" base with the colours of Pakistani truck art (marigold, vermilion,
turquoise, magenta) as accents. The home page has an original illustration of a dawn over the Margalla hills
with the Faisal Mosque, Islamabad towers, a construction crane and a textile mill, plus six industry cards
(IT, textile, telecom, energy, agriculture, construction) that start a job search with one click.
All artwork is drawn in code (`ui.py`), so it works offline. To use a real photo instead, save it as
`assets/hero.jpg` (or `.png` / `.webp`). To change colours, edit the palette at the top of `ui.py`.

## How it works

```
Streamlit app (app.py) ──► RozgarAgent (agent.py) ──► Claude (Anthropic API)
                                  ▲                          │ asks for a tool
                                  │ tool_result              ▼
                                  └──────── Python function in tools/*.py (max 8 rounds)
```

The request, history and six tool descriptions go to Claude. If Claude asks for tools, the agent runs them,
returns the results, and repeats until Claude gives a final answer. Errors are passed back so the agent can
explain them instead of guessing.

```
RozgarAI/
├── app.py            Streamlit interface (pages and logic)
├── ui.py             design: colours, fonts, CSS, illustrations
├── assets/           optional: put hero.jpg here to use your own banner photo
├── agent.py          system prompt, tool schemas, tool registry, agent loop
├── config.py         settings (model, limits, folders)
├── tools/            one file per tool
├── database/         applications.db is created here on first use
├── uploads/          uploaded CVs (private)
├── outputs/          generated CVs (private)
├── .streamlit/       theme and upload limit
├── requirements.txt
└── .env.example
```

## Honest behaviour

- Job results are web search hits, always labelled unverified. The app never says a vacancy is "currently
  open", and it flags results that are listing pages rather than single postings.
- Generated CVs contain only what your CV or you supplied. CGPA is left out unless you ask for it.
- The match score is an estimate, not an employer's decision. Missing information is not scored as a missing
  qualification; those components are skipped and the weights re-scaled.

## Security and privacy

- Keys stay in `.env` (git-ignored). Uploads are limited to PDF and DOCX up to 5 MB and are checked by content.
- The agent can only read files inside `uploads/`. Database queries are parameterised.
- Deleting records needs confirmation. You can delete all records and remove your uploaded CVs from the app.
- The app runs on your computer, but **the text of your CV is sent to the Anthropic API** when you ask for
  help with it. Never commit `.env`, `uploads/`, `outputs/` or `database/*.db`.

## Limitations

Search results can be outdated or incomplete. Skill matching uses a built-in list of about 120 skills. Scanned
(image-only) PDFs cannot be read. Roadmaps cover seven roles. It is a single-user local app.

## Troubleshooting

| Problem | Fix |
|---|---|
| "ANTHROPIC_API_KEY is missing" | Make sure `.env` is in the project folder and the key has no quotes |
| "model ... not found" | Set `CLAUDE_MODEL` in `.env` to a model your account can use |
| Rate limit or credit error | Wait a minute; check billing in the Anthropic console |
| Job search error | Check `TAVILY_API_KEY` and your Tavily usage |
| `ModuleNotFoundError` | Activate the virtual environment, then run `pip install -r requirements.txt` |
| PowerShell blocks activation | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate again |

## Copyright

(c) 2026 RozgarAI. All rights reserved.
Owner: Engr. Umer Hayat Khan
