import hashlib
import json
import re
import logging
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import requests
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.daily_plan import DailyPlan
from app.models.household import Household
from app.schemas.daily_plan import (
    DailyPlanContent,
    DailyPlanRecommendation,
    DailyPlanResponse,
)
from app.services import aqi_service, household_service, maintenance_service

GEMINI_API_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
)
MAX_RECOMMENDATIONS = 6
GAS_POLLUTANTS = {"O3", "NO2"}
WEEKDAYS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)
MONTHS = (
    "january",
    "february",
    "march",
    "april",
    "may",
    "june",
    "july",
    "august",
    "september",
    "october",
    "november",
    "december",
)
DATE_WORDS = WEEKDAYS + MONTHS + ("today", "tomorrow", "yesterday")
NUMBER_WORD_VALUES = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
    "hundred": 100,
    "thousand": 1000,
}
SCALE_WORDS = {"hundred", "thousand"}
NUMBER_WORDS_PATTERN = "|".join(NUMBER_WORD_VALUES)
NUMBER_WORD_RE = re.compile(
    rf"\b(?:{NUMBER_WORDS_PATTERN})(?:[- ](?:and[- ])?(?:{NUMBER_WORDS_PATTERN}))*\b",
    re.IGNORECASE,
)
ISO_DATE_RE = re.compile(r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)")
ROOM_TERMS = (
    "bedroom",
    "kitchen",
    "living room",
    "hall",
    "bathroom",
    "balcony",
    "guest room",
    "guest bedroom",
    "dining room",
    "laundry",
    "study",
    "home office",
    "office",
    "garage",
    "attic",
    "cellar",
    "utility room",
    "nursery",
)
DEVICE_TERMS = (
    "air purifier",
    "purifier",
    "chimney",
    "exhaust fan",
    "humidifier",
    "furnace",
    "ac",
)
POLLUTANT_TERMS = {
    "pm2.5": "pm2.5",
    "pm10": "pm10",
    "no2": "no2",
    "nitrogen dioxide": "no2",
    "o3": "o3",
    "ozone": "o3",
}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: Any) -> Optional[str]:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return None


