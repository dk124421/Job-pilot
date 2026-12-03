"""
JobPilot AI — Application Settings
Loads configuration from environment variables / .env file.
"""

from __future__ import annotations

import secrets
from pathlib import Path
from typing import List, Literal, Optional

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ───────────────────────────────────────────────────────────
    APP_NAME: str = "JobPilot AI"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"

    # ── Security ──────────────────────────────────────────────────────────────
    SECRET_KEY: str = secrets.token_urlsafe(32)
    JWT_SECRET: str = secrets.token_urlsafe(32)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ── Database ──────────────────────────────────────────────────────────────
    DATABASE_URL: str = "sqlite+aiosqlite:///./jobpilot.db"

    # ── Redis (optional) ──────────────────────────────────────────────────────
    REDIS_URL: Optional[str] = None

    # ── AI / ML ───────────────────────────────────────────────────────────────
    AI_PROVIDER: Literal["local", "openai", "gemini", "huggingface"] = "local"
    OPENAI_API_KEY: Optional[str] = None
    GEMINI_API_KEY: Optional[str] = None
    HUGGINGFACE_API_KEY: Optional[str] = None
    HUGGINGFACE_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    LOCAL_EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    LOCAL_LLM_ENABLED: bool = False

    # ── File Uploads ──────────────────────────────────────────────────────────
    UPLOAD_DIR: Path = Path("./uploads")
    MAX_UPLOAD_SIZE_MB: int = 10
    ALLOWED_RESUME_TYPES: str = (
        "application/pdf,"
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )

    @property
    def allowed_resume_mime_types(self) -> List[str]:
        return [t.strip() for t in self.ALLOWED_RESUME_TYPES.split(",")]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    # ── CORS ─────────────────────────────────────────────────────────────────
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    CORS_ORIGIN_REGEX: Optional[str] = r"https://.*\.vercel\.app"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",")]

    # ── Telegram ──────────────────────────────────────────────────────────────
    TELEGRAM_BOT_TOKEN: Optional[str] = None
    TELEGRAM_WEBHOOK_URL: Optional[str] = None

    # ── Job Sources ───────────────────────────────────────────────────────────
    JOB_SOURCES: str = "seed"
    ADZUNA_APP_ID: Optional[str] = None
    ADZUNA_APP_KEY: Optional[str] = None
    RAPIDAPI_KEY: Optional[str] = None

    @property
    def job_sources_list(self) -> List[str]:
        return [s.strip() for s in self.JOB_SOURCES.split(",")]

    # ── Logging ───────────────────────────────────────────────────────────────
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: Literal["json", "console"] = "console"

    # ── Rate Limiting ─────────────────────────────────────────────────────────
    RATE_LIMIT_PER_MINUTE: int = 60

    # ── Background Jobs ───────────────────────────────────────────────────────
    BACKGROUND_WORKER: Literal["fastapi", "celery"] = "fastapi"

    # ── Matching Weights (configurable) ──────────────────────────────────────
    MATCH_WEIGHT_SEMANTIC: float = 0.35
    MATCH_WEIGHT_SKILLS: float = 0.30
    MATCH_WEIGHT_EXPERIENCE: float = 0.15
    MATCH_WEIGHT_EDUCATION: float = 0.05
    MATCH_WEIGHT_LOCATION: float = 0.10
    MATCH_WEIGHT_ROLE: float = 0.05

    @field_validator("UPLOAD_DIR", mode="before")
    @classmethod
    def create_upload_dir(cls, v: str | Path) -> Path:
        p = Path(v)
        p.mkdir(parents=True, exist_ok=True)
        return p


settings = Settings()
