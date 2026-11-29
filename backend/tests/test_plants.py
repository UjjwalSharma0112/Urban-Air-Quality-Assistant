import json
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
        json={"email": "plants@example.com", "password": "StrongPassword123"},
    )
    assert res.status_code == 201
    return {"Authorization": "Bearer " + res.json()["access_token"]}


def _setup_household(client: TestClient, headers: dict) -> None:
    profile = client.put(
        "/api/onboarding/profile",
        headers=headers,
        json={
            "location": "Bengaluru, India",
            "latitude": 12.97,
            "longitude": 77.59,
        },
    )
    assert profile.status_code == 200
    room = client.post(
        "/api/rooms",
        headers=headers,
        json={"name": "Bedroom", "room_type": "bedroom"},
    )
    assert room.status_code == 201


class FakeResponse:
    def __init__(self, payload: dict):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def _settings(api_key: str) -> SimpleNamespace:
    return SimpleNamespace(GEMINI_API_KEY=api_key, GEMINI_MODEL="gemini-3.5-flash-lite")


def _gemini_payload(answer: str) -> dict:
    return {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": json.dumps(
                                {"answer": answer}, ensure_ascii=False
                            )
                        }
                    ]
                }
            }
        ]
    }


def test_plant_fallback_without_gemini_key():
    with TestClient(app) as client:
        headers = _auth_headers(client)
        _setup_household(client, headers)
        res = client.post(
            "/api/plants/suggest",
            headers=headers,
            json={"question": "Which plant suits a low-light bedroom?"},
        )
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "fallback"
        assert "general plant guidance" in body["notice"]
        assert "GEMINI_API_KEY" not in body["notice"]
        assert "bright indirect light" in body["answer"]
        assert "Bedroom" in body["answer"]
        task = body["task_suggestion"]
        assert task["task_type"] == "plant_care"
        assert task["interval_days"] == 7
        assert "Which plant suits" in task["title"]
        assert "bright indirect light" in task["notes"]


def test_plant_task_suggestion_can_be_added_as_wellness_task():
    with TestClient(app) as client:
        headers = _auth_headers(client)
        _setup_household(client, headers)
        res = client.post(
            "/api/plants/suggest",
            headers=headers,
            json={"question": "How often should I water a pothos?"},
        )
        assert res.status_code == 200
        suggestion = res.json()["task_suggestion"]

        created = client.post(
            "/api/maintenance", headers=headers, json=suggestion
        )
        assert created.status_code == 201
        task = created.json()
        assert task["task_type"] == "plant_care"
        assert task["interval_days"] == 7
        assert task["title"] == suggestion["title"]
        assert task["notes"] == suggestion["notes"]

        defaults = client.get("/api/maintenance/defaults", headers=headers)
        assert defaults.status_code == 200
        assert any(
            item["task_type"] == "plant_care"
            and item["default_interval_days"] == 7
            for item in defaults.json()
        )


def test_gemini_plant_answer_is_returned_when_grounded():
    answer = (
        "A snake plant usually tolerates low light well. Water it only when the "
        "soil is dry, and keep it away from standing water."
    )
    with TestClient(app) as client:
        headers = _auth_headers(client)
        _setup_household(client, headers)
        with patch(
            "app.services.plant_ai_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.plant_ai_service.requests.post",
            return_value=FakeResponse(_gemini_payload(answer)),
        ) as post:
            res = client.post(
                "/api/plants/suggest",
                headers=headers,
                json={"question": "Which plant suits a low-light bedroom?"},
            )
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "gemini"
        assert body["notice"] is None
        assert body["answer"] == answer
        task = body["task_suggestion"]
        assert task["task_type"] == "plant_care"
        assert task["interval_days"] == 7
        assert "Which plant suits" in task["title"]
        assert answer in task["notes"]
        prompt = post.call_args.kwargs["json"]["contents"][0]["parts"][0]["text"]
        assert "Which plant suits a low-light bedroom?" in prompt
        assert "Bedroom" in prompt


def test_ungrounded_gemini_plant_answer_falls_back():
    answer = (
        "Keep it near the Window Room and water it on 2026-11-30 after checking "
        "the mystery indoor sensor."
    )
    with TestClient(app) as client:
        headers = _auth_headers(client)
        _setup_household(client, headers)
        with patch(
            "app.services.plant_ai_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.plant_ai_service.requests.post",
            return_value=FakeResponse(_gemini_payload(answer)),
        ):
            res = client.post(
                "/api/plants/suggest",
                headers=headers,
                json={"question": "Which plant suits a low-light bedroom?"},
            )
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "fallback"
        assert "unavailable" in body["notice"]
        assert "2026-11-30" not in body["answer"]


def test_gemini_invented_room_falls_back():
    answer = (
        "Place the pothos in your guest room and water it only when the soil "
        "feels dry to the touch."
    )
    with TestClient(app) as client:
        headers = _auth_headers(client)
        _setup_household(client, headers)
        with patch(
            "app.services.plant_ai_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.plant_ai_service.requests.post",
            return_value=FakeResponse(_gemini_payload(answer)),
        ):
            res = client.post(
                "/api/plants/suggest",
                headers=headers,
                json={"question": "Where should I keep a pothos?"},
            )
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "fallback"
        assert "Guest Room" not in body["answer"]


