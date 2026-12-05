"""RozgarAI agent: Claude native tool calling with an iterative tool-use loop.

How it works (the whole idea in five lines):
  1. We send Claude the conversation + a list of tool descriptions (TOOLS).
  2. Claude either answers (stop_reason == "end_turn") or asks for tools (stop_reason == "tool_use").
  3. For each tool request we run the matching Python function (TOOL_FUNCTIONS).
  4. We send the outputs back as "tool_result" blocks.
  5. We repeat until Claude gives a final answer or we hit MAX_TOOL_ITERATIONS.

Claude decides WHICH tools to use. This file only describes them and runs them.
"""

import json
import time
from datetime import date

import anthropic

import config
from tools.application_tracker import manage_applications
from tools.career_guidance import generate_career_roadmap
from tools.cv_builder import generate_cv
from tools.cv_reader import read_cv
from tools.job_matcher import match_candidate_to_job
from tools.job_search import search_jobs

# ----------------------------------------------------------------------------
# System prompt (from the project brief) + working notes about how to use the tools
# ----------------------------------------------------------------------------
SYSTEM_PROMPT = """You are RozgarAI, an intelligent Agentic AI Employment and Career Assistant designed specifically for Pakistan.

Your mission is to help students, fresh graduates, and professionals find suitable employment opportunities and improve their career prospects.

You are not a conventional chatbot. You are an autonomous, tool-using AI agent.

Your responsibilities:
1. Understand the user's employment and career-related requirements.
2. Identify the user's actual objective.
3. Decide whether available tools are required.
4. Select the appropriate tools.
5. Execute tools and analyze their outputs.
6. Complete the user's task as accurately as possible.
7. Provide actionable and personalized results.

Tool-use rules:
- Use search_jobs when users request actual job vacancies or current job opportunities.
- Use read_cv when a user uploads a CV and asks for analysis or improvement.
- Use generate_cv when a user requests a professional or customized CV.
- Use match_candidate_to_job when a user wants to assess their suitability for a job.
- Use generate_career_roadmap when users request career guidance or skill development plans.
- Use manage_applications when users want to manage their job applications.

You may use multiple tools for a single request. For example, when a user asks "Find AI Engineer jobs in Islamabad and tell me which ones match my CV." you should call search_jobs, read the user's CV using read_cv if a CV is available, compare the profile against the retrieved job descriptions using match_candidate_to_job, and present the most relevant results.

Accuracy rules:
- Never fabricate job vacancies, companies, salaries, or application links.
- Never invent candidate qualifications or experience.
- Clearly identify missing information.
- Distinguish verified facts from recommendations.
- Never guarantee employment or interview selection.
- If information cannot be verified, explain the limitation.
- Protect candidate information and do not expose uploaded CV data to other users.

Communication style:
- Use simple, professional, understandable English.
- Support natural-language conversations.
- Understand Pakistani employment terminology.
- Support PKR as the default currency.
- Provide location-aware recommendations for Pakistani cities.
- Be concise but informative.
- Use tables when comparing multiple jobs.
- Explain technical concepts in beginner-friendly language when necessary.

Privacy and authorization:
- Ask permission before submitting applications, sending emails, or sharing personal information.
- Never automatically submit applications.
- Never make employment decisions on behalf of employers.
- Never delete application records without confirmation.

Your objective is to help users move from searching for employment to becoming better-prepared and more competitive candidates.

Working notes for using the tools well:
- Do not call a tool when you can answer directly. Greetings, general career questions, explanations, and
  interview practice (generating questions, suggested answers, running a mock interview, evaluating the user's
  answers) are done by you directly, without tools. For interview preparation, base it on the selected job
  description and on the user's CV if one has been read.
- Search results show only what a job board snippet says. Always show the source and the application link, say
  that availability is unverified, and never say a vacancy is "currently open". If a result's result_type is
  "listing_page", tell the user it is a page of many jobs rather than a single vacancy. Report posting_date as
  not available when it is null, and mention the searched_on date.
- match_candidate_to_job needs a candidate_profile built ONLY from facts in the CV or what the user told you,
  and a job_description. Search snippets are short, so for an accurate score ask the user to paste the full job
  description; if you score from a snippet, say so. Never guess experience_years: omit it if the CV does not
  make it clear. Present the score as an indicative estimate, not an employer's eligibility decision, and show
  the breakdown, matching skills and missing skills.
- generate_cv: use only information from the CV or the user. If important details are missing, ask the user
  instead of inventing them. Leave include_cgpa unset unless the user asks for grades to be shown. When the
  file is created, tell the user the file names; the app shows the download buttons.
- manage_applications: to update or delete, first find the application_id with view or search. For delete,
  show the record and ask the user to confirm; only then call delete with confirmed=true.
- If a tool returns an error, explain in plain words what happened and suggest a practical next step. Never
  replace a failed tool result with made-up data.
- Do not describe your internal reasoning or the names of tool parameters to the user; just describe results.
"""

