"""
config.py
---------
This file is the single place where the app reads its settings
(API keys, model name, upload limits) from environment variables.

WHY a separate config file?
    - We NEVER hardcode secrets (like API keys) directly in our code.
    - Instead, we read them from a `.env` file (which is git-ignored,
      so it's never pushed to GitHub).
    - Pydantic's BaseSettings validates that required variables exist
      and gives us nice auto-complete + type checking everywhere else
      in the app (e.g. `settings.anthropic_api_key`).
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    # --- AI provider settings ---
    groq_api_key: str = ""               # your Groq API key
    ai_model: str = "llama-3.3-70b-versatile"    # which model to call

    # --- App settings ---
    max_upload_size_mb: int = 5
    allowed_extensions: tuple = (".pdf", ".docx")
    upload_dir: str = "uploads"


@lru_cache()  # WHY: lru_cache means Settings() is built only ONCE,
              # then reused everywhere (small performance + consistency win).
def get_settings() -> Settings:
    return Settings()
