"""Structured career roadmap helper."""
from google import genai
from config import GEMINI_API_KEY, GEMINI_MODEL


def generate_career_roadmap(current_skills, education, target_career, experience_level="Beginner"):
    if not target_career.strip():
        return {"error": "Please specify a target career."}
    if not GEMINI_API_KEY:
        return {"error": "GEMINI_API_KEY is missing. Add it to .env."}
    prompt = f"""
Create a practical career roadmap for a job seeker in Pakistan.
Current skills: {current_skills}
Education: {education}
Target career: {target_career}
Experience level: {experience_level}

Return a realistic staged plan with:
1. Current strengths and likely gaps (label assumptions).
2. Learning sequence grouped into phases and a sensible timeline.
3. One practical portfolio project per phase.
4. Interview preparation topics.
5. Free or official learning resources with URLs only when you are confident they exist.
6. A short weekly routine.
Do not invent certificates, credentials, or guaranteed job outcomes. Use beginner-friendly English.
"""
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
        return {"roadmap": response.text or "No roadmap was generated."}
    except Exception as exc:
        return {"error": f"Roadmap generation failed: {exc}"}
