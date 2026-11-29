import os
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./data/test_airvana.db"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-pytest-only-123456"
os.environ["GEMINI_API_KEY"] = ""

from app.core.config import get_settings  # noqa: E402

get_settings.cache_clear()

from app.core.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def _auth_headers(client: TestClient) -> dict:
    res = client.post(
        "/api/auth/signup",
        json={"email": "scan@example.com", "password": "StrongPassword123"},
    )
    assert res.status_code == 201
    return {"Authorization": "Bearer " + res.json()["access_token"]}


def _setup_household(client: TestClient, headers: dict) -> None:
    res = client.put(
        "/api/onboarding/profile",
        headers=headers,
        json={
            "location": "Bengaluru, India",
            "latitude": 12.97,
            "longitude": 77.59,
        },
    )
    assert res.status_code == 200


class FakeResponse:
    def __init__(self, text=None):
        self.text = text or (
            '{"observations":['
            '{"label":"Window direction","value":"east","confidence":0.82},'
            '{"label":"Air purifier","value":"visible","confidence":0.91}'
            "]}"
        )

    def raise_for_status(self):
        return None

    def json(self):
        return {
            "candidates": [
                {
                    "content": {
                        "parts": [{"text": self.text}]
                    }
                }
            ]
        }


def _settings(api_key: str) -> SimpleNamespace:
    return SimpleNamespace(GEMINI_API_KEY=api_key, GEMINI_MODEL="gemini-3.5-flash-lite")


def test_room_scan_stores_structured_observations_without_image():
    with TestClient(app) as client:
        headers = _auth_headers(client)
        _setup_household(client, headers)
        res = client.post(
            "/api/home-scan/analyze",
            headers=headers,
            data={"room_hint": "Bedroom"},
            files={"file": ("bedroom.jpg", b"\xff\xd8\xfftest", "image/jpeg")},
        )
        assert res.status_code == 201
        body = res.json()
        assert body["room_label"] == "Bedroom"
        assert body["source"] == "fallback"
        assert body["image_retained"] is False
        assert len(body["observations"]) >= 4
        assert "Window direction" in body["needs_confirmation"]

        listed = client.get("/api/home-scan", headers=headers)
        assert listed.status_code == 200
        assert listed.json()[0]["id"] == body["id"]


def test_gemini_room_scan_returns_confirmed_observations():
    with TestClient(app) as client:
        headers = _auth_headers(client)
        _setup_household(client, headers)
        with patch(
            "app.services.home_scan_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.home_scan_service.requests.post",
            return_value=FakeResponse(),
        ) as post:
            res = client.post(
                "/api/home-scan/analyze",
                headers=headers,
                data={"room_hint": "Living room"},
                files={"file": ("living.jpg", b"\xff\xd8\xfftest", "image/jpeg")},
            )
        assert res.status_code == 201
        body = res.json()
        assert body["source"] == "gemini"
        assert body["needs_confirmation"] == []
        assert body["observations"][0]["value"] == "east"
        request = post.call_args.kwargs["json"]["contents"][0]["parts"]
        assert "Living room" in request[0]["text"]
        assert request[1]["inline_data"]["mime_type"] == "image/jpeg"


def test_room_scan_rejects_non_image_uploads():
    with TestClient(app) as client:
        headers = _auth_headers(client)
        _setup_household(client, headers)
        res = client.post(
            "/api/home-scan/analyze",
            headers=headers,
            files={"file": ("notes.txt", b"not an image", "text/plain")},
        )
        assert res.status_code == 400


def test_room_scan_requires_authentication():
    with TestClient(app) as client:
        res = client.post(
            "/api/home-scan/analyze",
            files={"file": ("bedroom.jpg", b"\xff\xd8\xfftest", "image/jpeg")},
        )
        assert res.status_code == 401


def test_invalid_gemini_observations_fall_back():
    invalid = (
        '{"observations":['
        '{"label":"Window direction","value":"east; AQI is 158","confidence":0.9}'
        "]}"
    )
    with TestClient(app) as client:
        headers = _auth_headers(client)
        _setup_household(client, headers)
        with patch(
            "app.services.home_scan_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.home_scan_service.requests.post",
            return_value=FakeResponse(invalid),
        ):
            res = client.post(
                "/api/home-scan/analyze",
                headers=headers,
                files={"file": ("bedroom.jpg", b"\xff\xd8\xfftest", "image/jpeg")},
            )
        assert res.status_code == 201
        body = res.json()
        assert body["source"] == "fallback"
        assert all("158" not in item["value"] for item in body["observations"])


def test_unsupported_gemini_values_fall_back():
    unsupported = (
        '{"observations":['
        '{"label":"Air purifier","value":"Coway Airmega 300","confidence":0.95}'
        "]}"
    )
    with TestClient(app) as client:
        headers = _auth_headers(client)
        _setup_household(client, headers)
        with patch(
            "app.services.home_scan_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.home_scan_service.requests.post",
            return_value=FakeResponse(unsupported),
        ):
            res = client.post(
                "/api/home-scan/analyze",
                headers=headers,
                files={"file": ("bedroom.jpg", b"\xff\xd8\xfftest", "image/jpeg")},
            )
        assert res.status_code == 201
        body = res.json()
        assert body["source"] == "fallback"
        assert all("Coway" not in item["value"] for item in body["observations"])


def test_gemini_failure_falls_back():
    with TestClient(app) as client:
        headers = _auth_headers(client)
        _setup_household(client, headers)
        with patch(
            "app.services.home_scan_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.home_scan_service.requests.post",
            side_effect=RuntimeError("provider unavailable"),
        ):
            res = client.post(
                "/api/home-scan/analyze",
                headers=headers,
                files={"file": ("bedroom.jpg", b"\xff\xd8\xfftest", "image/jpeg")},
            )
        assert res.status_code == 201
        assert res.json()["source"] == "fallback"


def test_room_scans_are_scoped_to_household():
    with TestClient(app) as client:
        first_headers = _auth_headers(client)
        _setup_household(client, first_headers)
        created = client.post(
            "/api/home-scan/analyze",
            headers=first_headers,
            files={"file": ("bedroom.jpg", b"\xff\xd8\xfftest", "image/jpeg")},
        )
        assert created.status_code == 201

        second = client.post(
            "/api/auth/signup",
            json={"email": "scan-other@example.com", "password": "StrongPassword123"},
        )
        second_headers = {"Authorization": "Bearer " + second.json()["access_token"]}
        listed = client.get("/api/home-scan", headers=second_headers)
        assert listed.status_code == 200
        assert listed.json() == []
