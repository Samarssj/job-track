"""
matcher/scorer.py
Scores a job description against your resume — same hybrid approach as
Clearance Desk (rule-based keyword/skill matching + optional Gemini pass
for nuance). Kept standalone here so it can be swapped for a direct import
of Clearance Desk's engine once that project is packaged as a library.
"""
from __future__ import annotations  # lets `str | None` etc. run on Python 3.9

import re
import json
import os
import time

# Broad taxonomy to check a resume against — this is the universe of skills
# we know how to detect, not what any one person has. Extend as needed.
SKILL_TAXONOMY = [
    # Languages
    "python", "javascript", "typescript", "java", "c++", "c#", "go", "rust", "sql",
    # Web / frameworks
    "react", "react.js", "node.js", "express", "flask", "django", "streamlit",
    "next.js", "vue", "angular", "fastapi",
    # Data / ML
    "machine learning", "deep learning", "nlp", "natural language processing",
    "scikit-learn", "tensorflow", "pytorch", "pandas", "numpy",
    "computer vision", "llm", "rag", "prompt engineering",
    # Cloud / infra
    "google cloud", "gcp", "aws", "azure", "docker", "kubernetes",
    "vertex ai", "dialogflow", "dialogflow cx", "gemini api", "cloud functions",
    "ci/cd", "terraform",
    # Data stores
    "mongodb", "postgresql", "mysql", "redis", "firebase",
    # Tools / practices
    "git", "github", "rest api", "graphql", "agile", "scrum",
]


def _skill_in_text(skill: str, text: str) -> bool:
    """Word-boundary match so short skills like 'go' or 'c#' don't false-positive
    inside unrelated words ('Google', 'background'). Falls back to substring
    for skills with symbols regex word-boundaries don't handle cleanly (c++, c#)."""
    if re.search(r"[^\w\s]", skill):
        return skill in text
    return re.search(rf"\b{re.escape(skill)}\b", text) is not None


def extract_skills(text: str, taxonomy: list[str] = None) -> list[str]:
    """Detect which known taxonomy skills appear in a piece of text —
    used for both resumes and job descriptions."""
    taxonomy = taxonomy or SKILL_TAXONOMY
    text = text.lower()
    return [s for s in taxonomy if _skill_in_text(s, text)]


def extract_resume_skills(resume_text: str, taxonomy: list[str] = None) -> list[str]:
    """Kept as a named alias for clarity at call sites."""
    return extract_skills(resume_text, taxonomy)


def rule_based_score(job_description: str, resume_skills: list[str] = None) -> dict:
    if not resume_skills:
        raise ValueError(
            "rule_based_score requires resume_skills — pass the output of "
            "extract_resume_skills(resume_text), or an explicit skill list."
        )
    resume_skill_set = {s.lower() for s in resume_skills}
    text = job_description.lower()

    # Required skills = what the JD actually asks for, not your full skillset.
    # A posting needing 4 skills you have all 4 of should score near 100,
    # regardless of how many other skills sit unused on your resume.
    jd_required_skills = extract_skills(job_description)

    if not jd_required_skills:
        # JD didn't mention any taxonomy skill we recognize — can't score
        # by coverage, so fall back to a neutral score rather than 0 or 100.
        return {
            "score": 50.0,
            "matched_skills": [],
            "missing_skills": [],
            "jd_required_skills": [],
            "seniority_flags": [],
            "note": "No recognized skills found in job description — score is a neutral fallback.",
        }

    matched = [s for s in jd_required_skills if s in resume_skill_set]
    missing = [s for s in jd_required_skills if s not in matched]

    missing_signal_words = ["senior", "5+ years", "10+ years", "lead", "manager", "director"]
    seniority_flags = [w for w in missing_signal_words if w in text]

    coverage = len(matched) / len(jd_required_skills)
    score = round(coverage * 100, 1)

    # Penalize likely-too-senior postings rather than hard-filtering them
    if seniority_flags:
        score = max(0, score - 15)

    return {
        "score": score,
        "matched_skills": matched,
        "missing_skills": missing,
        "jd_required_skills": jd_required_skills,
        "seniority_flags": seniority_flags,
    }


