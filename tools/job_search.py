"""Tool 1: search_jobs

Searches the public web (through the Tavily Search API) for job postings in Pakistan.

Honesty rules built into this tool:
- It only returns what Tavily actually found. It never invents jobs, companies or links.
- A search result is NOT proof that a vacancy is still open, so every result is labelled
  "unverified".
- Tavily does not give a reliable posting date for job pages, so we report the date the
  search was run ("searched_on") and leave posting_date as None unless it is in the data.
- Fields such as company, location and experience are read from the result snippet.
  If the snippet does not state them, they are reported as None, not guessed.
"""

import re
from datetime import date
from urllib.parse import urlparse

from tavily import TavilyClient
from tavily.errors import (BadRequestError, ForbiddenError, InvalidAPIKeyError,
                           MissingAPIKeyError, UsageLimitExceededError)
from tavily.errors import TimeoutError as TavilyTimeoutError

import config

# Popular job boards used in Pakistan (first pass restricts the search to these)
JOB_BOARD_DOMAINS = [
    "rozee.pk", "mustakbil.com", "linkedin.com", "pk.indeed.com", "indeed.com",
    "bayt.com", "glassdoor.com", "jobz.pk", "brightspyre.com", "jobinpakistan.com",
]

PAKISTAN_CITIES = [
    "islamabad", "rawalpindi", "lahore", "karachi", "peshawar", "quetta", "multan",
    "faisalabad", "abbottabad", "haripur", "sialkot", "gujranwala", "hyderabad",
    "mardan", "swat", "gwadar", "bahawalpur", "sargodha",
]

INTERNSHIP_WORDS = ["internship", "intern ", "interns", "trainee", "apprentice"]
ENTRY_WORDS = ["fresh graduate", "fresh grad", "fresher", "entry level", "entry-level",
               "junior", "graduate engineer", "0-1 year", "0 to 1 year", "no experience"]
SENIOR_WORDS = ["senior", "lead ", "principal", "head of", "manager", "director", "architect"]

SALARY_RE = re.compile(
    r"(?:PKR|Rs\.?|Rupees)\s?[\d,]+(?:\s?(?:k|K))?(?:\s?(?:-|–|to)\s?(?:PKR|Rs\.?)?\s?[\d,]+(?:\s?(?:k|K))?)?",
    re.I)
EXPERIENCE_RE = re.compile(r"(\d+\s*(?:-|–|to)\s*\d+|\d+)\s*\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:relevant\s+)?experience"
                           r"|(?:minimum|at least)\s+(\d+)\s*(?:years?|yrs?)", re.I)


def _error(message, next_step=None):
    result = {"status": "error", "message": message}
    if next_step:
        result["next_step"] = next_step
    return result


def _source_name(url):
    host = urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def _is_listing_page(title, url):
    """True when the result looks like a list of jobs rather than one vacancy."""
    title_l = (title or "").lower()
    path = urlparse(url).path.lower()
    if re.match(r"^\s*[\d,]+\+?\s+.*\bjobs?\b", title_l):
        return True
    if re.search(r"\bjobs? in\b", title_l) and not re.search(r"\bhiring\b|\bat\b", title_l):
        return True
    return any(token in path for token in ("/jobs-in-", "/jobs/search", "/job-search", "/category/",
                                           "/jobs-by-", "/find-jobs"))


def _guess_company(title):
    """Pull a company name from common title patterns. Returns None if no clear pattern."""
    if not title:
        return None
    for pattern in (r"\bat\s+([A-Z][\w&.\- ]{2,40}?)(?:\s[-|–]|\s\(|$)",
                    r"^([A-Z][\w&.\- ]{2,40}?)\s+is hiring",
                    r"[-|–]\s*([A-Z][\w&.\- ]{2,40}?)(?:\s[-|–|]|$)"):
        match = re.search(pattern, title)
        if match:
            company = match.group(1).strip()
            if company.lower() not in ("rozee.pk", "indeed", "linkedin", "glassdoor", "mustakbil.com",
                                       "bayt.com", "pakistan", "jobs"):
                return company
    return None


def _guess_location(text):
    found = [city.title() for city in PAKISTAN_CITIES if re.search(rf"\b{city}\b", text.lower())]
    if re.search(r"\bremote\b", text.lower()):
        found.append("Remote")
    return ", ".join(dict.fromkeys(found)) or None


def _classify_level(text):
    text_l = " " + text.lower() + " "
    if any(word in text_l for word in INTERNSHIP_WORDS):
        return "internship"
    if any(word in text_l for word in ENTRY_WORDS):
        return "entry-level"
    if any(word in text_l for word in SENIOR_WORDS):
        return "experienced"
    if EXPERIENCE_RE.search(text):
        return "experienced"
    return "not stated"