def test_gemini_invented_device_claim_falls_back():
    answer = (
        "Keep your ac away from the plant and water it only when the soil "
        "feels dry to the touch."
    )
    with TestClient(app) as client:
        headers = _auth_headers(client)
        _setup_household(client, headers)
        with patch(
            "app.services.plant_ai_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.plant_ai_service.requests.post",
            return_value=FakeResponse(_gemini_payload(answer)),
        ):
            res = client.post(
                "/api/plants/suggest",
                headers=headers,
                json={"question": "Where should I keep a pothos?"},
            )
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "fallback"
        assert "your ac" not in body["answer"].lower()


def test_gemini_partial_saved_room_token_is_not_a_saved_room():
    answer = (
        "Water your bedroom pothos only when the soil feels dry to the touch. "
        "A snake plant would also work well there."
    )
    with TestClient(app) as client:
        headers = _auth_headers(client)
        profile = client.put(
            "/api/onboarding/profile",
            headers=headers,
            json={"location": "Bengaluru, India"},
        )
        assert profile.status_code == 200
        assert (
            client.post(
                "/api/rooms",
                headers=headers,
                json={"name": "Guest Bedroom", "room_type": "guest_room"},
            ).status_code
            == 201
        )
        with patch(
            "app.services.plant_ai_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.plant_ai_service.requests.post",
            return_value=FakeResponse(_gemini_payload(answer)),
        ):
            res = client.post(
                "/api/plants/suggest",
                headers=headers,
                json={"question": "Where should I keep a pothos?"},
            )
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "fallback"
        assert "your bedroom pothos" not in body["answer"].lower()


def test_gemini_invented_aqi_falls_back():
    answer = (
        "Outdoor AQI is around 999 means keep the windows closed. Water your "
        "pothos only when the top soil is dry."
    )
    with TestClient(app) as client:
        headers = _auth_headers(client)
        _setup_household(client, headers)
        with patch(
            "app.services.plant_ai_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.plant_ai_service.requests.post",
            return_value=FakeResponse(_gemini_payload(answer)),
        ):
            res = client.post(
                "/api/plants/suggest",
                headers=headers,
                json={"question": "Should I open the window for my pothos?"},
            )
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "fallback"
        assert "AQI 999" not in body["answer"]


def test_gemini_keeps_generic_plant_terms_and_saved_room_tokens():
    answer = (
        "A pothos can handle a bathroom with a window. In your Guest Bedroom, "
        "keep it away from the AC vent and water when the soil dries."
    )
    with TestClient(app) as client:
        headers = _auth_headers(client)
        _setup_household(client, headers)
        assert (
            client.post(
                "/api/rooms",
                headers=headers,
                json={"name": "Guest Bedroom", "room_type": "guest_room"},
            ).status_code
            == 201
        )
        with patch(
            "app.services.plant_ai_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.plant_ai_service.requests.post",
            return_value=FakeResponse(_gemini_payload(answer)),
        ):
            res = client.post(
                "/api/plants/suggest",
                headers=headers,
                json={"question": "Where should I keep a pothos?"},
            )
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "gemini"
        assert body["answer"] == answer


def test_plant_prompt_excludes_other_households_rooms():
    answer = (
        "A snake plant usually tolerates low light well. Water it only when the "
        "soil is dry, and keep it away from standing water."
    )
    with TestClient(app) as client:
        headers = _auth_headers(client)
        _setup_household(client, headers)

        other = client.post(
            "/api/auth/signup",
            json={
                "email": "other@example.com",
                "password": "StrongPassword123",
            },
        )
        assert other.status_code == 201
        other_headers = {
            "Authorization": "Bearer " + other.json()["access_token"]
        }
        assert (
            client.put(
                "/api/onboarding/profile",
                headers=other_headers,
                json={"location": "Chennai, India"},
            ).status_code
            == 200
        )
        assert (
            client.post(
                "/api/rooms",
                headers=other_headers,
                json={"name": "Secret Room", "room_type": "study"},
            ).status_code
            == 201
        )

        with patch(
            "app.services.plant_ai_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.plant_ai_service.requests.post",
            return_value=FakeResponse(_gemini_payload(answer)),
        ) as post:
            res = client.post(
                "/api/plants/suggest",
                headers=headers,
                json={"question": "Which plant suits a low-light bedroom?"},
            )
        assert res.status_code == 200
        prompt = post.call_args.kwargs["json"]["contents"][0]["parts"][0]["text"]
        assert "Bedroom" in prompt
        assert "Secret Room" not in prompt


def test_gemini_failure_falls_back_without_breaking_request():
    with TestClient(app) as client:
        headers = _auth_headers(client)
        _setup_household(client, headers)
        with patch(
            "app.services.plant_ai_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.plant_ai_service.requests.post",
            side_effect=RuntimeError("network down"),
        ):
            res = client.post(
                "/api/plants/suggest",
                headers=headers,
                json={"question": "How often should I water a pothos?"},
            )
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "fallback"
        assert "unavailable" in body["notice"]


def test_plant_suggestion_requires_household_and_auth():
    with TestClient(app) as client:
        headers = _auth_headers(client)
        res = client.post(
            "/api/plants/suggest",
            headers=headers,
            json={"question": "Which plant suits a low-light bedroom?"},
        )
        assert res.status_code == 404

        client.cookies.clear()
        anonymous = client.post(
            "/api/plants/suggest",
            json={"question": "Which plant suits a low-light bedroom?"},
        )
        assert anonymous.status_code == 401
