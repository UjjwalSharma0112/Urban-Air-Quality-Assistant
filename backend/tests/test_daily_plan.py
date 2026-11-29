import json
import os
from datetime import datetime, timedelta, timezone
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
from app.schemas.aqi import BestOutdoorWindow  # noqa: E402
from app.schemas.daily_plan import DailyPlanContent, DailyPlanRecommendation  # noqa: E402
from app.services.daily_plan_service import _validate_grounding  # noqa: E402


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def _auth_headers(client: TestClient, email: str) -> dict:
    res = client.post(
        "/api/auth/signup",
        json={"email": email, "password": "StrongPassword123"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _setup_household(
    client: TestClient, headers: dict, household_size: int = 2
) -> None:
    res = client.put(
        "/api/onboarding/profile",
        headers=headers,
        json={
            "location": "Bengaluru, India",
            "latitude": 12.97,
            "longitude": 77.59,
            "aqi_standard": "indian_cpcb",
            "household_size": household_size,
        },
    )
    assert res.status_code == 200


def _settings(api_key: str) -> SimpleNamespace:
    return SimpleNamespace(GEMINI_API_KEY=api_key, GEMINI_MODEL="gemini-3.5-flash-lite")


class FakeResponse:
    def __init__(self, payload: dict):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def _fake_aqi_payload() -> dict:
    return {
        "aqi": {
            "current": {
                "time": "2026-11-28T08:00",
                "pm2_5": 75.0,
                "pm10": 110.0,
                "nitrogen_dioxide": 25.0,
                "ozone": 40.0,
            },
            "hourly": {
                "time": ["2026-11-28T08:00", "2026-11-28T09:00"],
                "pm2_5": [75.0, 45.0],
                "pm10": [110.0, 60.0],
                "nitrogen_dioxide": [25.0, 20.0],
                "ozone": [40.0, 35.0],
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


def _gemini_payload(
    *recommendations: dict, summary: str = "A short validated plan."
) -> dict:
    return {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": json.dumps(
                                {
                                    "summary": summary,
                                    "recommendations": list(recommendations),
                                }
                            )
                        }
                    ]
                }
            }
        ]
    }


def test_generate_and_cache_today_plan_with_fallback():
    with TestClient(app) as client:
        headers = _auth_headers(client, "plan@example.com")
        _setup_household(client, headers)
        plan_date = datetime.now(timezone.utc).date().isoformat()

        today = client.get(
            f"/api/plans/today?date={plan_date}", headers=headers
        )
        assert today.status_code == 200
        assert today.json() == {"configured": True, "plan": None}

        generated = client.post(
            "/api/plans/generate", headers=headers, json={"date": plan_date}
        )
        assert generated.status_code == 200, generated.text
        first = generated.json()
        assert first["plan_date"] == plan_date
        assert first["provider"] == "fallback"
        assert "standard plan" in first["notice"]
        assert "GEMINI_API_KEY" not in first["notice"]
        assert first["stale_notice"] is not None
        assert len(first["recommendations"]) >= 1

        cached = client.get(
            f"/api/plans/today?date={plan_date}", headers=headers
        )
        assert cached.status_code == 200
        second = cached.json()["plan"]
        assert second is not None
        assert second["id"] == first["id"]
        assert second["summary"] == first["summary"]

        regenerated = client.post(
            "/api/plans/generate", headers=headers, json={"date": plan_date}
        )
        assert regenerated.status_code == 200
        assert regenerated.json()["id"] == first["id"]


def test_cached_plan_stale_notice_is_recomputed_on_read():
    with TestClient(app) as client:
        headers = _auth_headers(client, "plan-stale@example.com")
        _setup_household(client, headers)
        with patch(
            "app.services.aqi_service._fetch_open_meteo_payload",
            return_value=_fake_aqi_payload(),
        ):
            refreshed = client.post("/api/aqi/refresh?force=true", headers=headers)
        assert refreshed.status_code == 200

        generated = client.post("/api/plans/generate", headers=headers, json={})
        assert generated.status_code == 200
        assert generated.json()["stale_notice"] is None

        later = datetime.now(timezone.utc) + timedelta(minutes=20)
        with patch("app.services.daily_plan_service._utcnow", return_value=later):
            cached = client.get("/api/plans/today", headers=headers)
        assert cached.status_code == 200
        assert cached.json()["plan"]["stale_notice"] is not None