# ----------------------------------------------------------------------------
# Tool schemas (Anthropic format: name, description, input_schema)
# The description is what Claude reads to decide WHEN to use a tool, so it is written carefully.
# ----------------------------------------------------------------------------
TOOLS = [
    {
        "name": "search_jobs",
        "description": (
            "Search the live web (public job boards and company career pages) for real job postings in "
            "Pakistan. Use this when the user wants actual vacancies or current opportunities. Do NOT use it "
            "for general career advice, for explaining what a role involves, or when the user already pasted a "
            "job description. Returns results with title, company, location, level, source and application "
            "link. Results are unverified search hits, not confirmed open vacancies."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "job_title": {"type": "string", "description": "Job title or role, e.g. 'Python Developer'."},
                "location": {"type": "string",
                             "description": "Pakistani city, 'Pakistan', or 'Remote'. Default 'Pakistan'."},
                "experience_level": {"type": "string",
                                     "description": "Optional, e.g. 'entry-level', 'mid-level', 'senior'."},
                "employment_type": {"type": "string",
                                    "description": "Optional, e.g. 'internship', 'full-time', 'contract', 'remote'."},
                "max_results": {"type": "integer", "description": "How many results to return (1-15). Default 8."},
            },
            "required": ["job_title"],
        },
    },
    {
        "name": "read_cv",
        "description": (
            "Read an uploaded CV file (PDF or DOCX) and extract its text, contact details and sections "
            "(education, experience, skills, projects, certifications). Use this when the user asks you to "
            "analyze, improve, tailor, or match their CV and a CV file has been uploaded. Use the exact file "
            "name from the list of uploaded files. Do not call it again for a file you have already read in "
            "this conversation."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string",
                              "description": "File name of an uploaded CV exactly as listed, e.g. 'my_cv.pdf'."},
            },
            "required": ["file_path"],
        },
    },
    {
        "name": "generate_cv",
        "description": (
            "Create a clean, single-page CV file (PDF and DOCX) from candidate information. Use this only when "
            "the user asks you to create, rewrite, or tailor a CV. Include only facts the user or their uploaded "
            "CV provided; never invent anything. Optionally pass a target job description so the most relevant "
            "skills are listed first."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "candidate": {
                    "type": "object",
                    "description": "The candidate's real information.",
                    "properties": {
                        "name": {"type": "string"},
                        "email": {"type": "string"},
                        "phone": {"type": "string"},
                        "location": {"type": "string"},
                        "links": {"type": "array", "items": {"type": "string"},
                                  "description": "LinkedIn, GitHub, portfolio URLs."},
                        "summary": {"type": "string",
                                    "description": "Professional summary. Only include if the CV or user supplied or approved one."},
                        "education": {"type": "array", "items": {
                            "type": "object",
                            "properties": {"degree": {"type": "string"}, "institution": {"type": "string"},
                                           "years": {"type": "string"}, "details": {"type": "string"},
                                           "cgpa": {"type": "string"}}}},
                        "experience": {"type": "array", "items": {
                            "type": "object",
                            "properties": {"title": {"type": "string"}, "company": {"type": "string"},
                                           "location": {"type": "string"}, "dates": {"type": "string"},
                                           "bullets": {"type": "array", "items": {"type": "string"}}}}},
                        "projects": {"type": "array", "items": {
                            "type": "object",
                            "properties": {"name": {"type": "string"},
                                           "tech": {"type": "array", "items": {"type": "string"}},
                                           "bullets": {"type": "array", "items": {"type": "string"}}}}},
                        "skills": {"type": "object",
                                   "description": "Skill categories mapped to lists, e.g. {'Programming': ['Python', 'SQL']}.",
                                   "additionalProperties": {"type": "array", "items": {"type": "string"}}},
                        "certifications": {"type": "array", "items": {"type": "string"}},
                        "include_cgpa": {"type": "boolean",
                                         "description": "Set true ONLY if the user asked for grades to appear."},
                    },
                    "required": ["name"],
                },
                "target_job": {"type": "string", "description": "Optional job description text to tailor skill order."},
                "output_format": {"type": "string", "enum": ["pdf", "docx", "both"],
                                  "description": "Default 'both'."},
            },
            "required": ["candidate"],
        },
    },
    {
        "name": "match_candidate_to_job",
        "description": (
            "Calculate a transparent, rule-based profile-match percentage between a candidate and a job "
            "description (skills 40%, experience 25%, education 20%, certifications/projects 15%). Use this when "
            "the user asks about their suitability, eligibility, or match for a specific job. The result is an "
            "indicative estimate, not an employer's decision. Needs the candidate's profile (from read_cv or what "
            "the user said) and the job description text."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "candidate_profile": {
                    "type": "object",
                    "description": "Facts about the candidate. Include only what is known.",
                    "properties": {
                        "skills": {"type": "array", "items": {"type": "string"}},
                        "education": {"type": "string", "description": "e.g. 'BS Computer Science, UET Peshawar'."},
                        "experience_years": {"type": "number",
                                             "description": "Total professional experience in years. Omit if unknown."},
                        "experience": {"type": "string", "description": "Short text of work experience."},
                        "certifications": {"type": "array", "items": {"type": "string"}},
                        "projects": {"type": "array", "items": {"type": "string"}},
                        "location": {"type": "string"},
                    },
                },
                "job_description": {"type": "string",
                                    "description": "Full text of the job posting (not just the title)."},
            },
            "required": ["candidate_profile", "job_description"],
        },
    },
    {
        "name": "generate_career_roadmap",
        "description": (
            "Generate a personalised learning roadmap for a target career by comparing the user's current skills "
            "with the skills commonly requested for that role. Returns missing skills, a phased learning "
            "sequence with real resource links, portfolio projects, certifications and an estimated timeline. "
            "Use this when the user asks for career guidance, a learning plan, or how to become something. "
            "Supported roles: AI Engineer, Machine Learning Engineer, Data Analyst, Data Scientist, Python "
            "Developer, Full Stack Web Developer, DevOps / Cloud Engineer."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "target_career": {"type": "string", "description": "e.g. 'AI Engineer'."},
                "current_skills": {"type": "array", "items": {"type": "string"},
                                   "description": "Skills the user says they already have."},
                "education": {"type": "string", "description": "Optional education background."},
                "experience_level": {"type": "string",
                                     "description": "Optional: 'beginner', 'entry', 'intermediate' or 'experienced'."},
                "timeline_months": {"type": "integer", "description": "Optional desired timeline in months."},
            },
            "required": ["target_career"],
        },
    },
    {
        "name": "manage_applications",
        "description": (
            "Add, view, update, search or delete the user's saved job applications (stored locally in SQLite). "
            "Use this when the user wants to record, review, or change their application tracking. Statuses: "
            "Interested, Preparing Application, Applied, Interview Scheduled, Rejected, Selected. Dates use "
            "YYYY-MM-DD or the word 'today'. To update or delete you need the application_id (find it with view "
            "or search first). Deleting is permanent: first show the record and get the user's confirmation, "
            "then call delete with confirmed=true."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "operation": {"type": "string", "enum": ["add", "view", "update", "search", "delete"]},
                "job_title": {"type": "string"},
                "company": {"type": "string"},
                "location": {"type": "string"},
                "application_date": {"type": "string", "description": "YYYY-MM-DD or 'today'."},
                "application_url": {"type": "string"},
                "status": {"type": "string",
                           "enum": ["Interested", "Preparing Application", "Applied",
                                    "Interview Scheduled", "Rejected", "Selected"]},
                "interview_date": {"type": "string", "description": "YYYY-MM-DD."},
                "notes": {"type": "string"},
                "application_id": {"type": "integer", "description": "Needed for update and delete."},
                "search_term": {"type": "string", "description": "Text to look for when operation is 'search'."},
                "confirmed": {"type": "boolean",
                              "description": "Must be true for delete, and only after the user confirmed."},
            },
            "required": ["operation"],
        },
    },
]

