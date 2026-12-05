"""Tool 5: generate_career_roadmap

Builds a personalised learning plan by comparing the user's current skills with a
curated skill map for the target career.

Why curated data instead of letting the model invent it?
- Every resource link below was chosen from well-known official or major learning sites,
  so the agent never makes up courses or certifications.
- The plan is deterministic and testable.
- Links can still change over time, so the output tells the user to verify them.
"""

import re

from tools.job_matcher import SKILL_ALIASES, SKILL_VOCABULARY, find_skills_in_text

LINK_NOTE = ("Resources come from a curated list of well-known sites. Websites change, so please "
             "confirm that a course or certification is still available before enrolling.")

# --- Reusable resources (title, url) ---------------------------------------------
R = {
    "python_tutorial": ("Official Python Tutorial", "https://docs.python.org/3/tutorial/"),
    "cs50p": ("Harvard CS50's Introduction to Programming with Python", "https://cs50.harvard.edu/python/"),
    "kaggle": ("Kaggle Learn (free micro-courses)", "https://www.kaggle.com/learn"),
    "git_book": ("Pro Git book", "https://git-scm.com/book/en/v2"),
    "sqlite_tut": ("SQLite Tutorial", "https://www.sqlitetutorial.net/"),
    "sklearn": ("scikit-learn User Guide", "https://scikit-learn.org/stable/user_guide.html"),
    "ml_spec": ("Machine Learning Specialization (Andrew Ng, Coursera)",
                "https://www.coursera.org/specializations/machine-learning-introduction"),
    "dl_spec": ("Deep Learning Specialization (Coursera)",
                "https://www.coursera.org/specializations/deep-learning"),
    "pytorch": ("PyTorch Tutorials", "https://pytorch.org/tutorials/"),
    "fastai": ("fast.ai Practical Deep Learning", "https://course.fast.ai/"),
    "hf_llm": ("Hugging Face LLM Course", "https://huggingface.co/learn/llm-course"),
    "dlai_short": ("DeepLearning.AI Short Courses", "https://www.deeplearning.ai/short-courses/"),
    "claude_docs": ("Claude API documentation (tool use, prompting)", "https://docs.claude.com"),
    "anthropic_courses": ("Anthropic courses on GitHub", "https://github.com/anthropics/courses"),
    "streamlit": ("Streamlit documentation", "https://docs.streamlit.io"),
    "fastapi": ("FastAPI documentation", "https://fastapi.tiangolo.com/"),
    "docker": ("Docker: Get Started", "https://docs.docker.com/get-started/"),
    "k8s": ("Kubernetes tutorials", "https://kubernetes.io/docs/tutorials/"),
    "fcc": ("freeCodeCamp curriculum", "https://www.freecodecamp.org/learn"),
    "mdn": ("MDN Learn Web Development", "https://developer.mozilla.org/en-US/docs/Learn"),
    "odin": ("The Odin Project", "https://www.theodinproject.com/"),
    "digiskills": ("DigiSkills.pk (Pakistan's national free-lancing and IT training platform)",
                   "https://digiskills.pk"),
}

CERTIFICATIONS = {
    "ai900": ("Microsoft Azure AI Fundamentals (AI-900)",
              "https://learn.microsoft.com/en-us/credentials/certifications/azure-ai-fundamentals/"),
    "aws_ai": ("AWS Certified AI Practitioner",
               "https://aws.amazon.com/certification/certified-ai-practitioner/"),
    "google_da": ("Google Data Analytics Professional Certificate (Coursera)",
                  "https://www.coursera.org/professional-certificates/google-data-analytics"),
}