def test_context_change_regenerates_cached_plan():
    first_payload = _gemini_payload(
        {
            "category": "household_routine",
            "priority": "low",
            "action": "Check the latest saved reading before going outside.",
            "reason": "Routine guidance only.",
            "source": "estimate",
        },
        summary="First plan.",
    )
    second_payload = _gemini_payload(
        {
            "category": "household_routine",
            "priority": "low",
            "action": "Recheck conditions before the next outdoor activity.",
            "reason": "Routine guidance only.",
            "source": "estimate",
        },
        summary="Second plan.",
    )

    with TestClient(app) as client:
        headers = _auth_headers(client, "plan-context@example.com")
        _setup_household(client, headers)
        with patch(
            "app.services.daily_plan_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.daily_plan_service.requests.post",
            side_effect=[FakeResponse(first_payload), FakeResponse(second_payload)],
        ) as post:
            generated = client.post("/api/plans/generate", headers=headers, json={})
            assert generated.status_code == 200
            assert generated.json()["summary"] == "First plan."

            unchanged = client.get("/api/plans/today", headers=headers)
            assert unchanged.status_code == 200
            assert unchanged.json()["plan"]["summary"] == "First plan."
            assert post.call_count == 1

            with patch(
                "app.services.aqi_service._fetch_open_meteo_payload",
                return_value=_fake_aqi_payload(),
            ):
                refreshed = client.post(
                    "/api/aqi/refresh?force=true", headers=headers
                )
            assert refreshed.status_code == 200

            updated = client.get("/api/plans/today", headers=headers)
            assert updated.status_code == 200
            plan = updated.json()["plan"]
            assert plan["summary"] == "Second plan."
            assert plan["trigger_reason"] == "context_change"
            assert post.call_count == 2


def test_gemini_plan_is_validated_before_return():
    invalid = _gemini_payload(
        {
            "category": "made_up_category",
            "priority": "high",
            "action": "Invent something",
            "reason": "Not grounded",
            "source": "live_aqi",
        }
    )
    with TestClient(app) as client:
        headers = _auth_headers(client, "plan-invalid@example.com")
        _setup_household(client, headers)
        with patch(
            "app.services.daily_plan_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.daily_plan_service.requests.post",
            return_value=FakeResponse(invalid),
        ) as post:
            res = client.post("/api/plans/generate", headers=headers, json={})
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "fallback"
        assert "unavailable" in body["notice"]
        assert post.call_count == 1


def test_valid_gemini_plan_is_saved_and_returned():
    valid = _gemini_payload(
        {
            "category": "outdoor_activity",
            "priority": "normal",
            "action": "Check conditions before the evening walk.",
            "reason": "The saved AQI reading is moderate.",
            "source": "estimate",
        }
    )
    with TestClient(app) as client:
        headers = _auth_headers(client, "plan-valid@example.com")
        _setup_household(client, headers)
        with patch(
            "app.services.daily_plan_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.daily_plan_service.requests.post",
            return_value=FakeResponse(valid),
        ) as post:
            res = client.post("/api/plans/generate", headers=headers, json={})
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "gemini"
        assert body["notice"] is None
        assert body["summary"] == "A short validated plan."
        assert body["recommendations"][0]["category"] == "outdoor_activity"
        assert (
            post.call_args.kwargs["json"]["generationConfig"]["responseMimeType"]
            == "application/json"
        )


def test_ungrounded_gemini_plan_is_retried_with_correction():
    ungrounded = _gemini_payload(
        {
            "category": "outdoor_activity",
            "priority": "high",
            "action": "AQI is 75 today, so keep plans unchanged.",
            "reason": "Based on the saved reading.",
            "source": "live_aqi",
        }
    )
    corrected = _gemini_payload(
        {
            "category": "household_routine",
            "priority": "low",
            "action": "Check the saved reading before going outside.",
            "reason": "Routine guidance only.",
            "source": "estimate",
        },
        summary="Corrected plan.",
    )
    with TestClient(app) as client:
        headers = _auth_headers(client, "plan-retry@example.com")
        _setup_household(client, headers)
        with patch(
            "app.services.daily_plan_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.daily_plan_service.requests.post",
            side_effect=[FakeResponse(ungrounded), FakeResponse(corrected)],
        ) as post:
            res = client.post("/api/plans/generate", headers=headers, json={})

    assert res.status_code == 200
    body = res.json()
    assert body["provider"] == "gemini"
    assert body["notice"] is None
    assert body["summary"] == "Corrected plan."
    assert post.call_count == 2
    retry_prompt = post.call_args_list[1].kwargs["json"]["contents"][0]["parts"][0][
        "text"
    ]
    assert "unsupported aqi value 75" in retry_prompt
    assert "context.outdoor.aqi" in retry_prompt


