"""
main.py
-------
The entrypoint. Running `uvicorn app.main:app --reload` starts here.

WHY is this file so small?
    Because all the real logic lives in routes.py, services/, models.py,
    and config.py. main.py's job is just ASSEMBLY: build the FastAPI
    app object, attach middleware/routers, done. This is the same
    "separation of concerns" idea used across the whole project -
    each file has ONE clear job.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.routes import router

app = FastAPI(
    title="AI Resume Analyzer",
    description="Upload a resume, pick a target role, get AI-powered feedback.",
    version="1.0.0",
)

# WHY CORS middleware? Without it, a browser-based frontend running on
# a different origin (e.g. localhost:3000 or your Netlify site) would
# be BLOCKED by the browser from calling this API, even though the API
# itself works fine (e.g. via curl or Postman). This is a browser
# security feature, not a bug - CORS explicitly opts back in.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten this to your real frontend domain in production
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.mount("/", StaticFiles(directory="app/static", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
