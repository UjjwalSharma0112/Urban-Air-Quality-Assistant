import os
from datetime import datetime, timezone

import pytest

os.environ["DATABASE_URL"] = "sqlite:///./data/test_airvana.db"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-pytest-only-123456"
os.environ["GOOGLE_CLIENT_ID"] = "test-google-client-id.apps.googleusercontent.com"

from app.models.aqi import AqiSnapshot  # noqa: E402
from app.services.mask_service import build_mask_guidance  # noqa: E402


def _make_snapshot(main_pollutant: str, aqi_value: int, category: str) -> AqiSnapshot:
    now = datetime.now(timezone.utc)
    return AqiSnapshot(
        household_id="h1",
        aqi_value=aqi_value,
        aqi_standard="indian_cpcb",
        category=category,
        main_pollutant=main_pollutant,
        pollutants_json={main_pollutant: 95.0},
        weather_json={},
        forecast_json=[],
        source="Open-Meteo Air Quality & Weather",
        observed_at=now,
        fetched_at=now,
    )


def test_mask_guidance_particulate_vs_gas_and_no_n100_threshold_mapping():
    pm_snapshot = _make_snapshot("PM2.5", 320, "Very Poor")
    pm_advice = build_mask_guidance(
        pm_snapshot, activity="commute", has_facial_hair=True
    )
    assert pm_advice.primary_concern_type == "particulate"
    assert any("N95" in opt or "FFP2" in opt for opt in pm_advice.recommended_options)
    assert any("Facial hair" in item.title for item in pm_advice.fit_and_use_checklist)
    combined_text = " ".join(pm_advice.recommended_options + [pm_advice.summary])
    assert "N99" not in combined_text
    assert "N100" not in combined_text

    gas_snapshot = _make_snapshot("O3", 140, "Moderate")
    gas_advice = build_mask_guidance(gas_snapshot, activity="exercise")
    assert gas_advice.primary_concern_type == "gas_or_vapour"
    assert "do not filter gases" in gas_advice.summary.lower()
