import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import app


def test_postgres_urls_use_psycopg_driver():
    postgres = Settings(
        _env_file=None,
        DATABASE_URL="postgres://user:pass@host.example/airvana?sslmode=require",
    )
    standard = Settings(
        _env_file=None,
        DATABASE_URL="postgresql://user:pass@host.example/airvana",
    )

    assert postgres.resolved_database_url == (
        "postgresql+psycopg://user:pass@host.example/airvana?sslmode=require"
    )
    assert standard.resolved_database_url == (
        "postgresql+psycopg://user:pass@host.example/airvana"
    )


def test_database_summary_hides_credentials():
    settings = Settings(
        _env_file=None,
        DATABASE_URL="postgres://user:secret@ep-pooler.example.neon.tech/airvana",
    )

    summary = settings.database_summary

    assert "secret" not in summary
    assert "user" not in summary
    assert summary == "postgres@ep-pooler.example.neon.tech/airvana"


def test_sqlite_url_is_unchanged():
    settings = Settings(_env_file=None, DATABASE_URL="sqlite:///./data/airvana.db")

    assert settings.resolved_database_url.endswith("/data/airvana.db")


def test_vercel_requires_postgres_url(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    settings = Settings(_env_file=None, DATABASE_URL="sqlite:///./data/airvana.db")

    with pytest.raises(RuntimeError, match="DATABASE_URL must be a Postgres URL"):
        settings.validate_deployment_settings()


def test_vercel_accepts_postgres_url(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    settings = Settings(
        _env_file=None,
        DATABASE_URL="postgresql://user:pass@host.example/airvana",
        JWT_SECRET_KEY="a-long-random-production-secret-value-1234567890",
    )

    settings.validate_deployment_settings()


def test_production_rejects_placeholder_jwt_secret(monkeypatch):
    monkeypatch.delenv("VERCEL", raising=False)
    settings = Settings(
        _env_file=None,
        APP_ENV="production",
        JWT_SECRET_KEY="change-me-in-production",
    )

    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY must be set"):
        settings.validate_deployment_settings()


def test_production_rejects_env_example_jwt_secret(monkeypatch):
    monkeypatch.delenv("VERCEL", raising=False)
    settings = Settings(
        _env_file=None,
        APP_ENV="production",
        JWT_SECRET_KEY="change-this-to-a-long-random-secret-in-production",
    )

    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY must be set"):
        settings.validate_deployment_settings()


def test_vercel_env_production_rejects_short_jwt_secret(monkeypatch):
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.setenv("VERCEL_ENV", "production")
    settings = Settings(
        _env_file=None,
        DATABASE_URL="sqlite:///./data/airvana.db",
        JWT_SECRET_KEY="short-secret",
    )

    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY must be set"):
        settings.validate_deployment_settings()


def test_local_development_allows_placeholder_jwt_secret(monkeypatch):
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.delenv("VERCEL_ENV", raising=False)
    settings = Settings(
        _env_file=None,
        APP_ENV="development",
        DATABASE_URL="sqlite:///./data/airvana.db",
        JWT_SECRET_KEY="change-me-in-production",
    )

    settings.validate_deployment_settings()


def test_app_startup_fails_on_vercel_sqlite(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")

    with pytest.raises(RuntimeError, match="DATABASE_URL must be a Postgres URL"):
        with TestClient(app):
            pass
