from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
STORAGE_DIR = DATA_DIR / "documents"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # App
    app_name: str = "HECO Procurement Portal"
    environment: str = "development"

    # Database — SQLite for the sandbox MVP. Swap this URL to a
    # postgresql+psycopg:// DSN to move to PostgreSQL with no model changes.
    database_url: str = f"sqlite:///{DATA_DIR / 'heco_portal.db'}"

    # Auth
    jwt_secret: str = "dev-only-change-me-in-prod"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30  # spec: 30-minute idle timeout
    max_failed_logins: int = 5
    lockout_minutes: int = 15

    # Storage — local encrypted filesystem here; swap for an S3/Azure Blob
    # adapter in storage.py without touching the rest of the app.
    storage_dir: str = str(STORAGE_DIR)
    # AES-256 key (base64 urlsafe, 32 bytes). Generated on first run if absent.
    storage_key_file: str = str(DATA_DIR / ".storage_key")

    # CORS — Vite dev server
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # Scheduler tick (seconds) for event lifecycle transitions
    scheduler_interval_seconds: int = 15


@lru_cache
def get_settings() -> Settings:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    return Settings()


settings = get_settings()
