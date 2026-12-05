"""Tool 4: match_candidate_to_job

A transparent, rule-based score (no LLM guessing). Weights:
    Technical skills ............ 40%
    Experience .................. 25%
    Education ................... 20%
    Certifications / projects ... 15%

Important design rule: MISSING INFORMATION IS NOT A FAILURE.
If the job or the candidate gives no data for a component, that component is
marked "not scored" and the remaining weights are re-scaled to add up to 100%.

The result is an indicative estimate, never an employer's eligibility decision.
"""

import re

WEIGHTS = {
    "skills": 40,
    "experience": 25,
    "education": 20,
    "certs_projects": 15,
}

DISCLAIMER = (
    "This is an indicative profile-match estimate calculated from keywords in the text provided. "
    "It is NOT an employer's eligibility decision or a hiring probability."
)

# --- Skill vocabulary: the only skills the matcher looks for -------------------
SKILL_VOCABULARY = [
    # languages
    "python", "java", "javascript", "typescript", "c++", "c#", "php", "golang", "rust",
    "kotlin", "swift", "sql", "bash", "matlab",
    # data / ML / AI
    "machine learning", "deep learning", "nlp", "computer vision", "generative ai", "llm",
    "rag", "prompt engineering", "langchain", "tensorflow", "pytorch", "keras",
    "scikit-learn", "pandas", "numpy", "matplotlib", "seaborn", "opencv", "hugging face",
    "transformers", "mlops", "data analysis", "data visualization", "statistics",
    "feature engineering", "xgboost", "vector database", "chromadb", "faiss", "pinecone",
    "tableau", "power bi", "hadoop", "etl", "data engineering",
    # web / backend
    "html", "css", "react", "angular", "vue", "node.js", "express.js", "django", "flask",
    "fastapi", "streamlit", "rest api", "graphql", "asp.net", ".net", "spring boot",
    "laravel", "tailwind", "next.js", "wordpress",
    # databases
    "mysql", "postgresql", "mongodb", "sqlite", "oracle", "redis", "firebase", "sql server",
    # cloud / devops
    "aws", "azure", "gcp", "docker", "kubernetes", "git", "github", "ci/cd", "jenkins",
    "terraform", "linux", "nginx", "ansible",
    # security / networking / telecom
    "networking", "cybersecurity", "cisco", "ccna", "firewall", "penetration testing",
    "data center", "virtualization", "vmware",
    # mobile / other
    "android", "flutter", "react native", "ios", "unity", "iot", "embedded systems",
    "arduino", "raspberry pi", "ros",
    # practices / general IT
    "agile", "scrum", "jira", "unit testing", "api integration", "automation",
    "system analysis", "requirements gathering", "project management", "ui/ux", "figma",
]

# Alternative spellings -> canonical skill name
SKILL_ALIASES = {
    "ml": "machine learning",
    "dl": "deep learning",
    "natural language processing": "nlp",
    "cv": None,  # ambiguous (curriculum vitae), ignore
    "gen ai": "generative ai",
    "genai": "generative ai",
    "large language model": "llm",
    "large language models": "llm",
    "llms": "llm",
    "retrieval augmented generation": "rag",
    "retrieval-augmented generation": "rag",
    "sklearn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "js": "javascript",
    "ts": "typescript",
    "nodejs": "node.js",
    "node js": "node.js",
    "reactjs": "react",
    "react.js": "react",
    "vuejs": "vue",
    "nextjs": "next.js",
    "postgres": "postgresql",
    "mongo": "mongodb",
    "mssql": "sql server",
    "ms sql": "sql server",
    "k8s": "kubernetes",
    "google cloud": "gcp",
    "amazon web services": "aws",
    "rest apis": "rest api",
    "restful api": "rest api",
    "restful apis": "rest api",
    "powerbi": "power bi",
    "ms excel": "excel",
    "microsoft excel": "excel",
    "advanced excel": "excel",
    "apache spark": "spark",
    "pyspark": "spark",
    "expressjs": "express.js",
    "huggingface": "hugging face",
    "dotnet": ".net",
    "asp net": "asp.net",
    "golang": "golang",
    "go language": "golang",
    "ci cd": "ci/cd",
    "cicd": "ci/cd",
    "ui ux": "ui/ux",
    "vector db": "vector database",
    "vector databases": "vector database",
}