def test_invented_aqi_value_is_not_grounded_by_household_size():
    payload = _gemini_payload(
        {
            "category": "outdoor_activity",
            "priority": "high",
            "action": "AQI is 5 today, so keep plans unchanged.",
            "reason": "Based on the saved reading.",
            "source": "live_aqi",
        }
    )
    with TestClient(app) as client:
        headers = _auth_headers(client, "plan-aqi-grounding@example.com")
        _setup_household(client, headers, household_size=5)
        with patch(
            "app.services.aqi_service._fetch_open_meteo_payload",
            return_value=_fake_aqi_payload(),
        ):
            refreshed = client.post("/api/aqi/refresh?force=true", headers=headers)
        assert refreshed.status_code == 200
        with patch(
            "app.services.daily_plan_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.daily_plan_service.requests.post",
            side_effect=[FakeResponse(payload), FakeResponse(payload)],
        ) as post:
            res = client.post("/api/plans/generate", headers=headers, json={})
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "fallback"
        assert "unavailable" in body["notice"]
        assert post.call_count == 2


def test_forecast_window_does_not_ground_a_current_aqi_claim():
    payload = _gemini_payload(
        {
            "category": "outdoor_activity",
            "priority": "normal",
            "action": "AQI is 5 today. Open the window.",
            "reason": "Based on the saved reading.",
            "source": "live_aqi",
        }
    )
    window = BestOutdoorWindow(
        start_time="2026-11-28T08:00:00",
        end_time="2026-11-28T09:00:00",
        estimated_aqi=5,
        category="Good",
    )
    with TestClient(app) as client:
        headers = _auth_headers(client, "plan-forecast-aqi@example.com")
        _setup_household(client, headers)
        with patch(
            "app.services.aqi_service._fetch_open_meteo_payload",
            return_value=_fake_aqi_payload(),
        ), patch(
            "app.services.aqi_service.find_best_outdoor_windows",
            return_value=[window],
        ):
            refreshed = client.post("/api/aqi/refresh?force=true", headers=headers)
        assert refreshed.status_code == 200
        with patch(
            "app.services.daily_plan_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.daily_plan_service.requests.post",
            return_value=FakeResponse(payload),
        ):
            res = client.post("/api/plans/generate", headers=headers, json={})
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "fallback"
        assert "unavailable" in body["notice"]


def test_invented_interval_is_not_grounded_by_household_size():
    payload = _gemini_payload(
        {
            "category": "household_routine",
            "priority": "normal",
            "action": "Check the saved reading every 5 days.",
            "reason": "Routine guidance only.",
            "source": "estimate",
        }
    )
    with TestClient(app) as client:
        headers = _auth_headers(client, "plan-interval-grounding@example.com")
        _setup_household(client, headers, household_size=5)
        with patch(
            "app.services.daily_plan_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.daily_plan_service.requests.post",
            return_value=FakeResponse(payload),
        ):
            res = client.post("/api/plans/generate", headers=headers, json={})
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "fallback"
        assert "unavailable" in body["notice"]


@pytest.mark.parametrize(
    "invented_fact",
    [
        "When AQI reaches 987, stay inside.",
        "When AQI reaches 5, stay inside.",
        "Recheck on 2026-12-25.",
        "Open the Balcony door briefly.",
        "Run the Mystery Purifier tonight.",
        "Clean the Kitchen chimney on Friday.",
    ],
)
def test_ungrounded_gemini_facts_fall_back(invented_fact: str):
    payload = _gemini_payload(
        {
            "category": "household_routine",
            "priority": "normal",
            "action": invented_fact,
            "reason": "This came from the saved context.",
            "source": "estimate",
        }
    )
    with TestClient(app) as client:
        headers = _auth_headers(client, "plan-grounding@example.com")
        _setup_household(client, headers)
        with patch(
            "app.services.daily_plan_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.daily_plan_service.requests.post",
            return_value=FakeResponse(payload),
        ):
            res = client.post("/api/plans/generate", headers=headers, json={})
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "fallback"
        assert "unavailable" in body["notice"]
        assert len(body["recommendations"]) >= 1