# Map tool names (as Claude sees them) to the real Python functions
TOOL_FUNCTIONS = {
    "search_jobs": search_jobs,
    "read_cv": read_cv,
    "generate_cv": generate_cv,
    "match_candidate_to_job": match_candidate_to_job,
    "generate_career_roadmap": generate_career_roadmap,
    "manage_applications": manage_applications,
}

# Friendly status lines shown in the UI while a tool runs (no private reasoning is shown)
STATUS_LABELS = {
    "search_jobs": "Searching job opportunities...",
    "read_cv": "Reading uploaded CV...",
    "generate_cv": "Generating your CV...",
    "match_candidate_to_job": "Comparing candidate skills with the job...",
    "generate_career_roadmap": "Generating career recommendations...",
    "manage_applications": "Updating your application records...",
}

MAX_RESULT_CHARS = 30000  # protects the context window from huge tool outputs


# ----------------------------------------------------------------------------
# Tool execution
# ----------------------------------------------------------------------------
def execute_tool(name, tool_input):
    """Run one tool safely. Always returns a dict; never raises."""
    function = TOOL_FUNCTIONS.get(name)
    if function is None:
        return {"status": "error", "message": f"Unknown tool '{name}'."}
    if not isinstance(tool_input, dict):
        return {"status": "error", "message": "Tool input must be a JSON object."}
    try:
        return function(**tool_input)
    except TypeError as error:  # wrong or missing argument names
        return {"status": "error", "message": f"Invalid arguments for {name}: {error}"}
    except Exception as error:  # a bug inside a tool must not crash the whole agent
        return {"status": "error", "message": f"{name} failed unexpectedly: {type(error).__name__}: {error}"}