EDUCATION_LEVELS = {
    "diploma": 1,
    "bachelor": 2,
    "master": 3,
    "phd": 4,
}

# keyword -> level (checked as whole words, lowercase)
EDUCATION_KEYWORDS = {
    "phd": 4, "ph.d": 4, "doctorate": 4, "doctoral": 4,
    "master": 3, "masters": 3, "ms": 3, "msc": 3, "m.sc": 3, "mphil": 3, "m.phil": 3,
    "mba": 3, "mcs": 3,
    "bachelor": 2, "bachelors": 2, "bs": 2, "bsc": 2, "b.sc": 2, "b.e": 2,
    "bscs": 2, "bsit": 2, "bse": 2, "bba": 2, "beng": 2, "b.tech": 2, "btech": 2,
    "bcs": 2, "undergraduate": 2, "graduate": 2, "degree": 2,
    "diploma": 1, "dae": 1, "associate degree": 1, "intermediate": 0, "fsc": 0,
}

PAKISTAN_CITIES = [
    "islamabad", "rawalpindi", "lahore", "karachi", "peshawar", "quetta", "multan",
    "faisalabad", "abbottabad", "haripur", "sialkot", "gujranwala", "hyderabad",
    "mardan", "swat", "gwadar", "bahawalpur", "sargodha",
]

ENTRY_LEVEL_HINTS = ["fresh graduate", "fresh grad", "entry level", "entry-level", "fresher",
                     "internship", "intern ", "trainee", "0-1 year", "0 to 1 year", "no experience"]


# -------------------------------------------------------------- text helpers
def _contains_term(text, term):
    """Whole-word match that also works for terms like c++, c#, node.js."""
    pattern = r"(?<![a-z0-9+#.])" + re.escape(term) + r"(?![a-z0-9+#])"
    return re.search(pattern, text) is not None


def _canonical(skill):
    """Lowercase a skill and map aliases to the canonical name (None if ambiguous)."""
    skill = str(skill).strip().lower()
    return SKILL_ALIASES[skill] if skill in SKILL_ALIASES else skill


def find_skills_in_text(text):
    """Return the set of vocabulary skills mentioned in free text."""
    text = (text or "").lower()
    found = set()
    for skill in SKILL_VOCABULARY:
        if _contains_term(text, skill):
            found.add(skill)
    for alias, canonical in SKILL_ALIASES.items():
        if canonical and _contains_term(text, alias):
            found.add(canonical)
    return found