# --- Role knowledge base --------------------------------------------------------
ROLES = {
    "AI Engineer": {
        "aliases": ["ai engineer", "artificial intelligence engineer", "generative ai", "llm engineer",
                    "agentic ai", "ai developer", "ai/ml"],
        "core_skills": ["python", "machine learning", "deep learning", "nlp", "llm", "rag",
                        "prompt engineering", "git", "sql", "rest api", "docker", "fastapi",
                        "vector database", "pytorch", "streamlit"],
        "phases": [
            {"name": "Python and engineering basics", "weight": 2,
             "skills": ["python", "git", "sql"],
             "topics": ["Functions, classes, file handling, virtual environments",
                        "Git and GitHub workflow", "SQL queries and SQLite"],
             "resources": ["python_tutorial", "git_book", "sqlite_tut"]},
            {"name": "Machine learning foundations", "weight": 3,
             "skills": ["machine learning", "scikit-learn", "pandas", "numpy", "statistics"],
             "topics": ["Supervised vs unsupervised learning", "Train/test split, cross-validation, metrics",
                        "pandas and numpy for data handling"],
             "resources": ["ml_spec", "sklearn", "kaggle"]},
            {"name": "Deep learning and NLP", "weight": 3,
             "skills": ["deep learning", "pytorch", "nlp"],
             "topics": ["Neural networks and backpropagation", "PyTorch training loops",
                        "Transformers and text processing"],
             "resources": ["dl_spec", "pytorch", "fastai"]},
            {"name": "LLM applications and agents", "weight": 4,
             "skills": ["llm", "rag", "prompt engineering", "vector database"],
             "topics": ["Prompt design and structured outputs", "Tool calling and agent loops",
                        "RAG: chunking, embeddings, vector search, evaluation"],
             "resources": ["claude_docs", "anthropic_courses", "hf_llm", "dlai_short"]},
            {"name": "Deployment and APIs", "weight": 2,
             "skills": ["rest api", "fastapi", "docker", "streamlit"],
             "topics": ["Building REST APIs", "Containerising an app", "Simple UIs with Streamlit"],
             "resources": ["fastapi", "docker", "streamlit"]},
        ],
        "projects": [
            "A RAG chatbot over a real document set (for example university or company policies) with source citations",
            "A tool-using agent that calls at least three real tools and logs each tool call",
            "A fine-tuned or evaluated text classifier with a written comparison of results",
            "An end-to-end deployed app (Streamlit or FastAPI + Docker) with a public GitHub README",
        ],
        "certifications": ["ai900", "aws_ai"],
    },
    "Machine Learning Engineer": {
        "aliases": ["machine learning engineer", "ml engineer", "machine learning", "mlops"],
        "core_skills": ["python", "machine learning", "deep learning", "scikit-learn", "pandas",
                        "numpy", "statistics", "sql", "git", "docker", "pytorch", "mlops"],
        "phases": [
            {"name": "Python, SQL and data handling", "weight": 2,
             "skills": ["python", "sql", "pandas", "numpy", "git"],
             "topics": ["pandas data cleaning", "SQL joins and aggregation", "Git workflow"],
             "resources": ["cs50p", "sqlite_tut", "kaggle"]},
            {"name": "Core machine learning", "weight": 4,
             "skills": ["machine learning", "scikit-learn", "statistics", "feature engineering"],
             "topics": ["Regression, trees, ensembles", "Metrics, validation, overfitting",
                        "Feature engineering"],
             "resources": ["ml_spec", "sklearn", "kaggle"]},
            {"name": "Deep learning", "weight": 3,
             "skills": ["deep learning", "pytorch"],
             "topics": ["Neural network training", "CNNs and sequence models", "Transfer learning"],
             "resources": ["dl_spec", "pytorch", "fastai"]},
            {"name": "Deployment and MLOps", "weight": 3,
             "skills": ["docker", "mlops", "fastapi"],
             "topics": ["Serving models behind an API", "Docker", "Experiment tracking and monitoring basics"],
             "resources": ["fastapi", "docker"]},
        ],
        "projects": [
            "A tabular prediction project (for example customer churn) with proper validation and a short report",
            "An image or text classifier trained with PyTorch and compared with a simple baseline",
            "A model served through a FastAPI endpoint inside a Docker container",
        ],
        "certifications": ["ai900", "aws_ai"],
    },
    "Data Analyst": {
        "aliases": ["data analyst", "business analyst", "bi analyst", "analytics"],
        "core_skills": ["sql", "excel", "python", "pandas", "data visualization", "statistics",
                        "power bi", "tableau", "data analysis"],
        "phases": [
            {"name": "Spreadsheets and SQL", "weight": 3,
             "skills": ["excel", "sql"],
             "topics": ["Excel formulas and pivot tables", "SQL SELECT, JOIN, GROUP BY"],
             "resources": ["sqlite_tut", "kaggle"]},
            {"name": "Python for analysis", "weight": 3,
             "skills": ["python", "pandas", "numpy"],
             "topics": ["pandas cleaning and aggregation", "Exploratory data analysis"],
             "resources": ["kaggle", "python_tutorial"]},
            {"name": "Statistics and visualisation", "weight": 3,
             "skills": ["statistics", "data visualization", "matplotlib", "power bi", "tableau"],
             "topics": ["Descriptive statistics and hypothesis tests", "Dashboards and storytelling"],
             "resources": ["kaggle"]},
        ],
        "projects": [
            "An exploratory analysis of a public dataset with a written findings report",
            "An interactive dashboard (Power BI, Tableau or Streamlit) with at least three insights",
        ],
        "certifications": ["google_da"],
    },
    "Data Scientist": {
        "aliases": ["data scientist", "data science"],
        "core_skills": ["python", "sql", "pandas", "numpy", "statistics", "machine learning",
                        "scikit-learn", "data visualization", "git"],
        "phases": [
            {"name": "Python, SQL and data wrangling", "weight": 2,
             "skills": ["python", "sql", "pandas", "numpy"],
             "topics": ["pandas", "SQL", "data cleaning"],
             "resources": ["cs50p", "sqlite_tut", "kaggle"]},
            {"name": "Statistics and visualisation", "weight": 3,
             "skills": ["statistics", "data visualization", "matplotlib"],
             "topics": ["Probability and inference", "Plotting and communicating results"],
             "resources": ["kaggle"]},
            {"name": "Machine learning", "weight": 4,
             "skills": ["machine learning", "scikit-learn", "feature engineering"],
             "topics": ["Modelling workflow", "Evaluation and error analysis"],
             "resources": ["ml_spec", "sklearn"]},
        ],
        "projects": [
            "A Kaggle-style prediction project with a clear write-up of method and results",
            "A business case study that turns a model's output into a recommendation",
        ],
        "certifications": ["google_da"],
    },
    "Python Developer": {
        "aliases": ["python developer", "backend developer", "back-end developer", "django developer",
                    "flask developer", "software engineer"],
        "core_skills": ["python", "git", "sql", "rest api", "django", "flask", "fastapi",
                        "docker", "unit testing", "postgresql", "linux"],
        "phases": [
            {"name": "Python fundamentals", "weight": 3,
             "skills": ["python", "git"],
             "topics": ["Core Python, OOP, error handling", "Git and GitHub"],
             "resources": ["cs50p", "python_tutorial", "git_book"]},
            {"name": "Databases and APIs", "weight": 3,
             "skills": ["sql", "postgresql", "rest api", "fastapi", "flask", "django"],
             "topics": ["Relational design and SQL", "Building and consuming REST APIs",
                        "One web framework in depth"],
             "resources": ["sqlite_tut", "fastapi"]},
            {"name": "Quality and deployment", "weight": 2,
             "skills": ["unit testing", "docker", "linux"],
             "topics": ["pytest basics", "Docker", "Linux command line"],
             "resources": ["docker"]},
        ],
        "projects": [
            "A REST API with authentication, a database and automated tests",
            "A small full application (for example an expense or task tracker) deployed publicly",
        ],
        "certifications": [],
    },
    "Full Stack Web Developer": {
        "aliases": ["full stack", "full-stack", "web developer", "frontend developer",
                    "front-end developer", "mern", "react developer"],
        "core_skills": ["html", "css", "javascript", "react", "node.js", "git", "sql", "mongodb",
                        "rest api"],
        "phases": [
            {"name": "Web fundamentals", "weight": 3,
             "skills": ["html", "css", "javascript", "git"],
             "topics": ["Semantic HTML, responsive CSS", "JavaScript fundamentals", "Git"],
             "resources": ["mdn", "fcc", "odin"]},
            {"name": "Frontend framework", "weight": 3,
             "skills": ["react"],
             "topics": ["Components, state, hooks", "Fetching data from APIs"],
             "resources": ["odin", "fcc"]},
            {"name": "Backend and databases", "weight": 3,
             "skills": ["node.js", "rest api", "sql", "mongodb"],
             "topics": ["Building REST APIs", "Database modelling", "Authentication basics"],
             "resources": ["odin", "fcc"]},
        ],
        "projects": [
            "A responsive portfolio site deployed publicly",
            "A full-stack CRUD app with login, a database and a live demo",
        ],
        "certifications": [],
    },
    "DevOps / Cloud Engineer": {
        "aliases": ["devops", "cloud engineer", "site reliability", "sre", "infrastructure engineer"],
        "core_skills": ["linux", "git", "docker", "kubernetes", "ci/cd", "aws", "terraform",
                        "bash", "networking", "python"],
        "phases": [
            {"name": "Linux, networking and scripting", "weight": 3,
             "skills": ["linux", "bash", "networking", "git", "python"],
             "topics": ["Command line and shell scripts", "TCP/IP, DNS, HTTP basics", "Git"],
             "resources": ["git_book", "python_tutorial"]},
            {"name": "Containers and CI/CD", "weight": 3,
             "skills": ["docker", "ci/cd", "kubernetes"],
             "topics": ["Docker images and compose", "Pipelines", "Kubernetes basics"],
             "resources": ["docker", "k8s"]},
            {"name": "Cloud and infrastructure as code", "weight": 3,
             "skills": ["aws", "terraform"],
             "topics": ["Core cloud services", "Infrastructure as code"],
             "resources": []},
        ],
        "projects": [
            "A containerised app with an automated CI/CD pipeline",
            "A small cloud deployment described fully as infrastructure code",
        ],
        "certifications": ["aws_ai"],
    },
}

