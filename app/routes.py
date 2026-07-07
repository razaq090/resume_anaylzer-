"""
routes.py
---------
This file defines the HTTP "doors" into our app: what URLs exist,
what HTTP method they respond to, and what they do.

WHY separate routes.py from main.py?
    - main.py's only job becomes "create the app and plug routes in".
    - As the app grows (auth routes, user routes, report routes...),
      you can split into routes/resume.py, routes/auth.py, etc.
      without main.py ever getting messy.
"""

from fastapi import APIRouter, UploadFile, File, Form, HTTPException

from app.config import get_settings
from app.parser import parse_resume
from app.ai_service import analyze_resume
from app.models import ResumeAnalysis, AnalyzeRequest

router = APIRouter()
settings = get_settings()


@router.get("/health", tags=["health"])
def health_check():
    """
    WHY have a health check at all?
    When you deploy to Render/Railway, the hosting platform (and you,
    while debugging) needs a fast, no-dependency way to check "is the
    server even alive?" before worrying about anything more complex.
    """
    return {"status": "ok", "message": "Resume Analyzer API is running"}


@router.post("/upload", tags=["resume"])
async def upload_resume(file: UploadFile = File(...)):
    """
    Accepts a PDF/DOCX, parses it, and returns extracted text + fields.
    Split from /analyze so a frontend can show "here's what we found in
    your resume" BEFORE spending an AI call on the full analysis.
    """
    if not file.filename.lower().endswith(settings.allowed_extensions):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {settings.allowed_extensions}",
        )

    file_bytes = await file.read()
    size_mb = len(file_bytes) / (1024 * 1024)
    if size_mb > settings.max_upload_size_mb:
        raise HTTPException(
            status_code=400,
            detail=f"File too large ({size_mb:.1f}MB). "
                   f"Max is {settings.max_upload_size_mb}MB.",
        )

    try:
        parsed = parse_resume(file.filename, file_bytes)
    except ValueError as e:
        # WHY 422 instead of 500? A 4xx code tells the client "you sent
        # something we couldn't process" - it's THEIR input that's the
        # problem, not a bug on our server. That distinction matters a
        # lot once you have real users/logs to debug.
        raise HTTPException(status_code=422, detail=str(e))

    return parsed


@router.post("/analyze", response_model=ResumeAnalysis, tags=["resume"])
async def analyze(request: AnalyzeRequest):
    """
    Takes resume text + target job role, returns structured AI feedback.
    Kept as its own endpoint (rather than merged into /upload) so a
    client can re-analyze the SAME resume against different job roles
    without re-uploading the file each time.
    """
    if not request.resume_text.strip():
        raise HTTPException(status_code=422, detail="resume_text cannot be empty.")

    try:
        return analyze_resume(request.resume_text, request.job_role)
    except RuntimeError as e:
        # 502 = "we're fine, but the upstream AI service failed"
        raise HTTPException(status_code=502, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=500, detail=f"AI returned malformed data: {e}")
