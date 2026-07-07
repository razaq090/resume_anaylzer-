"""
models.py
---------
Pydantic models define the SHAPE of data flowing in and out of our API.

WHY do we need this?
    - FastAPI uses these classes to auto-validate incoming requests
      (e.g. reject a request if `job_role` is missing).
    - FastAPI uses them to auto-generate the interactive docs at /docs.
    - They act as a "contract" between backend and any future frontend:
      whoever calls our API knows exactly what JSON shape to expect back.
"""

from pydantic import BaseModel, Field
from typing import List, Optional


class ParsedResume(BaseModel):
    """What we extract from the uploaded file BEFORE sending to the AI."""
    raw_text: str
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    skills: List[str] = Field(default_factory=list)


class AnalyzeRequest(BaseModel):
    """What the /analyze endpoint expects the client to send."""
    resume_text: str
    job_role: str


class ResumeAnalysis(BaseModel):
    """
    What the AI gives back, reshaped into a strict schema.
    Using a strict schema (instead of a raw dict) means our frontend
    (or Postman, or a future teammate) always knows exactly which
    fields will exist, and FastAPI validates the AI's JSON against it.
    """
    score: int
    strengths: List[str]
    weaknesses: List[str]
    missing_skills: List[str]
    ats_issues: List[str]
    suggested_certifications: List[str]
    suggested_projects: List[str]
    interview_prep_topics: List[str]
    learning_roadmap: List[str]
