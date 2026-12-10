from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")


class Settings:
    APP_NAME: str = "TraceBack AI — The Lost & Found Detective"
    VERSION: str = "1.0.0"
    SECRET_KEY: str = os.getenv("TRACEBACK_SECRET_KEY", "traceback-detective-hackathon-secret")
    DB_PATH: Path = ROOT_DIR / "database" / "traceback.db"
    SCHEMA_PATH: Path = ROOT_DIR / "database" / "schema.sql"
    UPLOADS_DIR: Path = ROOT_DIR / "backend" / "uploads"
    FRONTEND_DIST_DIR: Path = ROOT_DIR / "frontend" / "dist"

    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "").strip()
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()


settings = Settings()
settings.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
settings.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