def _context_version(context: Dict[str, Any]) -> str:
    payload = json.dumps(context, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _stale_notice(context: Dict[str, Any]) -> Optional[str]:
    outdoor = context["outdoor"]
    if not outdoor["available"]:
        return "No saved outdoor air-quality reading yet. Refresh AQI from the dashboard before relying on outdoor advice."
    fetched_raw = outdoor.get("fetched_at")
    if not fetched_raw:
        return None
    try:
        fetched = datetime.fromisoformat(str(fetched_raw))
    except ValueError:
        return None
    if fetched.tzinfo is None:
        fetched = fetched.replace(tzinfo=timezone.utc)
    if _utcnow() - fetched > timedelta(minutes=aqi_service.CACHE_TTL_MINUTES):
        return "Outdoor air-quality data is older than 15 minutes. Refresh AQI for the latest conditions."
    return None


def build_plan_context(
    db: Session, household: Household, plan_date: date
) -> Dict[str, Any]:
    snapshot = aqi_service.get_latest_snapshot(db, household.id)
    members = household_service.list_members(db, household.id)
    rooms = household_service.list_rooms(db, household.id)
    devices = household_service.list_devices(db, household.id)
    due_tasks = [
        task
        for task in maintenance_service.list_tasks(db, household.id)
        if task.status in {"due", "overdue"}
    ]
    room_names = {room.id: room.name for room in rooms}

    preferences = household.preferences_json or {}
    member_context = [
        {
            "age_group": member.age_group,
            "activities": (member.routine_json or {}).get("activities") or [],
            "outdoor_window": (member.routine_json or {}).get("outdoor_window"),
            "notes": (member.considerations_json or {}).get("notes"),
        }
        for member in members
    ]
    room_context = [
        {
            "name": room.name,
            "type": room.room_type,
            "details": {
                key: value
                for key, value in (room.confirmed_details_json or {}).items()
                if key in {"window_direction", "has_purifier", "has_exhaust", "notes"}
                and value not in (None, "")
            },
        }
        for room in rooms
    ]
    device_context = [
        {
            "type": device.device_type,
            "room": room_names.get(device.room_id),
            "model": device.brand_model,
            "recommended_interval_days": (
                (device.manufacturer_guidance_json or {}).get(
                    "recommended_interval_days"
                )
            ),
        }
        for device in devices
    ]
    task_context = [
        {
            "title": task.title,
            "type": task.task_type,
            "room": room_names.get(task.room_id),
            "status": task.status,
            "due_at": _iso(task.next_due_at),
            "interval_days": task.interval_days,
        }
        for task in due_tasks[:6]
    ]

    weather = dict(snapshot.weather_json or {}) if snapshot else {}
    forecast = list(snapshot.forecast_json or [])[:6] if snapshot else []
    windows = []
    if snapshot:
        windows = [
            window.model_dump()
            for window in aqi_service.find_best_outdoor_windows(
                snapshot.forecast_json, snapshot.aqi_standard
            )[:2]
        ]

    standard = snapshot.aqi_standard if snapshot else household.aqi_standard
    return {
        "date": plan_date.isoformat(),
        "location": {"city": household.location},
        "outdoor": {
            "available": snapshot is not None,
            "aqi": snapshot.aqi_value if snapshot else None,
            "standard": standard,
            "standard_label": aqi_service.STANDARD_LABELS.get(standard, standard),
            "category": snapshot.category if snapshot else None,
            "main_pollutant": snapshot.main_pollutant if snapshot else None,
            "pollutants": dict(snapshot.pollutants_json or {}) if snapshot else {},
            "source": snapshot.source if snapshot else None,
            "observed_at": _iso(snapshot.observed_at) if snapshot else None,
            "fetched_at": _iso(snapshot.fetched_at) if snapshot else None,
            "weather": weather,
            "forecast": forecast,
            "cleaner_windows": windows,
        },
        "household": {
            "size": household.household_size,
            "preferences": {
                "budget": preferences.get("budget"),
                "language": preferences.get("language"),
                "typical_outdoor_hours": preferences.get("typical_outdoor_hours"),
            },
            "members": member_context,
        },
        "rooms": room_context,
        "devices": device_context,
        "maintenance_due": task_context,
    }


def _recommendation(
    category: str,
    priority: str,
    action: str,
    reason: str,
    source: str,
) -> DailyPlanRecommendation:
    return DailyPlanRecommendation(
        category=category,
        priority=priority,
        action=action[:320],
        reason=reason[:320],
        source=source,
    )


def _fallback_plan(context: Dict[str, Any]) -> DailyPlanContent:
    outdoor = context["outdoor"]
    recommendations: List[DailyPlanRecommendation] = []
    summary = "Your saved home details are ready. Keep this plan beside your usual daily routine."

    if outdoor["available"] and outdoor["aqi"] is not None:
        aqi_value = outdoor["aqi"]
        category = outdoor["category"] or "Unavailable"
        label = outdoor["standard_label"]
        if aqi_value > 100:
            summary = f"Outdoor AQI is {aqi_value} ({category}, {label}); keep strenuous activity flexible today."
            recommendations.append(
                _recommendation(
                    "outdoor_activity",
                    "high",
                    "Consider moving strenuous outdoor exercise indoors or to a cleaner outdoor window.",
                    f"The latest saved reading is {aqi_value} ({category}) on the {label} scale.",
                    "live_aqi",
                )
            )
        elif aqi_value > 50:
            summary = f"Outdoor AQI is {aqi_value} ({category}, {label}); check conditions again before longer outdoor trips."
            recommendations.append(
                _recommendation(
                    "outdoor_activity",
                    "normal",
                    "Check conditions again before a school commute or evening walk.",
                    f"The latest saved reading is {aqi_value} ({category}) on the {label} scale.",
                    "live_aqi",
                )
            )
        else:
            summary = f"Outdoor AQI is {aqi_value} ({category}, {label}); routine outdoor plans can continue."
            recommendations.append(
                _recommendation(
                    "outdoor_activity",
                    "low",
                    "Continue routine outdoor plans, with a quick recheck if conditions change.",
                    f"The latest saved reading is {aqi_value} ({category}) on the {label} scale.",
                    "live_aqi",
                )
            )

        if outdoor["main_pollutant"] in GAS_POLLUTANTS:
            recommendations.append(
                _recommendation(
                    "mask_guidance",
                    "normal",
                    "Do not rely on a particulate mask alone for gas pollutants; prefer a cleaner window or reduced exertion.",
                    f"The main saved pollutant is {outdoor['main_pollutant']}, which is a gas or vapour.",
                    "live_aqi",
                )
            )
        else:
            recommendations.append(
                _recommendation(
                    "mask_guidance",
                    "normal",
                    "For fine-dust exposure, use a well-fitting N95 or FFP2 and check the seal before leaving home.",
                    "This follows standard particulate-respirator guidance and does not assume a mask makes every condition safe.",
                    "estimate",
                )
            )

        windows = outdoor.get("cleaner_windows") or []
        if windows:
            first = windows[0]
            recommendations.append(
                _recommendation(
                    "ventilation",
                    "low",
                    "Open windows briefly during a cleaner outdoor window if ventilation suits the room.",
                    f"The saved forecast shows a cleaner window around {first.get('start_time')}.",
                    "live_aqi",
                )
            )
    else:
        recommendations.append(
            _recommendation(
                "air_quality",
                "normal",
                "Refresh outdoor air quality before making mask or outdoor-activity decisions today.",
                "No saved outdoor air-quality reading is available for this household.",
                "estimate",
            )
        )

    for task in context["maintenance_due"][:3]:
        room = f" in {task['room']}" if task.get("room") else ""
        status = "overdue" if task["status"] == "overdue" else "due today"
        recommendations.append(
            _recommendation(
                "maintenance",
                "high" if task["status"] == "overdue" else "normal",
                f"Complete {task['title']}{room}.",
                f"Your saved maintenance schedule marks this task as {status}.",
                "maintenance_calendar",
            )
        )

    members = context["household"]["members"]
    if any(member.get("activities") for member in members):
        recommendations.append(
            _recommendation(
                "household_routine",
                "low",
                "Recheck the air-quality reading before the day's planned outdoor activity.",
                "Your saved family routines include outdoor activity.",
                "saved_profile",
            )
        )

    if not recommendations:
        recommendations.append(
            _recommendation(
                "household_routine",
                "low",
                "Continue your usual routine and refresh AQI if you notice a change in outdoor conditions.",
                "No urgent signal was found in the saved household information.",
                "estimate",
            )
        )

    return DailyPlanContent(
        summary=summary[:500],
        recommendations=recommendations[:MAX_RECOMMENDATIONS],
    )


def _build_prompt(
    context: Dict[str, Any], correction: Optional[str] = None
) -> str:
    prompt = (
        "Turn this compact household context into a short, prioritized daily action plan. "
        "Return ONLY a JSON object shaped as "
        '{"summary": str, "recommendations": [{"category": str, "priority": str, '
        '"action": str, "reason": str, "source": str}]}. '
        f"Return {MAX_RECOMMENDATIONS} recommendations at most, each specific and actionable. "
        "category must be one of: air_quality, outdoor_activity, mask_guidance, ventilation, maintenance, household_routine. "
        "priority must be one of: high, normal, low. "
        "source must be one of: live_aqi, saved_profile, maintenance_calendar, user_observation, estimate. "
        "Use only facts present in the context. Never invent AQI values, dates, device specs, room names, maintenance tasks, or pollens. "
        "context.outdoor.aqi is the only AQI value; PM2.5, PM10, NO2 and O3 are pollutant concentrations, not AQI. "
        "Keep actions and reasons short, plain, and in the household's saved language when one is provided.\n"
        f"Context: {json.dumps(context, ensure_ascii=False, default=str)}\n"
    )
    if correction:
        prompt += (
            "\nYour previous answer was rejected: "
            + correction
            + ". Correct it now using only facts and values present in the context.\n"
        )
        if "aqi" in correction.lower():
            prompt += (
                "Use only the integer in context.outdoor.aqi for any AQI value; "
                "do not present forecast AQI numbers as the current reading.\n"
            )
    return prompt


def _normalize_number(raw: str) -> str:
    if "." in raw:
        raw = raw.rstrip("0").rstrip(".")
    return raw or "0"


def _normalize_number_words(text: str) -> str:
    def replace(match: re.Match[str]) -> str:
        parts = [
            part.lower()
            for part in re.split(r"[- ]+", match.group(0))
            if part and part != "and"
        ]
        total = 0
        group = 0
        for part in parts:
            if part in SCALE_WORDS:
                scale = NUMBER_WORD_VALUES[part]
                group = (group or 1) * scale
                if scale >= 1000:
                    total += group
                    group = 0
            else:
                group += NUMBER_WORD_VALUES[part]
        return str(total + group)

    return NUMBER_WORD_RE.sub(replace, text)


def _collect_numbers(value: Any, allowed: set[str]) -> None:
    if isinstance(value, bool):
        return
    if isinstance(value, (int, float)):
        allowed.add(_normalize_number(str(value)))
        return
    if isinstance(value, str):
        for token in re.findall(r"\d+(?:\.\d+)?", value):
            allowed.add(_normalize_number(token))
        return
    if isinstance(value, dict):
        for key, item in value.items():
            _collect_numbers(key, allowed)
            _collect_numbers(item, allowed)
        return
    if isinstance(value, (list, tuple, set)):
        for item in value:
            _collect_numbers(item, allowed)


def _allowed_aqi_numbers(context: Dict[str, Any]) -> set[str]:
    allowed: set[str] = set()
    _collect_numbers(context["outdoor"].get("aqi"), allowed)
    return allowed


def _allowed_interval_numbers(context: Dict[str, Any]) -> set[str]:
    allowed: set[str] = set()
    for task in context["maintenance_due"]:
        _collect_numbers(task.get("interval_days"), allowed)
    for device in context["devices"]:
        _collect_numbers(device.get("recommended_interval_days"), allowed)
    return allowed


def _allowed_household_numbers(context: Dict[str, Any]) -> set[str]:
    allowed: set[str] = set()
    _collect_numbers(context["household"].get("size"), allowed)
    return allowed


INTERVAL_UNIT_DAYS = {
    "day": 1,
    "days": 1,
    "week": 7,
    "weeks": 7,
    "month": 30,
    "months": 30,
}


def _interval_days(raw: str, unit: str) -> Optional[float]:
    factor = INTERVAL_UNIT_DAYS.get(unit)
    if factor is None:
        return None
    try:
        return float(raw) * factor
    except ValueError:
        return None


def _number_scan_text(text: str) -> str:
    cleaned = _normalize_number_words(text)
    for term in sorted(POLLUTANT_TERMS, key=len, reverse=True):
        cleaned = cleaned.replace(term, " ")
    cleaned = ISO_DATE_RE.sub(" ", cleaned)
    cleaned = re.sub(r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b", " ", cleaned)
    return re.sub(
        r"\b\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?\b",
        " ",
        cleaned,
    )


def _contains_term(text: str, term: str) -> bool:
    return bool(re.search(rf"\b{re.escape(term)}\b", text))


def _mentions_saved_task(text: str, title: str) -> bool:
    tokens = [
        token
        for token in re.findall(r"[a-z0-9]+", title.lower())
        if len(token) > 2
        and token not in {"the", "and", "with", "for", "in", "on", "of", "to"}
    ]
    if not tokens:
        return False
    matched = sum(1 for token in tokens if token in text)
    return matched >= (2 if len(tokens) > 1 else 1)


def _has_user_observation(context: Dict[str, Any]) -> bool:
    notes = [member.get("notes") for member in context["household"]["members"]]
    notes.extend(room.get("details", {}).get("notes") for room in context["rooms"])
    return any(bool(note) for note in notes)


def _validate_grounding(
    content: DailyPlanContent, context: Dict[str, Any]
) -> None:
    text = " ".join(
        [content.summary]
        + [f"{item.action} {item.reason}" for item in content.recommendations]
    ).lower()
    context_json = json.dumps(context, ensure_ascii=False, default=str)
    allowed_text = context_json.lower().replace("_", " ").replace("-", " ")
    allowed_iso_dates = set(ISO_DATE_RE.findall(context_json))
    allowed_iso_dates.add(context["date"])
    allowed_numbers: set[str] = set()
    _collect_numbers(context, allowed_numbers)
    current_aqi_numbers = _allowed_aqi_numbers(context)
    interval_numbers = _allowed_interval_numbers(context)
    household_numbers = _allowed_household_numbers(context)
    scan_text = _number_scan_text(text)
    violations: List[str] = []

    for match in re.finditer(r"\d+(?:\.\d+)?", scan_text):
        raw = match.group(0)
        normalized = _normalize_number(raw)
        snippet = scan_text[max(0, match.start() - 45) : match.end() + 45]
        interval_match = re.search(
            rf"\b{re.escape(raw)}\s*-?\s*"
            r"(day|days|week|weeks|month|months|hour|hours|minute|minutes)\b",
            snippet,
        )
        interval_ok = False
        if interval_match:
            converted = _interval_days(raw, interval_match.group(1))
            interval_ok = (
                converted is not None
                and _normalize_number(str(converted)) in interval_numbers
            )
            if not interval_ok:
                violations.append(f"unsupported interval {raw}")
        elif re.search(rf"\bevery\s+{re.escape(raw)}\b", snippet):
            interval_ok = normalized in interval_numbers
            if not interval_ok:
                violations.append(f"unsupported interval {raw}")
        if normalized not in allowed_numbers and not interval_ok:
            violations.append(f"unsupported number {raw}")
        aqi_mentioned = re.search(
            rf"\baqi\b[^0-9]{{0,20}}{re.escape(raw)}", snippet
        ) or re.search(rf"{re.escape(raw)}[^0-9]{{0,20}}\baqi\b", snippet)
        if aqi_mentioned and normalized not in current_aqi_numbers:
            violations.append(f"unsupported aqi value {raw}")
        household_count_mentioned = (
            re.search(
                rf"\b(?:household|family)\b[^0-9]{{0,20}}{re.escape(raw)}", snippet
            )
            or re.search(
                rf"{re.escape(raw)}[^0-9]{{0,12}}\b(?:members?|people|persons?)\b",
                snippet,
            )
            or re.search(
                rf"\b(?:members?|people|persons?)\b[^0-9]{{0,12}}{re.escape(raw)}",
                snippet,
            )
        )
        if household_count_mentioned and normalized not in household_numbers:
            violations.append(f"unsupported household count {raw}")

    for iso_date in ISO_DATE_RE.findall(text):
        if iso_date not in allowed_iso_dates:
            violations.append(f"unsupported date {iso_date}")

    for slash_date in re.findall(r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b", text):
        violations.append(f"unsupported date {slash_date}")

    plan_date = date.fromisoformat(context["date"])
    allowed_date_words = {
        plan_date.strftime("%A").lower(),
        plan_date.strftime("%B").lower(),
    }
    if plan_date == _utcnow().date():
        allowed_date_words.add("today")
    for word in DATE_WORDS:
        if word not in allowed_date_words and _contains_term(text, word):
            violations.append(f"unsupported date word {word}")

    for term in ROOM_TERMS:
        if _contains_term(text, term) and not _contains_term(allowed_text, term):
            violations.append(f"unsupported room {term}")
    for term in DEVICE_TERMS:
        if _contains_term(text, term) and not _contains_term(allowed_text, term):
            violations.append(f"unsupported device {term}")
    for term, canonical in POLLUTANT_TERMS.items():
        if _contains_term(text, term) and not _contains_term(allowed_text, canonical):
            violations.append(f"unsupported pollutant {term}")

    for item in content.recommendations:
        item_text = f"{item.action} {item.reason}".lower()
        if item.category == "maintenance":
            saved_titles = [
                str(task.get("title") or "").lower()
                for task in context["maintenance_due"]
            ]
            if item.source != "maintenance_calendar":
                violations.append("maintenance recommendation without saved schedule source")
            if not any(
                title and _mentions_saved_task(item_text, title)
                for title in saved_titles
            ):
                violations.append("maintenance recommendation without a saved task")
        if item.source == "live_aqi" and not context["outdoor"]["available"]:
            violations.append("live_aqi source without a saved AQI reading")
        if item.source == "maintenance_calendar" and not context["maintenance_due"]:
            violations.append("maintenance_calendar source without due tasks")
        if item.source == "saved_profile" and not any(
            [
                context["household"]["members"],
                context["rooms"],
                context["devices"],
                any(context["household"]["preferences"].values()),
            ]
        ):
            violations.append("saved_profile source without saved household details")
        if item.source == "user_observation" and not _has_user_observation(context):
            violations.append("user_observation source without saved notes")

    if violations:
        unique = list(dict.fromkeys(violations))
        raise ValueError("Ungrounded Gemini output: " + "; ".join(unique))


def _request_gemini_plan(
    context: Dict[str, Any], correction: Optional[str] = None
) -> DailyPlanContent:
    settings = get_settings()
    api_key = (settings.GEMINI_API_KEY or "").strip().strip('"').strip("'")
    model = (settings.GEMINI_MODEL or "").strip().strip('"').strip("'")
    logger.info(f"Calling Gemini model {model} (key length {len(api_key)})")
    try:
        response = requests.post(
            GEMINI_API_URL.format(model=model),
            headers={"x-goog-api-key": api_key},
            json={
                "contents": [
                    {
                        "role": "user",
                        "parts": [{"text": _build_prompt(context, correction)}],
                    }
                ],
                "generationConfig": {"responseMimeType": "application/json"},
            },
            timeout=12,
        )
        response.raise_for_status()
        logger.info("Gemini call succeeded, got response")
    except Exception as e:
        logger.error(f"Gemini call failed: {str(e)[:200]}")
        raise

    candidates = response.json().get("candidates") or []
    parts = (candidates[0].get("content") or {}).get("parts") or []
    raw = "".join(str(part.get("text") or "") for part in parts).strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)

    parsed = json.loads(raw)
    if isinstance(parsed, dict):
        if isinstance(parsed.get("summary"), str):
            parsed["summary"] = parsed["summary"].strip()
        recommendations = parsed.get("recommendations")
        if isinstance(recommendations, list):
            for item in recommendations:
                if not isinstance(item, dict):
                    continue
                for key in ("category", "priority", "source"):
                    value = item.get(key)
                    if isinstance(value, str):
                        item[key] = value.strip().lower()
                for key in ("action", "reason"):
                    value = item.get(key)
                    if isinstance(value, str):
                        item[key] = value.strip()
    content = DailyPlanContent.model_validate(parsed)
    if not content.recommendations:
        raise ValueError("Gemini returned no recommendations.")
    trimmed = DailyPlanContent(
        summary=content.summary[:500],
        recommendations=content.recommendations[:MAX_RECOMMENDATIONS],
    )
    _validate_grounding(trimmed, context)
    return trimmed


def _call_gemini(context: Dict[str, Any]) -> DailyPlanContent:
    try:
        return _request_gemini_plan(context)
    except ValueError as exc:
        message = str(exc)
        if "Ungrounded Gemini output" not in message:
            raise
        logger.warning(
            f"Gemini output failed grounding; retrying with correction: {message[:200]}"
        )
        return _request_gemini_plan(context, correction=message)


def get_cached_plan(
    db: Session, household_id: str, plan_date: date
) -> Optional[DailyPlan]:
    return (
        db.query(DailyPlan)
        .filter(
            DailyPlan.household_id == household_id,
            DailyPlan.plan_date == plan_date,
        )
        .first()
    )


def response_from_record(record: DailyPlan) -> DailyPlanResponse:
    content = DailyPlanContent.model_validate(record.plan_json or {})
    return DailyPlanResponse(
        id=record.id,
        household_id=record.household_id,
        plan_date=record.plan_date,
        summary=content.summary,
        recommendations=content.recommendations,
        provider=record.provider,
        notice=record.notice,
        stale_notice=record.stale_notice,
        context_version=record.context_version,
        trigger_reason=record.trigger_reason,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def generate_daily_plan(
    db: Session,
    household: Household,
    plan_date: date,
    trigger_reason: str = "manual_generate",
) -> DailyPlanResponse:
    context = build_plan_context(db, household, plan_date)
    version = _context_version(context)
    notice: Optional[str] = None
    content: Optional[DailyPlanContent] = None
    settings = get_settings()
    if (settings.GEMINI_API_KEY or "").strip():
        logger.info("Attempting Gemini daily‑plan generation")
        try:
            content = _call_gemini(context)
            logger.info("Gemini daily‑plan generation succeeded")
        except Exception:
            logger.exception("Gemini daily-plan generation failed")
            notice = "Smart planning is unavailable right now; showing a standard plan."
    else:
        logger.info("Gemini API key not set; showing rule‑based plan")
        notice = "Smart planning is not set up; showing a standard plan."

    if content is None:
        content = _fallback_plan(context)

    stale_notice = _stale_notice(context)
    plan_json = content.model_dump(mode="json")
    record = get_cached_plan(db, household.id, plan_date)
    if record:
        record.context_snapshot_json = context
        record.plan_json = plan_json
        record.provider = "gemini" if notice is None else "fallback"
        record.notice = notice
        record.stale_notice = stale_notice
        record.context_version = version
        record.trigger_reason = trigger_reason
    else:
        record = DailyPlan(
            household_id=household.id,
            plan_date=plan_date,
            context_snapshot_json=context,
            plan_json=plan_json,
            provider="gemini" if notice is None else "fallback",
            notice=notice,
            stale_notice=stale_notice,
            context_version=version,
            trigger_reason=trigger_reason,
        )
        db.add(record)

    db.commit()
    db.refresh(record)
    return response_from_record(record)


def get_current_plan(
    db: Session,
    household: Household,
    plan_date: date,
) -> Optional[DailyPlanResponse]:
    record = get_cached_plan(db, household.id, plan_date)
    if not record:
        return None

    context = build_plan_context(db, household, plan_date)
    if record.context_version == _context_version(context):
        current_stale_notice = _stale_notice(context)
        if record.stale_notice != current_stale_notice:
            record.stale_notice = current_stale_notice
            db.commit()
            db.refresh(record)
        return response_from_record(record)

    return generate_daily_plan(
        db, household, plan_date, trigger_reason="context_change"
    )
