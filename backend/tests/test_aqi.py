import os
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./data/test_airvana.db"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-pytest-only-123456"
os.environ["GOOGLE_CLIENT_ID"] = "test-google-client-id.apps.googleusercontent.com"

from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models.aqi import AqiSnapshot  # noqa: E402
from app.services.aqi_service import (  # noqa: E402
    compute_aqi_from_pollutants,
    detect_material_change,
)


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def test_indian_and_us_aqi_scales_are_never_mixed():
    pollutants = {"PM2.5": 65.0, "PM10": 80.0, "NO2": 20.0, "O3": 30.0}

    in_aqi, in_cat, in_pollutant, _ = compute_aqi_from_pollutants(
        pollutants, "indian_cpcb"
    )
    us_aqi, us_cat, us_pollutant, _ = compute_aqi_from_pollutants(
        pollutants, "us_epa"
    )

    assert in_pollutant == "PM2.5"
    assert us_pollutant == "PM2.5"
    # Indian CPCB PM2.5 60-90 maps to 101-200 (Moderate)
    assert 101 <= in_aqi <= 200
    assert in_cat == "Moderate"
    # US EPA PM2.5 55.4-125.4 maps to 151-200 (Unhealthy)
    assert 151 <= us_aqi <= 200
    assert us_cat == "Unhealthy"


def test_material_change_detection():
    now = datetime.now(timezone.utc)
    prev = AqiSnapshot(
        household_id="h1",
        aqi_value=90,
        aqi_standard="indian_cpcb",
        category="Satisfactory",
        main_pollutant="PM2.5",
        pollutants_json={"PM2.5": 54.0},
        weather_json={},
        forecast_json=[],
        source="Open-Meteo",
        observed_at=now,
        fetched_at=now,
    )

    delta_small, changed_small = detect_material_change(
        prev, 98, "Satisfactory", "indian_cpcb"
    )
    assert delta_small == 8
    assert changed_small is False

    delta_large, changed_large = detect_material_change(
        prev, 130, "Moderate", "indian_cpcb"
    )
    assert delta_large == 40
    assert changed_large is True


def test_aqi_refresh_caching_and_offline_fallback():
    fake_payload = {
        "aqi": {
            "current": {
                "time": "2026-11-27T08:00",
                "pm2_5": 75.0,
                "pm10": 110.0,
                "nitrogen_dioxide": 25.0,
                "ozone": 40.0,
            },
            "hourly": {
                "time": ["2026-11-27T08:00", "2026-11-27T09:00", "2026-11-27T10:00"],
                "pm2_5": [75.0, 45.0, 35.0],
                "pm10": [110.0, 60.0, 50.0],
                "nitrogen_dioxide": [25.0, 20.0, 18.0],
                "ozone": [40.0, 35.0, 30.0],
            },
        },
        "weather": {
            "current": {
                "temperature_2m": 24.5,
                "relative_humidity_2m": 58,
                "wind_speed_10m": 11.2,
                "precipitation": 0.0,
                "weather_code": 1,
            }
        },
    }

    with TestClient(app) as client:
        signup = client.post(
            "/api/auth/signup",
            json={"email": "aqi@example.com", "password": "StrongPassword123"},
        )
        headers = {"Authorization": f"Bearer {signup.json()['access_token']}"}

        client.put(
            "/api/onboarding/profile",
            headers=headers,
            json={
                "location": "Bengaluru, India",
                "latitude": 12.97,
                "longitude": 77.59,
                "aqi_standard": "indian_cpcb",
                "household_size": 2,
            },
        )

        with patch(
            "app.services.aqi_service._fetch_open_meteo_payload",
            return_value=fake_payload,
        ) as mock_fetch:
            first = client.post("/api/aqi/refresh", headers=headers)
            assert first.status_code == 200
            data = first.json()
            assert data["aqi_standard"] == "indian_cpcb"
            assert data["snapshot"]["category"] == "Moderate"
            assert len(data["best_outdoor_windows"]) >= 1
            assert mock_fetch.call_count == 1

            # Second non-forced call within 15 min uses cache
            second = client.post("/api/aqi/refresh", headers=headers)
            assert second.status_code == 200
            assert mock_fetch.call_count == 1

        # Forced refresh while provider fails gracefully falls back to cached snapshot
        with patch(
            "app.services.aqi_service._fetch_open_meteo_payload",
            side_effect=RuntimeError("network down"),
        ):
            fallback = client.post("/api/aqi/refresh?force=true", headers=headers)
            assert fallback.status_code == 200
            assert fallback.json()["stale_notice"] is not None
            assert fallback.json()["snapshot"]["id"] == data["snapshot"]["id"]

        # Switch scale to US EPA
        switched = client.patch(
            "/api/aqi/standard",
            headers=headers,
            json={"aqi_standard": "us_epa"},
        )
        assert switched.status_code == 200
        assert switched.json()["aqi_standard"] == "us_epa"
        assert switched.json()["snapshot"]["category"] == "Unhealthy"
