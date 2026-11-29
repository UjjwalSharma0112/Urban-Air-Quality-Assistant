import json
import logging
import re
from typing import Any, Dict, List, Optional

import requests

from app.core.config import get_settings
from app.models.aqi import AqiSnapshot
from app.models.household import Device, Household, Room
from app.schemas.plants import PlantSuggestionResponse, PlantTaskSuggestion
from app.services.daily_plan_service import DEVICE_TERMS, ROOM_TERMS

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

GEMINI_API_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
)
MAX_ANSWER_CHARS = 1200


def _api_key() -> str:
    return (get_settings().GEMINI_API_KEY or "").strip().strip('"').strip("'")


def _normalize(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.strip().lower()).strip()


def _build_context(
    household: Optional[Household],
    rooms: List[Room],
    devices: List[Device],
    snapshot: Optional[AqiSnapshot],
) -> Dict[str, Any]:
    preferences = household.preferences_json if household else {}
    context: Dict[str, Any] = {
        "location": household.location if household else None,
        "language": preferences.get("language") if preferences else None,
        "rooms": [],
        "devices": [],
    }
    for room in rooms:
        details = room.confirmed_details_json or {}
        context["rooms"].append(
            {
                "name": room.name,
                "type": room.room_type,
                "window_direction": details.get("window_direction") or "unknown",
                "notes": details.get("notes") or None,
            }
        )
    for device in devices:
        context["devices"].append(
            {
                "type": device.device_type,
                "model": device.brand_model or None,
            }
        )
    if snapshot:
        context["outdoor_air"] = {
            "aqi": snapshot.aqi_value,
            "category": snapshot.category,
            "scope": "outdoor only, not an indoor sensor reading",
        }
    return context


def _build_prompt(question: str, context: Dict[str, Any]) -> str:
    return (
        "You are a concise indoor-plant care assistant for a home wellness app. "
        "Answer the user's plant question directly and practically. "
        "Return ONLY a JSON object shaped as {\"answer\": string}. "
        "Keep the answer between 2 and 5 short sentences, with no headings or lists. "
        "Use general plant-care knowledge, and use the saved home context only for "
        "room names, window direction, notes, saved devices, and language. "
        "Never invent room names, dates, devices, indoor air-quality readings, or "
        "outdoor AQI values. Outdoor AQI is outdoor only and is not an indoor reading. "
        "Never mention API keys, credentials, or internal settings. "
        f"Question: {question}\n"
        f"Home context: {json.dumps(context, ensure_ascii=False, default=str)}\n"
    )


def _extract_text(payload: Dict[str, Any]) -> str:
    candidates = payload.get("candidates") or []
    parts = (candidates[0].get("content") or {}).get("parts") or []
    return "".join(str(part.get("text") or "") for part in parts).strip()


def _validate_answer(answer: Any, context: Dict[str, Any]) -> str:
    if not isinstance(answer, str):
        raise ValueError("Gemini returned an unexpected plant answer.")
    cleaned = re.sub(r"\s+", " ", answer).strip()
    if len(cleaned) < 20 or len(cleaned) > MAX_ANSWER_CHARS:
        raise ValueError("Gemini returned an unusable plant answer.")
    if re.search(r"\b\d{4}-\d{2}-\d{2}\b", cleaned):
        raise ValueError("Gemini returned a dated plant answer.")

    lowered = cleaned.lower()
    if re.search(
        r"\bindoor\s+(?:aqi|air quality|air-quality|sensor|air-quality reading)\b",
        lowered,
    ):
        raise ValueError("Gemini invented an indoor air-quality reading.")

    known_rooms = {
        _normalize(str(room.get("name") or "")) for room in context["rooms"]
    }
    known_rooms.discard("")
    for term in ROOM_TERMS:
        if term in known_rooms:
            continue
        if re.search(rf"\b(?:your|my)\s+{re.escape(term)}\b", lowered):
            raise ValueError("Gemini invented a saved room name.")

    known_devices = set()
    for device in context["devices"]:
        device_type = _normalize(str(device.get("type") or ""))
        known_devices.add(device_type)
        known_devices.update(device_type.split())
        model = _normalize(str(device.get("model") or ""))
        if model:
            known_devices.add(model)
    for term in DEVICE_TERMS:
        if term in known_devices:
            continue
        if re.search(rf"\b(?:your|my)\s+{re.escape(term)}\b", lowered):
            raise ValueError("Gemini invented a saved device.")

    outdoor_aqi = (context.get("outdoor_air") or {}).get("aqi")
    valid_numbers = {str(outdoor_aqi)} if outdoor_aqi is not None else set()
    for match in re.finditer(
        r"\b(?:(?:your|the|current|latest|saved)\s+)?(?:outdoor\s+)?aqi(?:\s+reading)?\s*(?:(?:is|of|at|:)\s*(?:(?:around|about|approximately|roughly|nearly)\s*)?|(?:around|about|approximately|roughly|nearly)\s*)?(\d+(?:\.\d+)?)",
        lowered,
    ):
        if match.group(1) not in valid_numbers:
            raise ValueError("Gemini invented an AQI reading.")

    api_key = _api_key()
    if api_key and api_key in cleaned:
        raise ValueError("Gemini answer contained a credential.")
    return cleaned


