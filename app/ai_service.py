"""
services/ai_service.py
-----------------------
This module's ONLY job is: talk to the LLM API and turn its reply into
a validated ResumeAnalysis object.

WHY Anthropic's Claude API instead of OpenAI (like the original plan)?
    - You already have Anthropic API experience from earlier projects.
    - Functionally it's a drop-in swap - only this ONE file changes.
      That's the whole point of separating "AI logic" from the rest of
      the app: the routes, parser, and models don't care WHICH provider
      you use.
    - If you ever want to switch back to OpenAI, you'd only rewrite the
      call_ai() function below - nothing else in the project changes.
"""

import json
import re
from groq import Groq, APIError

from app.config import get_settings
from app.prompts import RESUME_ANALYSIS_PROMPT
from app.models import ResumeAnalysis

settings = get_settings()
client = Groq(api_key=settings.groq_api_key)


def _extract_json(raw_text: str) -> dict:
    """
    LLMs sometimes wrap JSON in ```json fences or add stray text even
    when told not to. This helper defensively pulls out just the JSON
    object so json.loads() doesn't blow up.
    """
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```json|^```|```$", "", cleaned, flags=re.MULTILINE).strip()
    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    if not match:
        raise ValueError("AI response did not contain valid JSON.")
    return json.loads(match.group(0))


def analyze_resume(resume_text: str, job_role: str) -> ResumeAnalysis:
    prompt = RESUME_ANALYSIS_PROMPT.format(resume_text=resume_text, job_role=job_role)

    try:
        response = client.chat.completions.create(
            model=settings.ai_model,
            max_tokens=1500,
            messages=[{"role": "user", "content": prompt}],
        )
    except APIError as e:
        # WHY catch this here? So a network/API hiccup becomes a clean
        # error the route can turn into an HTTP 502, instead of a raw
        # traceback leaking to the user.
        raise RuntimeError(f"AI provider error: {e}") from e

    raw_text = response.choices[0].message.content

    data = _extract_json(raw_text)
    return ResumeAnalysis(**data)  # Pydantic validates the AI's output here
