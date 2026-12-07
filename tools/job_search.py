"""Grounded job search using Gemini's Google Search grounding."""
import json
from google import genai
from google.genai import types
from config import GEMINI_API_KEY, GEMINI_MODEL


def search_jobs(job_title, location="Pakistan", experience_level="Any", employment_type="Any", limit=8):
    """Search the public web for real vacancies and return grounded source links."""
    if not GEMINI_API_KEY:
        return {"error": "GEMINI_API_KEY is missing. Add it to your .env file and restart the app."}

    query = (
        f"Find current or recently posted job vacancies in Pakistan for {job_title}. "
        f"Location: {location}. Experience: {experience_level}. "
        f"Employment type: {employment_type}. Return up to {min(int(limit), 12)} relevant results. "
        "Prioritize official company career pages and reputable job boards. "
        "For each result provide title, company, location, experience, employment type, salary only "
        "if explicitly stated, short description, posting date if visible, and direct application URL. "
        "Do not invent missing details. Clearly mark anything you cannot verify."
    )
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=query,
            config=types.GenerateContentConfig(
                tools=[types.Tool(google_search=types.GoogleSearch())],
                temperature=0.2,
            ),
        )
        text = response.text or "No readable search results were returned."
        sources = []
        try:
            candidate = response.candidates[0]
            metadata = getattr(candidate, "grounding_metadata", None)
            chunks = getattr(metadata, "grounding_chunks", None) or []
            for chunk in chunks:
                web = getattr(chunk, "web", None)
                if web and getattr(web, "uri", None):
                    sources.append({"title": getattr(web, "title", "Source"), "url": web.uri})
        except (AttributeError, IndexError, TypeError):
            pass
        # Deduplicate source URLs while preserving order.
        seen, unique_sources = set(), []
        for source in sources:
            if source["url"] not in seen:
                seen.add(source["url"])
                unique_sources.append(source)
        return {
            "query": query,
            "results": text,
            "sources": unique_sources,
            "notice": "Search-grounded results. Check each employer page for current availability before applying."
        }
    except Exception as exc:
        return {"error": f"Job search failed: {exc}. Check your internet connection and Gemini API access."}