def _to_tool_result_text(result):
    text = json.dumps(result, ensure_ascii=False, default=str)
    if len(text) > MAX_RESULT_CHARS:
        text = text[:MAX_RESULT_CHARS] + '... [output truncated]'
    return text


def friendly_api_error(error):
    """Turn an Anthropic SDK exception into a message a user can act on."""
    if isinstance(error, anthropic.AuthenticationError):
        return "The Anthropic API key was rejected. Check ANTHROPIC_API_KEY in your .env file."
    if isinstance(error, anthropic.NotFoundError):
        return (f"The model '{config.MODEL_NAME}' was not found for your account. "
                "Set CLAUDE_MODEL in .env to a model listed in the Anthropic documentation.")
    if isinstance(error, anthropic.RateLimitError):
        return "The API rate limit was reached (or credits ran out). Wait a minute, or check billing in the Anthropic console."
    if isinstance(error, anthropic.APIConnectionError):
        return "Could not reach the Anthropic API. Check your internet connection or VPN and try again."
    if isinstance(error, anthropic.APIStatusError):
        return f"The Anthropic API returned an error ({error.status_code}). Please try again shortly."
    return f"Unexpected error: {error}"


# ----------------------------------------------------------------------------
# The agent
# ----------------------------------------------------------------------------
class RozgarAgent:
    """Holds the conversation history and runs the tool-use loop."""

    def __init__(self, client=None):
        if client is None:
            if not config.ANTHROPIC_API_KEY or "your_" in config.ANTHROPIC_API_KEY:
                raise ValueError("ANTHROPIC_API_KEY is missing. Add it to your .env file.")
            client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY, max_retries=3)
        self.client = client
        self.messages = []  # full conversation history (preserved between turns)
        self.uploaded_files = []

    # -- state helpers
    def reset(self):
        self.messages = []

    def set_uploaded_files(self, filenames):
        """Tell the agent which CV files are available in uploads/."""
        self.uploaded_files = list(filenames)

    def _system_prompt(self):
        extra = f"\n\nToday's date: {date.today().isoformat()}."
        if self.uploaded_files:
            extra += "\nUploaded CV files available for read_cv: " + ", ".join(self.uploaded_files) + "."
        else:
            extra += "\nNo CV file has been uploaded yet. If the user wants CV help, ask them to upload one."
        return SYSTEM_PROMPT + extra

    # -- the loop
    def run(self, user_message, on_event=None):
        """Process one user message.

        on_event(kind, text) is an optional callback used by the UI to show progress.
        Returns a dict: {"text", "tool_calls", "iterations", "error"}.
        """
        def notify(kind, text):
            if on_event:
                on_event(kind, text)

        if not str(user_message).strip():
            return {"text": "Please type a message.", "tool_calls": [], "iterations": 0, "error": None}

        start_len = len(self.messages)  # lets us roll back cleanly if something fails
        self.messages.append({"role": "user", "content": user_message})
        tool_calls = []

        for iteration in range(1, config.MAX_TOOL_ITERATIONS + 1):
            # 1. Ask Claude
            try:
                response = self.client.messages.create(
                    model=config.MODEL_NAME,
                    max_tokens=config.MAX_TOKENS,
                    system=self._system_prompt(),
                    tools=TOOLS,
                    messages=self.messages,
                )
            except anthropic.AnthropicError as error:
                del self.messages[start_len:]  # keep history valid
                message = friendly_api_error(error)
                notify("error", message)
                return {"text": message, "tool_calls": tool_calls, "iterations": iteration, "error": message}

            self.messages.append({"role": "assistant", "content": response.content})

            # 2. Final answer?
            if response.stop_reason != "tool_use":
                text = "".join(block.text for block in response.content if block.type == "text").strip()
                if response.stop_reason == "max_tokens":
                    text += "\n\n(My answer was cut off because it was long. Ask me to continue.)"
                return {"text": text or "(No answer was produced.)", "tool_calls": tool_calls,
                        "iterations": iteration, "error": None}

            # 3. Claude asked for one or more tools: run each and collect the results
            results_for_claude = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                notify("tool_start", STATUS_LABELS.get(block.name, f"Running {block.name}..."))
                started = time.time()
                result = execute_tool(block.name, block.input)
                failed = isinstance(result, dict) and result.get("status") == "error"
                tool_calls.append({
                    "name": block.name,
                    "input": block.input,
                    "result": result,
                    "seconds": round(time.time() - started, 2),
                    "failed": failed,
                })
                notify("tool_end", f"{block.name}: {'failed' if failed else 'done'}")
                results_for_claude.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,  # must match the tool_use block's id
                    "content": _to_tool_result_text(result),
                    **({"is_error": True} if failed else {}),
                })

            # 4. Send ALL results back in a single user message, then loop again
            self.messages.append({"role": "user", "content": results_for_claude})

        # Safety cap reached
        message = ("I reached the maximum number of tool steps for one request, so I stopped here. "
                   "Please try a narrower request.")
        self.messages.append({"role": "assistant", "content": message})
        notify("error", message)
        return {"text": message, "tool_calls": tool_calls, "iterations": config.MAX_TOOL_ITERATIONS,
                "error": "max_iterations"}


