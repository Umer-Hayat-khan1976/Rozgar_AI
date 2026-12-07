"""Transparent profile-to-job matching estimate."""
import re

SKILL_TERMS = [
    "python", "java", "javascript", "typescript", "c++", "sql", "postgresql", "mysql",
    "machine learning", "deep learning", "artificial intelligence", "ai", "nlp",
    "computer vision", "langchain", "langgraph", "rag", "llm", "fastapi", "flask",
    "django", "streamlit", "react", "node.js", "git", "linux", "docker", "kubernetes",
    "aws", "azure", "gcp", "networking", "tcp/ip", "data analysis", "pandas",
    "numpy", "power bi", "excel", "communication", "project management"
]


def _normalise(text):
    return re.sub(r"\s+", " ", str(text or "").lower())


def match_candidate_to_job(candidate_profile, job_description):
    profile = _normalise(candidate_profile)
    job = _normalise(job_description)
    if not profile.strip() or not job.strip():
        return {"error": "Both candidate profile and job description are required."}

    required_skills = [skill for skill in SKILL_TERMS if skill in job]
    matching = [skill for skill in required_skills if skill in profile]
    missing = [skill for skill in required_skills if skill not in profile]
    skill_score = (len(matching) / len(required_skills) * 100) if required_skills else None

    # Lightweight transparent indicators. Missing words in a CV are not proof of ineligibility.
    education_terms = ["bachelor", "master", "bs ", "b.s", "ms ", "m.s", "degree", "graduate"]
    experience_terms = ["years of experience", "year of experience", "fresh graduate", "entry level", "internship"]
    education_evidence = any(term in profile for term in education_terms)
    experience_evidence = any(term in profile for term in experience_terms)

    # Weighted estimate. Unknown categories receive a neutral 50 rather than being scored as absent.
    skill_component = skill_score if skill_score is not None else 50
    education_component = 75 if education_evidence else 50
    experience_component = 75 if experience_evidence else 50
    project_component = 70 if any(w in profile for w in ["project", "certification", "certificate"]) else 50
    total = round(skill_component * .40 + education_component * .20 +
                  experience_component * .25 + project_component * .15)

    return {
        "match_percentage": total,
        "matching_skills": matching,
        "missing_or_unmentioned_skills": missing,
        "required_skills_detected": required_skills,
        "education_evidence_found": education_evidence,
        "experience_evidence_found": experience_evidence,
        "scoring": {
            "technical_skills_40_percent": round(skill_component, 1),
            "education_20_percent": education_component,
            "experience_25_percent": experience_component,
            "projects_certifications_15_percent": project_component,
        },
        "assessment": "Indicative profile match only. It is not an employer eligibility decision or a hiring probability.",
        "important": "An unmentioned skill or qualification may still be held by the candidate. Verify missing items manually."
    }