def _parse_result(item, searched_on):
    title = (item.get("title") or "").strip()
    url = (item.get("url") or "").strip()
    snippet = (item.get("content") or "").strip()
    combined = f"{title}. {snippet}"

    experience_match = EXPERIENCE_RE.search(combined)
    salary_match = SALARY_RE.search(combined)
    listing = _is_listing_page(title, url)

    return {
        "job_title": title,
        "company": _guess_company(title),
        "location": _guess_location(combined),
        "experience_requirement": experience_match.group(0).strip() if experience_match else None,
        "job_level": _classify_level(combined),
        "salary_mentioned": salary_match.group(0).strip() if salary_match else None,
        "summary": snippet[:500],
        "application_url": url,
        "source": _source_name(url),
        "result_type": "listing_page" if listing else "likely_single_posting",
        "posting_date": item.get("published_date"),  # None unless the search provider gives one
        "searched_on": searched_on,
        "verification_status": "unverified: availability and details not confirmed with the employer",
    }


def _run_search(client, query, max_results, domains=None):
    kwargs = {"query": query, "search_depth": "basic", "max_results": max_results}
    if domains:
        kwargs["include_domains"] = domains
    return client.search(**kwargs).get("results", [])


def search_jobs(job_title, location="Pakistan", experience_level=None, employment_type=None,
                max_results=8):
    """Entry point called by the agent.

    job_title: e.g. "Python Developer"
    location: Pakistani city or "Pakistan" / "Remote"
    experience_level: e.g. "entry-level", "mid-level", "senior" (optional)
    employment_type: e.g. "internship", "full-time", "contract", "remote" (optional)
    """
    if not job_title or not str(job_title).strip():
        return _error("job_title is required (for example 'Python Developer').")
    if not config.TAVILY_API_KEY or "your_" in config.TAVILY_API_KEY:
        return _error("The Tavily API key is missing. Add TAVILY_API_KEY to the .env file.",
                      "Get a free key at tavily.com and restart the app.")

    try:
        max_results = max(1, min(int(max_results), 15))
    except (TypeError, ValueError):
        max_results = 8

    location = (location or "Pakistan").strip()
    parts = [str(job_title).strip(), (employment_type or "").strip(), (experience_level or "").strip()]
    keywords = " ".join(p for p in parts if p)
    where = location if "pakistan" in location.lower() else f"{location} Pakistan"
    query = f"{keywords} jobs in {where}"

    searched_on = date.today().isoformat()
    try:
        client = TavilyClient(api_key=config.TAVILY_API_KEY)
        board_results = _run_search(client, query, max_results, JOB_BOARD_DOMAINS)
        # second pass without domain limits to catch company career pages
        general_results = _run_search(client, f"{keywords} vacancy hiring {where} apply", max_results)
    except InvalidAPIKeyError:
        return _error("Tavily rejected the API key.", "Check TAVILY_API_KEY in .env.")
    except MissingAPIKeyError:
        return _error("The Tavily API key is missing.", "Add TAVILY_API_KEY to .env.")
    except UsageLimitExceededError:
        return _error("The Tavily usage limit has been reached.",
                      "Wait for the limit to reset or check your Tavily plan.")
    except (ForbiddenError, BadRequestError) as error:
        return _error(f"Tavily could not process the request: {error}")
    except TavilyTimeoutError:
        return _error("The search timed out.", "Try again in a moment.")
    except Exception as error:  # network problems and anything unexpected
        return _error(f"The job search failed: {error}",
                      "Check your internet connection and try again.")

    # merge, remove duplicate URLs, keep job-board hits first
    seen, merged = set(), []
    for item in board_results + general_results:
        url = (item.get("url") or "").strip()
        if url and url not in seen:
            seen.add(url)
            merged.append(item)

    if not merged:
        return {"status": "no_results",
                "message": f"The search returned no results for '{query}'.",
                "next_step": "Try a broader job title, a nearby city, or remove the experience filter.",
                "query_used": query, "searched_on": searched_on}

    jobs = [_parse_result(item, searched_on) for item in merged[: max_results * 2]]
    # single postings before listing pages
    jobs.sort(key=lambda job: job["result_type"] == "listing_page")
    jobs = jobs[:max_results]

    return {
        "status": "success",
        "query_used": query,
        "searched_on": searched_on,
        "result_count": len(jobs),
        "jobs": jobs,
        "important_notes": [
            "These are web search results. A listing does not prove the vacancy is still open.",
            "posting_date is None unless the source provided it; searched_on is the date of this search.",
            "Fields marked None were not stated in the search snippet. Open the link for full details.",
            "result_type 'listing_page' means the link is a page of many jobs, not a single vacancy.",
        ],
    }
