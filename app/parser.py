"""
services/parser.py
-------------------
This module's ONLY job is: "given a file, give me back clean text + a
few extracted fields (name/email/phone/skills)". Keeping it separate
from ai_service.py follows the SINGLE RESPONSIBILITY PRINCIPLE:
    - parser.py  -> knows about FILES (pdf/docx bytes -> text)
    - ai_service.py -> knows about the LLM (text -> analysis)
This makes each file small, testable, and easy to swap out
(e.g. if you later add OCR for scanned PDFs, you only touch this file).
"""

import re
import io
import pdfplumber
import docx  # python-docx

from app.models import ParsedResume

# A small curated skill list for a simple keyword-based skill extractor.
# WHY not just ask the AI for this too? Because a cheap regex pass here
# means we don't "waste" an LLM call just to find obvious keywords -
# we save the AI's reasoning budget for the harder, judgment-based parts.
COMMON_SKILLS = [
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
    "sql", "nosql", "postgresql", "mysql", "mongodb",
    "fastapi", "flask", "django", "react", "node.js", "docker", "kubernetes",
    "aws", "azure", "gcp", "terraform", "linux", "git", "ci/cd",
    "machine learning", "deep learning", "nlp", "pytorch", "tensorflow",
    "pandas", "numpy", "langchain", "rag",
]


def extract_text_from_pdf(file_bytes: bytes) -> str:
    text_chunks = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_chunks.append(page_text)
    return "\n".join(text_chunks)


def extract_text_from_docx(file_bytes: bytes) -> str:
    document = docx.Document(io.BytesIO(file_bytes))
    return "\n".join(p.text for p in document.paragraphs if p.text)


def extract_email(text: str) -> str | None:
    match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)
    return match.group(0) if match else None


def extract_phone(text: str) -> str | None:
    # Matches common formats like +92 300 1234567, (123) 456-7890, etc.
    match = re.search(r"(\+?\d[\d\s\-()]{8,}\d)", text)
    return match.group(0).strip() if match else None


def extract_skills(text: str) -> list[str]:
    text_lower = text.lower()
    return [skill for skill in COMMON_SKILLS if skill in text_lower]


def parse_resume(filename: str, file_bytes: bytes) -> ParsedResume:
    """Main entry point: routes to the right extractor based on extension."""
    if filename.lower().endswith(".pdf"):
        text = extract_text_from_pdf(file_bytes)
    elif filename.lower().endswith(".docx"):
        text = extract_text_from_docx(file_bytes)
    else:
        raise ValueError("Unsupported file type. Please upload a .pdf or .docx")

    if not text.strip():
        raise ValueError("Could not extract any text from this file. "
                          "It may be a scanned/image-based document.")

    return ParsedResume(
        raw_text=text,
        email=extract_email(text),
        phone=extract_phone(text),
        skills=extract_skills(text),
    )