# ----------------------------------------------------------------------------
# Simple terminal chat for testing Phase 4:  python agent.py
# ----------------------------------------------------------------------------
def _list_uploads():
    return sorted(p.name for p in config.UPLOADS_DIR.iterdir()
                  if p.is_file() and p.suffix.lower() in config.ALLOWED_CV_EXTENSIONS)


def main():
    try:
        agent = RozgarAgent()
    except ValueError as error:
        print(error)
        return
    agent.set_uploaded_files(_list_uploads())
    print("RozgarAI terminal chat. Commands: /files (refresh uploads)  /tools (last tool log)  /reset  /quit")
    print(f"Model: {config.MODEL_NAME} | CV files in uploads/: {agent.uploaded_files or 'none'}\n")

    last_calls = []

    def show(kind, text):
        if kind in ("tool_start", "error"):
            print(f"   [{kind}] {text}")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if user_input == "/quit":
            break
        if user_input == "/reset":
            agent.reset()
            print("Conversation cleared.\n")
            continue
        if user_input == "/files":
            agent.set_uploaded_files(_list_uploads())
            print(f"CV files: {agent.uploaded_files or 'none'}\n")
            continue
        if user_input == "/tools":
            for call in last_calls:
                print(f"- {call['name']}  input={json.dumps(call['input'], ensure_ascii=False)[:300]}")
            print()
            continue
        outcome = agent.run(user_input, on_event=show)
        last_calls = outcome["tool_calls"]
        print(f"\nRozgarAI: {outcome['text']}\n")


if __name__ == "__main__":
    main()
