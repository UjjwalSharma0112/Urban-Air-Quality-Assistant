import os
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./data/test_breathewise.db"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-pytest-only-123456"
os.environ["GOOGLE_CLIENT_ID"] = "test-google-client-id.apps.googleusercontent.com"

from app.core.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def test_health_is_public():
    with TestClient(app) as client:
        res = client.get("/api/health")
        assert res.status_code == 200
        assert res.json()["status"] == "ok"


def test_protected_routes_require_auth():
    with TestClient(app) as client:
        res_me = client.get("/api/auth/me")
        res_overview = client.get("/api/protected/overview")
        assert res_me.status_code == 401
        assert res_overview.status_code == 401


def test_signup_login_and_me_flow():
    with TestClient(app) as client:
        signup_res = client.post(
            "/api/auth/signup",
            json={
                "email": "Alex@example.com",
                "password": "StrongPassword123",
                "full_name": "Alex Rivera",
            },
        )
        assert signup_res.status_code == 201
        signup_data = signup_res.json()
        assert signup_data["user"]["email"] == "alex@example.com"
        assert signup_data["user"]["auth_provider"] == "local"
        token = signup_data["access_token"]
        assert token

        # Duplicate signup blocked
        dup_res = client.post(
            "/api/auth/signup",
            json={
                "email": "alex@example.com",
                "password": "StrongPassword123",
            },
        )
        assert dup_res.status_code == 409

        # Access protected endpoint with Bearer token
        me_res = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert me_res.status_code == 200
        assert me_res.json()["full_name"] == "Alex Rivera"

        overview_res = client.get(
            "/api/protected/overview",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert overview_res.status_code == 200
        assert overview_res.json()["authenticated"] is True

        # Wrong password rejected
        bad_login = client.post(
            "/api/auth/login",
            json={"email": "alex@example.com", "password": "WrongPassword"},
        )
        assert bad_login.status_code == 401

        # Valid login returns token
        good_login = client.post(
            "/api/auth/login",
            json={"email": "alex@example.com", "password": "StrongPassword123"},
        )
        assert good_login.status_code == 200
        assert good_login.json()["access_token"]


def test_google_auth_creates_and_authenticates_user():
    fake_claims = {
        "sub": "google-sub-999",
        "email": "google.user@example.com",
        "email_verified": True,
        "name": "Google User",
        "picture": "https://example.com/avatar.png",
        "iss": "https://accounts.google.com",
    }
    with TestClient(app) as client:
        with patch("app.services.auth_service.verify_google_id_token", return_value=fake_claims):
            res = client.post(
                "/api/auth/google",
                json={"credential": "fake-google-id-token-string"},
            )
        assert res.status_code == 200
        data = res.json()
        assert data["user"]["email"] == "google.user@example.com"
        assert data["user"]["auth_provider"] == "google"
        assert data["access_token"]

        me_res = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {data['access_token']}"},
        )
        assert me_res.status_code == 200
        assert me_res.json()["email"] == "google.user@example.com"