TIMELINE_BY_LEVEL = {"beginner": 9, "fresher": 9, "entry": 6, "intermediate": 6, "junior": 6,
                     "experienced": 3, "senior": 3, "advanced": 3}


def _canonical_set(skills):
    result = set()
    for skill in skills or []:
        name = str(skill).strip().lower()
        name = SKILL_ALIASES.get(name, name)
        if name:
            result.add(name)
    return result


def _match_role(target_career):
    text = re.sub(r"[^a-z0-9/+ -]", " ", str(target_career).lower())
    best, best_len = None, 0
    for role, data in ROLES.items():
        for alias in data["aliases"] + [role.lower()]:
            if alias in text and len(alias) > best_len:
                best, best_len = role, len(alias)
    return best


def _link(entry):
    title, url = entry
    return {"title": title, "url": url}


def generate_career_roadmap(target_career, current_skills=None, education=None,
                            experience_level=None, timeline_months=None):
    """Entry point called by the agent.

    target_career: e.g. "AI Engineer"
    current_skills: list of skill names the user already has
    education: free text (optional, used only to give context)
    experience_level: beginner / entry / intermediate / experienced (optional)
    timeline_months: desired timeline; defaults from experience level
    """
    if not target_career or not str(target_career).strip():
        return {"status": "error", "message": "target_career is required (for example 'AI Engineer')."}

    role = _match_role(target_career)
    if role is None:
        return {"status": "unsupported_role",
                "message": f"No curated roadmap exists yet for '{target_career}'.",
                "supported_roles": list(ROLES),
                "next_step": "Offer the closest supported role, or use search_jobs to see what skills "
                             "current job postings for that title ask for."}

    data = ROLES[role]
    known = _canonical_set(current_skills)
    if current_skills:
        # also catch skills mentioned inside longer phrases, e.g. "basic machine learning"
        known |= find_skills_in_text(" ".join(str(s) for s in current_skills))

    core = data["core_skills"]
    have = [s for s in core if s in known]
    missing = [s for s in core if s not in known]

    # timeline
    months = None
    try:
        months = int(timeline_months) if timeline_months is not None else None
    except (TypeError, ValueError):
        months = None
    if not months or months < 1:
        level = str(experience_level or "").strip().lower()
        months = next((m for key, m in TIMELINE_BY_LEVEL.items() if key in level), 6)
    months = min(months, 36)

    # keep phases that still contain gaps; mark the rest as already covered
    plan, gap_phases = [], []
    for phase in data["phases"]:
        phase_missing = [s for s in phase["skills"] if s not in known]
        entry = {
            "phase": phase["name"],
            "skills_to_learn": phase_missing,
            "skills_already_known": [s for s in phase["skills"] if s in known],
            "topics": phase["topics"],
            "resources": [_link(R[key]) for key in phase["resources"]],
        }
        if phase_missing:
            gap_phases.append((phase["weight"], entry))
        else:
            entry["note"] = "You already list the key skills here; spend time only on revision and projects."
        plan.append(entry)

    # split the months across phases that still have gaps, in proportion to their weight
    total_weight = sum(w for w, _ in gap_phases)
    for weight, entry in gap_phases:
        entry["estimated_weeks"] = max(1, round(months * 4.3 * weight / total_weight))
    for entry in plan:
        entry.setdefault("estimated_weeks", 0)
    for number, entry in enumerate(plan, start=1):
        entry["order"] = number

    return {
        "status": "success",
        "target_role": role,
        "experience_level": experience_level or "not stated",
        "education_context": education or "not provided",
        "timeline_months": months,
        "skills_you_already_have": have,
        "skills_to_build": missing,
        "commonly_requested_skills": core,
        "commonly_requested_note": "This list is a curated summary of skills typically requested for this "
                                   "role. Use search_jobs to check what current Pakistani postings ask for.",
        "learning_sequence": plan,
        "portfolio_projects": data["projects"],
        "suggested_certifications": [_link(CERTIFICATIONS[c]) for c in data["certifications"]],
        "local_resource": _link(R["digiskills"]),
        "disclaimer": LINK_NOTE + " Timelines are estimates that assume steady part-time study.",
    }
