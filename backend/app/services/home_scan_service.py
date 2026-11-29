import base64
import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

import requests
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.home import HomeScan
from app.models.household import Household
from app.schemas.home_scan import HomeScanResponse, RoomObservation

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

GEMINI_API_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
)
MAX_IMAGE_BYTES = 6 * 1024 * 1024
CONFIRM_THRESHOLD = 0.7
ALLOWED_LABELS = {
    "room type",
    "window direction",
    "air purifier",
    "exhaust ventilation",
    "obvious source of moisture",
    "plant",
    "carpet or soft furnishing",
    "clutter near vents",
}
BANNED_CLAIM = re.compile(
    r"\b\d{4}-\d{2}-\d{2}\b"
    r"|\b(?:aqi|air quality index|indoor sensor|pm2\.5|pm10)\b(?:\s*(?:is|of|:)\s*\d+)?",
    re.IGNORECASE,
)
ALLOWED_VALUES_BY_LABEL = {
    "room type": {
        "bedroom",
        "living room",
        "kitchen",
        "bathroom",
        "study",
        "balcony",
        "dining",
        "other",
        "not visible",
        "unconfirmed",
    },
    "window direction": {"north", "south", "east", "west", "unknown", "not visible"},
    "air purifier": {"visible", "not visible", "unknown"},
    "exhaust ventilation": {"visible", "not visible", "unknown"},
    "obvious source of moisture": {"visible", "not visible", "unknown"},
    "plant": {"visible", "not visible", "unknown"},
    "carpet or soft furnishing": {"visible", "not visible", "unknown"},
    "clutter near vents": {"visible", "not visible", "unknown"},
}


def _clean(value: Any, max_length: int = 120) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()[:max_length]


def _room_label(hint: Optional[str], filename: Optional[str]) -> str:
    return (
        _clean(hint)
        or _clean((filename or "").rsplit(".", 1)[0])
        or "Room scan"
    )


def _fallback_observations(room_label: str) -> List[RoomObservation]:
    return [
        RoomObservation(label="Room label", value=room_label, confidence=0.55),
        RoomObservation(label="Likely room type", value="unconfirmed", confidence=0.25),
        RoomObservation(label="Window direction", value="unknown", confidence=0.1),
        RoomObservation(label="Air purifier", value="not detected", confidence=0.2),
        RoomObservation(label="Exhaust ventilation", value="not detected", confidence=0.2),
    ]


def _extract_text(payload: Dict[str, Any]) -> str:
    candidates = payload.get("candidates") or []
    parts = (candidates[0].get("content") or {}).get("parts") or []
    return "".join(str(part.get("text") or "") for part in parts).strip()


def _normalize_observation_value(value: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", " ", value.strip().lower()).strip()
    return cleaned.replace(" facing", "")


def _is_allowed_observation(label: str, value: str) -> bool:
    allowed = ALLOWED_VALUES_BY_LABEL.get(label.strip().lower())
    if not allowed:
        return False
    return _normalize_observation_value(value) in allowed


def _gemini_observations(
    image_bytes: bytes,
    content_type: str,
    room_label: str,
) -> List[RoomObservation]:
    settings = get_settings()
    api_key = (settings.GEMINI_API_KEY or "").strip().strip('"').strip("'")
    if not api_key:
        raise ValueError("Gemini is not configured.")

    prompt = (
        "Inspect this room photo for a home wellness app. "
        "Return ONLY JSON shaped as "
        '{"observations":[{"label":string,"value":string,"confidence":number}]}. '
        "Include at most eight observations. Use labels: room type, window direction, "
        "air purifier, exhaust ventilation, obvious source of moisture, plant, "
        "carpet or soft furnishing, clutter near vents. For room type use only "
        "bedroom, living room, kitchen, bathroom, study, balcony, dining, other, or "
        "not visible. For window direction use only north, south, east, west, unknown, "
        "or not visible. For all other labels use only visible, not visible, or unknown. "
        "Confidence must be between 0 and 1. "
        "Do not invent brand names, dates, sensor readings, air-quality values, or rooms. "
        f"User room hint: {room_label}."
    )
    response = requests.post(
        GEMINI_API_URL.format(model=settings.GEMINI_MODEL),
        headers={"x-goog-api-key": api_key},
        json={
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {"text": prompt},
                        {
                            "inline_data": {
                                "mime_type": content_type,
                                "data": base64.b64encode(image_bytes).decode("ascii"),
                            }
                        },
                    ],
                }
            ],
            "generationConfig": {"responseMimeType": "application/json"},
        },
        timeout=15,
    )
    response.raise_for_status()
    raw = _extract_text(response.json())
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)
    parsed = json.loads(raw)
    items = parsed.get("observations") if isinstance(parsed, dict) else None
    if not isinstance(items, list):
        raise ValueError("Gemini returned an unexpected room scan.")

    observations: List[RoomObservation] = []
    for item in items[:8]:
        if not isinstance(item, dict):
            continue
        label = _clean(item.get("label"), 60)
        value = _clean(item.get("value"), 160)
        if not label or not value:
            continue
        label = label.strip().lower()
        if label not in ALLOWED_LABELS:
            continue
        if not _is_allowed_observation(label, value):
            continue
        if BANNED_CLAIM.search(value) or BANNED_CLAIM.search(label):
            raise ValueError("Gemini room scan contained an out-of-scope claim.")
        if api_key and api_key in value:
            raise ValueError("Gemini room scan contained a credential.")
        observations.append(
            RoomObservation(
                label=label,
                value=value,
                confidence=max(0.0, min(1.0, float(item.get("confidence") or 0))),
            )
        )
    if not observations:
        raise ValueError("Gemini returned an unusable room scan.")
    return observations


def _needs_confirmation(observations: List[RoomObservation]) -> List[str]:
    return [item.label for item in observations if item.confidence < CONFIRM_THRESHOLD]


def _to_response(scan: HomeScan) -> HomeScanResponse:
    observations = [
        RoomObservation.model_validate(item)
        for item in (scan.observations_json or {}).get("observations", [])
    ]
    return HomeScanResponse(
        id=scan.id,
        household_id=scan.household_id,
        room_label=scan.room_label,
        observations=observations,
        needs_confirmation=_needs_confirmation(observations),
        source=scan.source,
        image_retained=False,
        created_at=scan.created_at,
    )


def analyze_and_store(
    db: Session,
    household: Household,
    image_bytes: bytes,
    content_type: str,
    filename: Optional[str],
    room_hint: Optional[str],
) -> HomeScanResponse:
    if not image_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please choose a room photo to scan.",
        )
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Room photos must be smaller than 6 MB.",
        )
    if not content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload an image file.",
        )

    room_label = _room_label(room_hint, filename)
    source = "fallback"
    try:
        observations = _gemini_observations(image_bytes, content_type, room_label)
        source = "gemini"
    except Exception:
        logger.exception("Room scan analysis fell back to structured observations")
        observations = _fallback_observations(room_label)

    scan = HomeScan(
        household_id=household.id,
        room_label=room_label,
        observations_json={
            "observations": [item.model_dump() for item in observations],
            "needs_confirmation": _needs_confirmation(observations),
        },
        source=source,
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)
    return _to_response(scan)


def list_scans(db: Session, household_id: str) -> List[HomeScanResponse]:
    scans = (
        db.query(HomeScan)
        .filter(HomeScan.household_id == household_id)
        .order_by(HomeScan.created_at.desc())
        .all()
    )
    return [_to_response(scan) for scan in scans]