GEMINI_MODEL = "gemini-2.0-flash"  # fast/cheap — fine for a per-job scoring pass

_gemini_configured = False


def _ensure_gemini_configured(api_key: str):
    """Configure the SDK once per process rather than on every call."""
    global _gemini_configured
    if _gemini_configured:
        return
    import google.generativeai as genai
    genai.configure(api_key=api_key)
    _gemini_configured = True


def _extract_json(text: str) -> dict:
    """Gemini sometimes wraps JSON in ```json fences or adds stray text
    around it even when asked for JSON only — strip that defensively
    rather than trusting the model's formatting."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError(f"No JSON object found in Gemini response: {text[:200]!r}")
    return json.loads(match.group(0))


def gemini_refine_score(job_description: str, resume_text: str, api_key: str = None,
                         max_retries: int = 2) -> dict:
    """Second-pass fit judgment via Gemini: catches things keyword matching
    misses — adjacent/transferable skills, whether the title matches the
    actual duties, overall narrative fit. Returns a dict with score/reasoning,
    or a dict with score=None and an 'error' key on failure (never raises,
    so a flaky API call can't take down the whole pipeline run)."""
    api_key = api_key or os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return {"score": None, "reasoning": "No GEMINI_API_KEY set — skipped."}

    if not job_description.strip() or not resume_text.strip():
        return {"score": None, "reasoning": "Missing job description or resume text."}

    prompt = f"""You are screening a job posting for fit against a candidate's resume.

Score fit from 0-100 based on:
- Skill overlap, including adjacent/transferable skills (not just exact keyword matches)
- Whether the seniority level matches (don't penalize for lacking years if skills are strong)
- Whether the job title reflects duties the candidate is actually suited for

Return ONLY a JSON object, no other text, no markdown fences:
{{"score": <integer 0-100>, "reasoning": "<one sentence explaining the score>"}}

RESUME:
{resume_text[:3000]}

JOB DESCRIPTION:
{job_description[:3000]}
"""

    import google.generativeai as genai

    last_error = None
    for attempt in range(max_retries + 1):
        try:
            _ensure_gemini_configured(api_key)
            model = genai.GenerativeModel(GEMINI_MODEL)
            response = model.generate_content(
                prompt,
                generation_config={"temperature": 0.2, "max_output_tokens": 200},
            )
            parsed = _extract_json(response.text)

            score = parsed.get("score")
            if score is None:
                raise ValueError("Gemini response missing 'score' field.")
            score = max(0, min(100, int(score)))

            return {"score": score, "reasoning": parsed.get("reasoning", "")}

        except Exception as e:
            last_error = e
            if attempt < max_retries:
                time.sleep(1.5 * (attempt + 1))  # brief backoff before retrying
                continue

    return {"score": None, "reasoning": None, "error": f"Gemini call failed after retries: {last_error}"}


def score_job(job_description: str, resume_skills: list[str] = None, resume_text: str = None,
              use_gemini: bool = False) -> dict:
    if resume_skills is None:
        if not resume_text:
            raise ValueError("score_job requires either resume_skills or resume_text.")
        resume_skills = extract_resume_skills(resume_text)

    result = rule_based_score(job_description, resume_skills)
    if use_gemini and resume_text:
        gemini_result = gemini_refine_score(job_description, resume_text)
        result["gemini"] = gemini_result
        if gemini_result.get("score") is not None:
            # blend: 40% rule-based, 60% gemini judgment
            result["score"] = round(0.4 * result["score"] + 0.6 * gemini_result["score"], 1)
        elif gemini_result.get("error"):
            print(f"  [warn] Gemini scoring skipped: {gemini_result['error']}")
    return result