@pytest.mark.parametrize(
    "category, source, invented_claim",
    [
        ("maintenance", "estimate", "Replace the furnace filter."),
        ("ventilation", "estimate", "Open the study window briefly."),
    ],
)
def test_ungrounded_specific_claims_fall_back(
    category: str, source: str, invented_claim: str
):
    payload = _gemini_payload(
        {
            "category": category,
            "priority": "normal",
            "action": invented_claim,
            "reason": "Routine guidance only.",
            "source": source,
        }
    )
    with TestClient(app) as client:
        headers = _auth_headers(client, "plan-specific-grounding@example.com")
        _setup_household(client, headers)
        with patch(
            "app.services.daily_plan_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.daily_plan_service.requests.post",
            return_value=FakeResponse(payload),
        ):
            res = client.post("/api/plans/generate", headers=headers, json={})
        assert res.status_code == 200
        assert res.json()["provider"] == "fallback"
        assert "unavailable" in res.json()["notice"]


def test_gemini_failure_falls_back_without_breaking_the_request():
    with TestClient(app) as client:
        headers = _auth_headers(client, "plan-failure@example.com")
        _setup_household(client, headers)
        with patch(
            "app.services.daily_plan_service.get_settings",
            return_value=_settings("test-key"),
        ), patch(
            "app.services.daily_plan_service.requests.post",
            side_effect=RuntimeError("network down"),
        ) as post:
            res = client.post("/api/plans/generate", headers=headers, json={})
        assert res.status_code == 200
        body = res.json()
        assert body["provider"] == "fallback"
        assert "unavailable" in body["notice"]
        assert len(body["recommendations"]) >= 1
        assert post.call_count == 1


def _grounding_context(
    *,
    household_size: int = 2,
    outdoor_hours: int = 5,
    member_notes: str = "",
    interval_days: int | None = None,
    aqi: int = 120,
) -> dict:
    return {
        "date": "2026-11-28",
        "outdoor": {"aqi": aqi},
        "household": {
            "size": household_size,
            "preferences": {"typical_outdoor_hours": outdoor_hours},
            "members": [{"notes": member_notes}],
        },
        "rooms": [],
        "devices": [],
        "maintenance_due": (
            [{"interval_days": interval_days}] if interval_days is not None else []
        ),
    }


def _grounding_content(action: str) -> DailyPlanContent:
    return DailyPlanContent(
        summary="A short validated plan.",
        recommendations=[
            DailyPlanRecommendation(
                category="household_routine",
                priority="normal",
                action=action,
                reason="Routine guidance only.",
                source="estimate",
            )
        ],
    )


def test_interval_number_is_not_grounded_by_free_text_note():
    context = _grounding_context(member_notes="Wait 5 minutes.")
    with pytest.raises(ValueError, match="unsupported interval 5"):
        _validate_grounding(_grounding_content("Check every 5 days."), context)


def test_household_count_is_not_grounded_by_outdoor_hours():
    context = _grounding_context(household_size=2, outdoor_hours=5)
    with pytest.raises(ValueError, match="unsupported household count 5"):
        _validate_grounding(
            _grounding_content("Family of 5 people should follow this plan."),
            context,
        )


def test_hyphenated_interval_is_not_grounded_by_household_size():
    context = _grounding_context(household_size=5)
    with pytest.raises(ValueError, match="unsupported interval 5"):
        _validate_grounding(
            _grounding_content("Follow a 5-day schedule."), context
        )


def test_interval_unit_must_match_saved_interval_days():
    context = _grounding_context(interval_days=5)
    _validate_grounding(_grounding_content("Check the filter every 5 days."), context)

    for action in (
        "Check the filter every 5 weeks.",
        "Check the filter every 5 hours.",
        "Check the filter on a 5-minute cycle.",
    ):
        with pytest.raises(ValueError, match="unsupported interval 5"):
            _validate_grounding(_grounding_content(action), context)


