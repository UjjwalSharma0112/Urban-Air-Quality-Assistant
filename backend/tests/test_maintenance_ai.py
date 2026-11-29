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
from app.services.maintenance_ai_service import _find_device, _find_room  # noqa: E402


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def _auth_headers(client: TestClient) -> dict:
    res = client.post(
        "/api/auth/signup",
        json={"email": "ai@example.com", "password": "StrongPassword123"},
    )
    assert res.status_code == 201
    return {"Authorization": "Bearer " + res.json()["access_token"]}


def _setup_household(client: TestClient, headers: dict) -> dict:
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
    bedroom = client.post(
        "/api/rooms",
        headers=headers,
        json={"name": "Bedroom", "room_type": "bedroom"},
    ).json()
    device = client.post(
        "/api/rooms/devices",
        headers=headers,
        json={
            "room_id": bedroom["id"],
            "device_type": "air_purifier",
            "brand_model": "Test Purifier",
        },
    ).json()
    return {"bedroom": bedroom, "device": device}


class FakeResponse:
    def __init__(self, payload: dict):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def _settings(api_key: str) -> SimpleNamespace:
    return SimpleNamespace(GEMINI_API_KEY=api_key, GEMINI_MODEL="gemini-3.5-flash-lite")


def test_room_and_device_binding_is_exact():
    room = SimpleNamespace(id="room-1", name="Bedroom")
    device = SimpleNamespace(
        id="device-1", device_type="air_purifier", brand_model="Test Purifier"
    )
    assert _find_room("Bedroom", [room]) == "room-1"
    assert _find_room("Guests bedroom", [room]) is None
    assert _find_device("purifier", [device]) == "device-1"
    assert _find_device("air purifier filter", [device]) is None


def test_fallback_suggestions_from_plain_language():
    with TestClient(app) as client:
        headers = _auth_headers(client)
        records = _setup_household(client, headers)

        res = client.post(
            "/api/maintenance/suggest",
            headers=headers,
            json={
                "text": "clean the kitchen chimney every 10 days and check the purifier filter in the bedroom weekly"
            },
        )
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "fallback"
        assert "standard suggestions" in body["notice"]
        assert "GEMINI_API_KEY" not in body["notice"]
        assert len(body["suggestions"]) == 2

        chimney = body["suggestions"][0]
        assert chimney["task_type"] == "kitchen_chimney"
        assert chimney["interval_days"] == 10

        purifier = body["suggestions"][1]
        assert purifier["task_type"] == "purifier_filter"
        assert purifier["interval_days"] == 7
        assert purifier["room_id"] == records["bedroom"]["id"]
        assert purifier["device_id"] == records["device"]["id"]


def test_gemini_suggestions_are_validated_before_return():
    fake = FakeResponse(
        {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "text": '{"suggestions":[{"task_type":"bogus",'
                                '"title":"Wash the balcony rug","interval_days":99999,'
                                '"notes":"Balcony rug","room_name":"Unknown room",'
                                '"device_label":"Mystery device","reason":"Balcony rug",'
                                '"source_phrase":"wash the balcony rug every 10 days"}]}'
                            }
                        ]
                    }
                }
            ]
        }
    )
    with TestClient(app) as client:
        headers = _auth_headers(client)
        _setup_household(client, headers)
        with patch(
            "app.services.maintenance_ai_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.maintenance_ai_service.requests.post", return_value=fake
        ) as post:
            res = client.post(
                "/api/maintenance/suggest",
                headers=headers,
                json={"text": "wash the balcony rug every 10 days"},
            )
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "gemini"
        assert body["notice"] is None
        suggestion = body["suggestions"][0]
        assert suggestion["task_type"] == "custom"
        assert suggestion["interval_days"] == 10
        assert suggestion["room_id"] is None
        assert suggestion["device_id"] is None
        assert suggestion["reason"] == "Balcony rug"
        assert post.call_args.kwargs["json"]["generationConfig"]["responseMimeType"] == "application/json"


def test_ungrounded_gemini_text_falls_back():
    fake = FakeResponse(
        {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "text": '{"suggestions":[{"task_type":"damp_dusting",'
                                '"title":"Dust the living room","interval_days":30,'
                                '"notes":"Follow the manufacturer manual",'
                                '"room_name":"","device_label":"",'
                                '"reason":"From your note",'
                                '"source_phrase":"dust the living room monthly"}]}'
                            }
                        ]
                    }
                }
            ]
        }
    )
    with TestClient(app) as client:
        headers = _auth_headers(client)
        _setup_household(client, headers)
        with patch(
            "app.services.maintenance_ai_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.maintenance_ai_service.requests.post", return_value=fake
        ):
            res = client.post(
                "/api/maintenance/suggest",
                headers=headers,
                json={"text": "dust the living room monthly"},
            )
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "fallback"
        assert "standard suggestions" in body["notice"]
        assert "Gemini" not in body["notice"]
        assert all(
            item["reason"] != "From your note" for item in body["suggestions"]
        )


