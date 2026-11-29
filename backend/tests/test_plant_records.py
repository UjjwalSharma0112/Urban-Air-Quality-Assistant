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


def _setup_household(client: TestClient, headers: dict) -> str:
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
    return room.json()["id"]


def test_plant_records_support_create_update_and_delete():
    with TestClient(app) as client:
        headers = _auth_headers(client)
        room_id = _setup_household(client, headers)

        created = client.post(
            "/api/plants/records",
            headers=headers,
            json={
                "room_id": room_id,
                "name": "Snake plant",
                "species": "Dracaena trifasciata",
                "light_level": "low",
                "last_watered": "2026-11-20",
                "next_review": "2026-11-27",
                "notes": "Check soil before watering.",
            },
        )
        assert created.status_code == 201
        record = created.json()
        assert record["name"] == "Snake plant"
        assert record["room_id"] == room_id

        listed = client.get("/api/plants/records", headers=headers)
        assert listed.status_code == 200
        assert [item["id"] for item in listed.json()] == [record["id"]]

        updated = client.patch(
            f"/api/plants/records/{record['id']}",
            headers=headers,
            json={"notes": "Water only when dry.", "next_review": "2026-12-04"},
        )
        assert updated.status_code == 200
        assert updated.json()["notes"] == "Water only when dry."
        assert updated.json()["next_review"] == "2026-12-04"

        deleted = client.delete(
            f"/api/plants/records/{record['id']}", headers=headers
        )
        assert deleted.status_code == 204
        assert client.get("/api/plants/records", headers=headers).json() == []


def test_plant_record_rejects_unknown_room():
    with TestClient(app) as client:
        headers = _auth_headers(client)
        _setup_household(client, headers)
        res = client.post(
            "/api/plants/records",
            headers=headers,
            json={"room_id": "unknown-room", "name": "Pothos"},
        )
        assert res.status_code == 404


def test_plant_records_require_authentication():
    with TestClient(app) as client:
        assert client.get("/api/plants/records").status_code == 401
        assert (
            client.post(
                "/api/plants/records",
                json={"name": "Pothos"},
            ).status_code
            == 401
        )


def test_plant_records_are_scoped_to_household():
    with TestClient(app) as client:
        first_headers = _auth_headers(client)
        _setup_household(client, first_headers)
        created = client.post(
            "/api/plants/records",
            headers=first_headers,
            json={"name": "Pothos"},
        )
        assert created.status_code == 201
        record_id = created.json()["id"]

        second = client.post(
            "/api/auth/signup",
            json={
                "email": "plants-other@example.com",
                "password": "StrongPassword123",
            },
        )
        second_headers = {"Authorization": "Bearer " + second.json()["access_token"]}
        _setup_household(client, second_headers)

        patched = client.patch(
            f"/api/plants/records/{record_id}",
            headers=second_headers,
            json={"name": "Stolen plant"},
        )
        assert patched.status_code == 404

        deleted = client.delete(
            f"/api/plants/records/{record_id}", headers=second_headers
        )
        assert deleted.status_code == 404
