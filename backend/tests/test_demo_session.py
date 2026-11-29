import os

import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./data/test_airvana.db"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-pytest-only-123456"
os.environ["GEMINI_API_KEY"] = ""

from app.core.config import get_settings  # noqa: E402

get_settings.cache_clear()

from app.core.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed_demo_data  # noqa: E402


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def test_public_demo_session_returns_token_and_cookie():
    with TestClient(app) as client:
        seed_demo_data()
        res = client.post("/api/auth/demo-session")
        assert res.status_code == 200
        body = res.json()
        assert body["access_token"]
        assert body["user"]["email"] == "demo@airvana.app"
        assert "bw_access_token=" in res.headers.get("set-cookie", "")

        me = client.get("/api/auth/me")
        assert me.status_code == 200
        assert me.json()["email"] == "demo@airvana.app"


def test_public_demo_session_is_unavailable_without_seeded_demo():
    with TestClient(app) as client:
        res = client.post("/api/auth/demo-session")
        assert res.status_code == 503