def _as_text(value):
    """Flatten strings / lists / dicts into one lowercase string."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return " ".join(_as_text(v) for v in value.values())
    if isinstance(value, (list, tuple, set)):
        return " ".join(_as_text(v) for v in value)
    return str(value)


# "MS Excel", "Scrum Master" etc. must not be read as a master's degree
_NOT_EDUCATION = re.compile(
    r"scrum master|ms[ -](?:excel|office|word|sql|project|teams|access|powerpoint)|"
    r"master data|master of ceremon|masters? of ceremon", re.I)


def _education_level(text):
    """Highest education level mentioned in text, or None if nothing recognised."""
    text = (text or "").lower()
    text = _NOT_EDUCATION.sub(" ", text)
    best = None
    for keyword, level in EDUCATION_KEYWORDS.items():
        if _contains_term(text, keyword):
            best = level if best is None else max(best, level)
    return best


def _level_name(level):
    return {0: "intermediate", 1: "diploma", 2: "bachelor's degree",
            3: "master's degree", 4: "PhD"}.get(level, "not specified")


def _required_years(job_text):
    """Extract the minimum years of experience a job asks for (None if not stated)."""
    text = job_text.lower()
    # "2-4 years", "2 to 4 years"
    range_match = re.search(r"(\d+)\s*(?:-|–|to)\s*(\d+)\s*\+?\s*(?:years?|yrs?)", text)
    if range_match:
        return float(range_match.group(1))
    single = re.search(r"(\d+)\s*\+?\s*(?:years?|yrs?)", text)
    if single:
        return float(single.group(1))
    if any(hint in text for hint in ENTRY_LEVEL_HINTS):
        return 0.0
    return None


# ---------------------------------------------------------- component scores
def _score_skills(candidate_skills, job_skills):
    if not job_skills:
        return None, "No recognisable technical skills were found in the job description.", [], []
    matching = sorted(job_skills & candidate_skills)
    missing = sorted(job_skills - candidate_skills)
    if not candidate_skills:
        return None, "No candidate skills were provided, so skills were not scored.", [], sorted(job_skills)
    score = 100.0 * len(matching) / len(job_skills)
    detail = f"{len(matching)} of {len(job_skills)} skills named in the job were found in the profile."
    return score, detail, matching, missing


def _score_education(candidate_text, job_text):
    required = _education_level(job_text)
    if required is None:
        return None, "The job description does not state an education requirement."
    candidate = _education_level(candidate_text)
    if candidate is None:
        return None, f"Job asks for a {_level_name(required)}; no education details were provided."
    if candidate >= required:
        return 100.0, f"Candidate's {_level_name(candidate)} meets the {_level_name(required)} requirement."
    if candidate == required - 1:
        return 50.0, f"Candidate's {_level_name(candidate)} is one level below the {_level_name(required)} asked for."
    return 0.0, f"Candidate's {_level_name(candidate)} is below the {_level_name(required)} asked for."


def _score_experience(candidate_years, job_text):
    required = _required_years(job_text)
    if required is None:
        return None, "The job description does not state an experience requirement."
    if candidate_years is None:
        return None, f"Job asks for about {required:g} year(s); candidate experience was not provided."
    if required == 0:
        return 100.0, "Entry-level role: no minimum experience required."
    score = min(candidate_years / required, 1.0) * 100
    return score, f"Candidate has {candidate_years:g} year(s); job asks for about {required:g}."


def _score_certs_projects(profile, job_skills):
    certs = profile.get("certifications") or []
    projects = profile.get("projects") or []
    items = [_as_text(c) for c in certs] + [_as_text(p) for p in projects]
    if not items:
        return None, "No certifications or projects were provided."
    relevant = 0
    for item in items:
        mentioned = find_skills_in_text(item)
        if (mentioned & job_skills) if job_skills else mentioned:
            relevant += 1
    score = min(relevant / 2.0, 1.0) * 100  # two relevant items = full marks
    return score, f"{relevant} of {len(items)} listed certification(s)/project(s) relate to skills in the job."


# ------------------------------------------------------------ public API
def match_candidate_to_job(candidate_profile, job_description):
    """Compare a candidate profile with a job description.

    candidate_profile: dict with optional keys
        name, skills (list), education (str/list), experience_years (number),
        experience (str/list), certifications (list), projects (list),
        summary (str), location (str)
    job_description: plain text of the job posting
    """
    # --- validate input
    if not isinstance(candidate_profile, dict) or not candidate_profile:
        return {"status": "error",
                "message": "candidate_profile must be a non-empty object. Read the CV with read_cv first."}
    if not isinstance(job_description, str) or len(job_description.strip()) < 40:
        return {"status": "error",
                "message": "job_description is missing or too short (need at least a few sentences). "
                           "Ask the user to paste the full job description."}

    job_text = job_description.lower()
    job_skills = find_skills_in_text(job_text)

    # Candidate skills = the listed skills plus skills evidenced elsewhere in the profile
    listed = {_canonical(s) for s in (candidate_profile.get("skills") or [])}
    listed.discard(None)
    other_text = _as_text({k: v for k, v in candidate_profile.items() if k != "skills"})
    candidate_skills = listed | find_skills_in_text(other_text) | find_skills_in_text(_as_text(listed))

    # Candidate experience years (accept numbers or numeric strings)
    years = candidate_profile.get("experience_years")
    try:
        years = float(years) if years is not None else None
    except (TypeError, ValueError):
        years = None

    # --- score each component
    skill_score, skill_detail, matching, missing = _score_skills(candidate_skills, job_skills)
    edu_score, edu_detail = _score_education(_as_text(candidate_profile.get("education")), job_text)
    exp_score, exp_detail = _score_experience(years, job_text)
    cp_score, cp_detail = _score_certs_projects(candidate_profile, job_skills)

    components = {
        "skills": (skill_score, skill_detail),
        "experience": (exp_score, exp_detail),
        "education": (edu_score, edu_detail),
        "certs_projects": (cp_score, cp_detail),
    }

    # --- weighted total over the components that could be scored
    scored = {k: v for k, v in components.items() if v[0] is not None}
    if not scored:
        return {"status": "insufficient_data",
                "message": "Not enough information on either side to calculate a match. "
                           "Provide the candidate's skills/education/experience and a fuller job description.",
                "disclaimer": DISCLAIMER}

    total_weight = sum(WEIGHTS[k] for k in scored)
    match_percentage = sum(scored[k][0] * WEIGHTS[k] for k in scored) / total_weight

    breakdown = {}
    for key, (score, detail) in components.items():
        breakdown[key] = {
            "score_out_of_100": None if score is None else round(score),
            "base_weight_percent": WEIGHTS[key],
            "effective_weight_percent": round(100 * WEIGHTS[key] / total_weight, 1) if score is not None else 0,
            "detail": detail,
        }
    not_scored = [k for k, v in components.items() if v[0] is None]

    # --- location / work arrangement (informational, not scored)
    location_note = _location_note(candidate_profile.get("location"), job_text)

    result = {
        "status": "success",
        "match_percentage": round(match_percentage),
        "match_label": "Strong match" if match_percentage >= 75 else
                       "Moderate match" if match_percentage >= 50 else "Low match",
        "scoring_method": "Weighted average: skills 40%, experience 25%, education 20%, "
                          "certifications/projects 15%. Components with missing information are "
                          "excluded and the remaining weights are re-scaled.",
        "breakdown": breakdown,
        "components_not_scored": not_scored,
        "matching_skills": matching,
        "missing_skills": missing,
        "education_alignment": edu_detail,
        "experience_alignment": exp_detail,
        "location_note": location_note,
        "recommendations": _recommendations(missing, components, not_scored),
        "disclaimer": DISCLAIMER,
    }
    return result


def _location_note(candidate_location, job_text):
    remote = any(word in job_text for word in ("remote", "work from home", "wfh", "hybrid"))
    job_cities = [c for c in PAKISTAN_CITIES if _contains_term(job_text, c)]
    notes = []
    if job_cities:
        notes.append(f"Job mentions: {', '.join(city.title() for city in job_cities)}.")
    if remote:
        notes.append("Job mentions remote/hybrid work.")
    if not notes:
        return "The job description does not state a location or work arrangement."
    if candidate_location:
        cand = str(candidate_location).lower()
        if job_cities and not any(c in cand for c in job_cities) and not remote:
            notes.append(f"Candidate is in {candidate_location}; relocation or commuting may be needed.")
        elif job_cities and any(c in cand for c in job_cities):
            notes.append("Candidate's location matches.")
    else:
        notes.append("Candidate location was not provided.")
    return " ".join(notes)


def _recommendations(missing, components, not_scored):
    tips = []
    if missing:
        top = missing[:6]
        tips.append("Build or evidence these skills the job asks for (project, course, or certification): "
                    + ", ".join(top) + ".")
    edu_score = components["education"][0]
    if edu_score is not None and edu_score < 100:
        tips.append("Education is below the stated requirement. Consider applying anyway only if the "
                    "posting says equivalent experience is accepted, or plan further study.")
    exp_score = components["experience"][0]
    if exp_score is not None and exp_score < 100:
        tips.append("Experience is below the requested years. Highlight internships, freelance work, "
                    "and substantial projects to offset the gap.")
    cp_score = components["certs_projects"][0]
    if cp_score is not None and cp_score < 100:
        tips.append("Add one or two projects or certifications that use the job's key technologies.")
    if not_scored:
        names = {"skills": "skills", "experience": "experience", "education": "education",
                 "certs_projects": "certifications/projects"}
        tips.append("For a fuller estimate, provide: " + ", ".join(names[k] for k in not_scored) + ".")
    if not tips:
        tips.append("Profile aligns well with the posting. Tailor your CV wording to the job's keywords.")
    return tips