def test_interval_unit_conversion_can_ground_a_derived_number():
    context = _grounding_context(interval_days=14)
    _validate_grounding(_grounding_content("Check the filter every 2 weeks."), context)
    with pytest.raises(ValueError, match="unsupported interval 2"):
        _validate_grounding(_grounding_content("Check the filter every 2 days."), context)


def test_number_words_are_grounded_like_digits():
    context = _grounding_context(interval_days=5)
    _validate_grounding(_grounding_content("Check the filter every five days."), context)
    for action in (
        "Check the filter every five weeks.",
        "Check the filter on a five-minute cycle.",
    ):
        with pytest.raises(ValueError, match="unsupported interval 5"):
            _validate_grounding(_grounding_content(action), context)

    with pytest.raises(ValueError, match="unsupported aqi value 5"):
        _validate_grounding(
            _grounding_content("Current AQI is five."), _grounding_context()
        )
    with pytest.raises(ValueError, match="unsupported household count 5"):
        _validate_grounding(
            _grounding_content("Family of five people should follow this plan."),
            _grounding_context(),
        )


def test_scale_number_words_are_grounded():
    _validate_grounding(
        _grounding_content("Current AQI is one hundred."),
        _grounding_context(aqi=100),
    )
    _validate_grounding(
        _grounding_content("Current AQI is one hundred twenty-five."),
        _grounding_context(aqi=125),
    )
    _validate_grounding(
        _grounding_content("Current AQI is one thousand two hundred."),
        _grounding_context(aqi=1200),
    )
    _validate_grounding(
        _grounding_content("Current AQI is one thousand one hundred twenty-five."),
        _grounding_context(aqi=1125),
    )
    _validate_grounding(
        _grounding_content("Family of one hundred people should follow this plan."),
        _grounding_context(household_size=100),
    )
    _validate_grounding(
        _grounding_content("Check the filter every one hundred days."),
        _grounding_context(interval_days=100),
    )
    with pytest.raises(ValueError, match="unsupported aqi value 100"):
        _validate_grounding(
            _grounding_content("Current AQI is one hundred."),
            _grounding_context(aqi=1),
        )
    with pytest.raises(ValueError, match="unsupported aqi value 1200"):
        _validate_grounding(
            _grounding_content("Current AQI is one thousand two hundred."),
            _grounding_context(aqi=1),
        )
    with pytest.raises(ValueError, match="unsupported household count 125"):
        _validate_grounding(
            _grounding_content("Family of one hundred twenty-five people."),
            _grounding_context(household_size=1),
        )


def test_overview_statuses_reflect_setup_state():
    with TestClient(app) as client:
        headers = _auth_headers(client, "overview-status@example.com")

        before = client.get("/api/protected/overview", headers=headers)
        assert before.status_code == 200
        statuses = {m["key"]: m["status"] for m in before.json()["modules"]}
        assert statuses["onboarding"] == "ready_next"
        assert statuses["aqi"] == "ready_next"
        assert statuses["maintenance"] == "ready_next"
        assert statuses["daily_plan"] == "ready_next"

        _setup_household(client, headers)
        after_setup = client.get("/api/protected/overview", headers=headers)
        statuses = {m["key"]: m["status"] for m in after_setup.json()["modules"]}
        assert statuses["onboarding"] == "active"
        assert statuses["aqi"] == "ready_next"
        assert statuses["maintenance"] == "active"
        assert statuses["daily_plan"] == "active"

        with patch(
            "app.services.aqi_service._fetch_open_meteo_payload",
            return_value=_fake_aqi_payload(),
        ):
            refreshed = client.post("/api/aqi/refresh?force=true", headers=headers)
        assert refreshed.status_code == 200
        after_aqi = client.get("/api/protected/overview", headers=headers)
        statuses = {m["key"]: m["status"] for m in after_aqi.json()["modules"]}
        assert statuses["aqi"] == "active"


def test_plan_requires_household_and_auth():
    with TestClient(app) as client:
        headers = _auth_headers(client, "plan-no-home@example.com")
        today = client.get("/api/plans/today", headers=headers)
        assert today.status_code == 200
        assert today.json() == {"configured": False, "plan": None}

        generate = client.post("/api/plans/generate", headers=headers, json={})
        assert generate.status_code == 404

        client.cookies.clear()
        anonymous = client.get("/api/plans/today")
        assert anonymous.status_code == 401