def test_gemini_suggestions_keep_mixed_intervals_from_each_phrase():
    fake = FakeResponse(
        {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "text": json.dumps(
                                    {
                                        "suggestions": [
                                            {
                                                "task_type": "kitchen_chimney",
                                                "title": "Clean the kitchen chimney",
                                                "interval_days": 99999,
                                                "notes": "Kitchen chimney",
                                                "room_name": "",
                                                "device_label": "",
                                                "reason": "Kitchen chimney",
                                                "source_phrase": "clean the kitchen chimney every 10 days",
                                            },
                                            {
                                                "task_type": "purifier_filter",
                                                "title": "Check the purifier filter in the bedroom",
                                                "interval_days": 30,
                                                "notes": "Bedroom purifier",
                                                "room_name": "Bedroom",
                                                "device_label": "",
                                                "reason": "Bedroom purifier",
                                                "source_phrase": "check the purifier filter in the bedroom weekly",
                                            },
                                        ]
                                    }
                                )
                            }
                        ]
                    }
                }
            ]
        }
    )
    with TestClient(app) as client:
        headers = _auth_headers(client)
        records = _setup_household(client, headers)
        with patch(
            "app.services.maintenance_ai_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.maintenance_ai_service.requests.post", return_value=fake
        ):
            res = client.post(
                "/api/maintenance/suggest",
                headers=headers,
                json={
                    "text": "clean the kitchen chimney every 10 days and check the purifier filter in the bedroom weekly"
                },
            )
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "gemini"
        intervals = [item["interval_days"] for item in body["suggestions"]]
        assert intervals == [10, 7]
        assert body["suggestions"][1]["room_id"] == records["bedroom"]["id"]
        assert body["suggestions"][1]["device_id"] == records["device"]["id"]


def test_gemini_source_phrase_survives_reversed_suggestion_order():
    fake = FakeResponse(
        {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "text": json.dumps(
                                    {
                                        "suggestions": [
                                            {
                                                "task_type": "purifier_filter",
                                                "title": "Check the purifier filter in the bedroom",
                                                "interval_days": 30,
                                                "notes": "Bedroom purifier",
                                                "room_name": "Bedroom",
                                                "device_label": "",
                                                "reason": "Bedroom purifier",
                                                "source_phrase": "check the purifier filter in the bedroom weekly",
                                            },
                                            {
                                                "task_type": "kitchen_chimney",
                                                "title": "Clean the kitchen chimney",
                                                "interval_days": 99999,
                                                "notes": "Kitchen chimney",
                                                "room_name": "",
                                                "device_label": "",
                                                "reason": "Kitchen chimney",
                                                "source_phrase": "clean the kitchen chimney every 10 days",
                                            },
                                        ]
                                    }
                                )
                            }
                        ]
                    }
                }
            ]
        }
    )
    with TestClient(app) as client:
        headers = _auth_headers(client)
        records = _setup_household(client, headers)
        with patch(
            "app.services.maintenance_ai_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.maintenance_ai_service.requests.post", return_value=fake
        ):
            res = client.post(
                "/api/maintenance/suggest",
                headers=headers,
                json={
                    "text": "clean the kitchen chimney every 10 days and check the purifier filter in the bedroom weekly"
                },
            )
        assert res.status_code == 200
        body = res.json()
        assert [item["interval_days"] for item in body["suggestions"]] == [7, 10]
        assert body["suggestions"][0]["room_id"] == records["bedroom"]["id"]
        assert body["suggestions"][0]["device_id"] == records["device"]["id"]
        assert body["suggestions"][1]["room_id"] is None
        assert body["suggestions"][1]["device_id"] is None


def test_gemini_failure_falls_back_without_breaking_the_request():
    with TestClient(app) as client:
        headers = _auth_headers(client)
        _setup_household(client, headers)
        with patch(
            "app.services.maintenance_ai_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.maintenance_ai_service.requests.post",
            side_effect=RuntimeError("network down"),
        ):
            res = client.post(
                "/api/maintenance/suggest",
                headers=headers,
                json={"text": "dust the living room monthly"},
            )
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "fallback"
        assert "unavailable" in body["notice"]
        assert body["suggestions"][0]["task_type"] == "damp_dusting"
        assert body["suggestions"][0]["interval_days"] == 30


def test_empty_gemini_suggestions_fall_back_without_crashing():
    empty = FakeResponse({"candidates": [{"content": {"parts": [{"text": '{"suggestions":[]}'}]}}]})
    with TestClient(app) as client:
        headers = _auth_headers(client)
        _setup_household(client, headers)
        with patch(
            "app.services.maintenance_ai_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.maintenance_ai_service.requests.post",
            return_value=empty,
        ):
            res = client.post(
                "/api/maintenance/suggest",
                headers=headers,
                json={"text": "dust the living room monthly"},
            )
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "fallback"
        assert "standard suggestions" in body["notice"]
        assert "Gemini" not in body["notice"]
        assert len(body["suggestions"]) >= 1


def test_suggest_requires_household_and_auth():
    with TestClient(app) as client:
        headers = _auth_headers(client)
        res = client.post(
            "/api/maintenance/suggest",
            headers=headers,
            json={"text": "clean the chimney"},
        )
        assert res.status_code == 404

        client.cookies.clear()
        anonymous = client.post(
            "/api/maintenance/suggest", json={"text": "clean the chimney"}
        )
        assert anonymous.status_code == 401
