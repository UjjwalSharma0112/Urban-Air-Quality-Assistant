import os
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./data/test_airvana.db"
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


def _signup(client: TestClient, email: str) -> dict:
    res = client.post(
        "/api/auth/signup",
        json={"email": email, "password": "StrongPassword123"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_cross_user_household_ownership_isolation():
    with TestClient(app) as client:
        headers_a = _signup(client, "usera@example.com")
        headers_b = _signup(client, "userb@example.com")

        # User A creates profile, member, room, device, and maintenance task
        client.put(
            "/api/onboarding/profile",
            headers=headers_a,
            json={"location": "Mumbai, India", "latitude": 19.07, "longitude": 72.87},
        )
        member = client.post(
            "/api/onboarding/members",
            headers=headers_a,
            json={"display_name": "Sam", "age_group": "adult"},
        ).json()
        room = client.post(
            "/api/rooms",
            headers=headers_a,
            json={"name": "Bedroom", "room_type": "bedroom"},
        ).json()
        device = client.post(
            "/api/rooms/devices",
            headers=headers_a,
            json={"room_id": room["id"], "device_type": "air_purifier"},
        ).json()
        task = client.post(
            "/api/maintenance",
            headers=headers_a,
            json={"task_type": "damp_dusting", "room_id": room["id"]},
        ).json()

        # User B creates own household
        client.put(
            "/api/onboarding/profile",
            headers=headers_b,
            json={"location": "Pune, India", "latitude": 18.52, "longitude": 73.85},
        )

        # User B cannot access or mutate User A's records
        assert client.get("/api/rooms", headers=headers_b).json() == []
        assert client.delete(f"/api/onboarding/members/{member['id']}", headers=headers_b).status_code == 404
        assert client.delete(f"/api/rooms/{room['id']}", headers=headers_b).status_code == 404
        assert client.delete(f"/api/rooms/devices/{device['id']}", headers=headers_b).status_code == 404
        assert client.post(f"/api/maintenance/{task['id']}/complete", headers=headers_b).status_code == 404


def test_end_to_end_stage1_flow():
    fake_payload = {
        "aqi": {
            "current": {
                "time": "2026-11-27T08:00",
                "pm2_5": 80.0,
                "pm10": 95.0,
                "nitrogen_dioxide": 20.0,
                "ozone": 30.0,
            },
            "hourly": {"time": [], "pm2_5": [], "pm10": [], "nitrogen_dioxide": [], "ozone": []},
        },
        "weather": {
            "current": {
                "temperature_2m": 22.0,
                "relative_humidity_2m": 60,
                "wind_speed_10m": 9.0,
                "precipitation": 0.0,
                "weather_code": 0,
            }
        },
    }

    with TestClient(app) as client:
        headers = _signup(client, "flow@example.com")

        save_profile = client.put(
            "/api/onboarding/profile",
            headers=headers,
            json={
                "location": "Chennai, India",
                "latitude": 13.08,
                "longitude": 80.27,
                "aqi_standard": "indian_cpcb",
                "household_size": 3,
            },
        )
        assert save_profile.status_code == 200

        with patch("app.services.aqi_service._fetch_open_meteo_payload", return_value=fake_payload):
            aqi_res = client.post("/api/aqi/refresh", headers=headers)
            assert aqi_res.status_code == 200
            assert aqi_res.json()["snapshot"]["main_pollutant"] == "PM2.5"

        mask_res = client.get(
            "/api/masks/advice?activity=commute&has_facial_hair=false",
            headers=headers,
        )
        assert mask_res.status_code == 200
        assert mask_res.json()["main_pollutant"] == "PM2.5"
        assert mask_res.json()["source"] == "Open-Meteo Air Quality & Weather"

        overview = client.get("/api/protected/overview", headers=headers)
        assert overview.status_code == 200
        assert overview.json()["household_configured"] is True
