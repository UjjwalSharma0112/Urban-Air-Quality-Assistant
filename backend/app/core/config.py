import os
from functools import lru_cache
from pathlib import Path
from typing import List
from urllib.parse import urlsplit

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PLACEHOLDER_JWT_SECRETS = {
    "change-me-in-production",
    "change-this-to-a-long-random-secret-in-production",
}


def _sqlite_url(path: Path) -> str:
    return f"sqlite:///{path.as_posix()}"


def _default_database_url() -> str:
    if os.getenv("VERCEL") == "1":
        return "sqlite:////tmp/airvana.db"
    return _sqlite_url(BACKEND_DIR / "data" / "airvana.db")


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env."""

    APP_NAME: str = "Airvana API"
    APP_ENV: str = "development"

    DATABASE_URL: str = _default_database_url()

    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7

    COOKIE_NAME: str = "bw_access_token"
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: str = "lax"

    GOOGLE_CLIENT_ID: str = ""
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    ENABLE_BACKGROUND_POLLING: bool = True

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def resolved_database_url(self) -> str:
        url = self.DATABASE_URL
        if os.getenv("VERCEL") == "1" and url.startswith("sqlite:///./"):
            return "sqlite:////tmp/airvana.db"
        if url.startswith("postgres://"):
            url = f"postgresql+psycopg://{url[len('postgres://'):]}"
        elif url.startswith("postgresql://"):
            url = f"postgresql+psycopg://{url[len('postgresql://'):]}"
        if url.startswith("sqlite:///") and not url.startswith("sqlite:///:memory:"):
            raw_path = url.replace("sqlite:///", "", 1)
            path = Path(raw_path)
            if not path.is_absolute():
                path = (BACKEND_DIR / path).resolve()
                return _sqlite_url(path)
        return url

    @property
    def database_summary(self) -> str:
        url = self.resolved_database_url
        if url.startswith("sqlite"):
            return "sqlite"
        parsed = urlsplit(url)
        database = parsed.path.lstrip("/") or "postgres"
        return f"postgres@{parsed.hostname or 'unknown'}/{database}"

    def validate_deployment_settings(self) -> None:
        if (
            os.getenv("VERCEL") == "1"
            and not self.resolved_database_url.startswith("postgresql+psycopg://")
        ):
            raise RuntimeError("DATABASE_URL must be a Postgres URL on Vercel")
        is_production = (
            self.APP_ENV.lower() == "production"
            or os.getenv("VERCEL") == "1"
            or os.getenv("VERCEL_ENV", "").lower() == "production"
        )
        jwt_secret = self.JWT_SECRET_KEY.strip()
        if is_production and (
            len(jwt_secret) < 32
            or jwt_secret in PLACEHOLDER_JWT_SECRETS
            or "change" in jwt_secret.lower()
        ):
            raise RuntimeError(
                "JWT_SECRET_KEY must be set to a long random value in production"
            )

    @property
    def allowed_origins_list(self) -> List[str]:
        return [
            origin.strip()
            for origin in self.ALLOWED_ORIGINS.split(",")
            if origin.strip()
        ]

    def ensure_sqlite_dir(self) -> None:
        url = self.resolved_database_url
        if url.startswith("sqlite:///") and not url.startswith("sqlite:///:memory:"):
            raw_path = url.replace("sqlite:///", "", 1)
            db_path = Path(raw_path)
            if db_path.parent and str(db_path.parent) not in (".", ""):
                db_path.parent.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