def _call_gemini(question: str, context: Dict[str, Any]) -> str:
    settings = get_settings()
    api_key = _api_key()
    model = (settings.GEMINI_MODEL or "").strip().strip('"').strip("'")
    logger.info("Calling Gemini model %s (key length %d)", model, len(api_key))
    try:
        response = requests.post(
            GEMINI_API_URL.format(model=model),
            headers={"x-goog-api-key": api_key},
            json={
                "contents": [
                    {
                        "role": "user",
                        "parts": [{"text": _build_prompt(question, context)}],
                    }
                ],
                "generationConfig": {"responseMimeType": "application/json"},
            },
            timeout=12,
        )
        response.raise_for_status()
        logger.info("Gemini call succeeded")
    except Exception:
        logger.exception("Gemini plant call failed")
        raise

    raw = _extract_text(response.json())
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)
    parsed = json.loads(raw)
    answer = parsed.get("answer") if isinstance(parsed, dict) else parsed
    return _validate_answer(answer, context)


def _fallback_answer(context: Dict[str, Any]) -> str:
    tips = [
        "For most indoor plants, start with bright indirect light and water only "
        "when the top few centimetres of soil feel dry.",
        "Make sure the pot drains freely and empty any saucer standing water.",
    ]
    room_names = [str(room.get("name")) for room in context["rooms"] if room.get("name")]
    if room_names:
        tips.append(
            "Match each plant to the light in "
            + ", ".join(room_names[:3])
            + " rather than moving it by guesswork."
        )
    return " ".join(tips)


def _task_suggestion(question: str, answer: str) -> PlantTaskSuggestion:
    trimmed = re.sub(r"\s+", " ", question).strip()
    short_question = trimmed if len(trimmed) <= 80 else f"{trimmed[:77]}..."
    notes = f"Question: {trimmed}\nGuidance: {answer}"
    return PlantTaskSuggestion(
        task_type="plant_care",
        title=f"Plant care: {short_question}"[:160],
        interval_days=7,
        notes=notes[:500],
    )


def suggest_plant_care(
    question: str,
    household: Optional[Household],
    rooms: List[Room],
    devices: List[Device],
    snapshot: Optional[AqiSnapshot] = None,
) -> PlantSuggestionResponse:
    context = _build_context(household, rooms, devices, snapshot)

    if _api_key():
        logger.info("Attempting Gemini plant guidance generation")
        try:
            answer = _call_gemini(question, context)
            logger.info("Gemini plant guidance generation succeeded")
            return PlantSuggestionResponse(
                answer=answer,
                provider="gemini",
                task_suggestion=_task_suggestion(question, answer),
            )
        except Exception:
            logger.exception("Gemini plant guidance generation failed")
            notice = "Smart answers are unavailable right now; showing general plant guidance."
    else:
        logger.info("Gemini API key not set; showing general plant guidance")
        notice = "Smart answers are not set up; showing general plant guidance."

    answer = _fallback_answer(context)
    return PlantSuggestionResponse(
        answer=answer,
        provider="fallback",
        notice=notice,
        task_suggestion=_task_suggestion(question, answer),
    )
