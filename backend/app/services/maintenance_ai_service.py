import json
import re
import logging
from typing import Any, Dict, List, Optional, Tuple

import requests
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

from app.core.config import get_settings
from app.models.household import Device, Room
from app.schemas.maintenance import MaintenanceSuggestion, MaintenanceSuggestionResponse
from app.services.maintenance_service import TASK_DEFAULTS

GEMINI_API_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
)
MAX_SUGGESTIONS = 5

STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "asked",
    "based",
    "before",
    "built",
    "by",
    "for",
    "from",
    "get",
    "in",
    "into",
    "is",
    "it",
    "its",
    "make",
    "matched",
    "of",
    "on",
    "or",
    "preset",
    "show",
    "that",
    "the",
    "this",
    "to",
    "use",
    "using",
    "with",
    "you",
    "your",
}

KEYWORD_HINTS: List[Tuple[str, Tuple[str, ...]]] = [
    ("kitchen_chimney", ("chimney", "exhaust hood", "kitchen hood")),
    ("purifier_prefilter", ("pre filter", "pre-filter", "prefilter")),
    ("purifier_filter", ("purifier filter", "main filter", "filter")),
    ("damp_dusting", ("damp cloth", "damp-cloth", "dusting", "dust")),
    ("curtains", ("curtain",)),
    ("carpets", ("carpet", "rug")),
    ("ac_filter", ("ac filter", "a/c filter", "air conditioner")),
    ("exhaust_fan", ("exhaust fan", "ventilation fan")),
    ("humidifier", ("humidifier",)),
]

DEVICE_ALIASES = {
    "air_purifier": ("purifier",),
    "kitchen_chimney": ("chimney",),
    "ac": ("ac", "air conditioner"),
    "exhaust_fan": ("fan",),
    "humidifier": ("humidifier",),
}


def _normalize(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.strip().lower()).strip()


def _coerce_interval(value: Any, default: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        parsed = default
    return min(1095, max(1, parsed))


def _infer_interval(text: str, default: int) -> int:
    lowered = text.lower()
    every = re.search(
        r"\bevery\s+(\d{1,4})\s*(day|days|week|weeks|month|months)\b", lowered
    )
    if every:
        amount = int(every.group(1))
        unit = every.group(2)
        multiplier = 7 if unit.startswith("week") else 30 if unit.startswith("month") else 1
        return _coerce_interval(amount * multiplier, default)
    for word, days in (
        ("daily", 1),
        ("weekly", 7),
        ("fortnightly", 14),
        ("monthly", 30),
        ("quarterly", 90),
    ):
        if re.search(r"\b" + word + r"\b", lowered):
            return days
    return default


def _device_candidates(device: Device) -> List[str]:
    parts = [_normalize(device.device_type)]
    parts.extend(DEVICE_ALIASES.get(device.device_type, ()))
    if device.brand_model:
        parts.append(_normalize(device.brand_model))
    return sorted({part for part in parts if part}, key=len, reverse=True)


def _find_room(name: str, rooms: List[Room]) -> Optional[str]:
    normalized = _normalize(name)
    if not normalized:
        return None
    for room in rooms:
        if _normalize(room.name) == normalized:
            return room.id
    return None


def _find_device(label: str, devices: List[Device]) -> Optional[str]:
    normalized = _normalize(label)
    if not normalized:
        return None
    for device in devices:
        if normalized in _device_candidates(device):
            return device.id
    return None


def _find_room_in_text(text: str, rooms: List[Room]) -> Optional[str]:
    normalized = _normalize(text)
    if not normalized:
        return None
    for room in sorted(rooms, key=lambda item: len(_normalize(item.name)), reverse=True):
        term = _normalize(room.name)
        if term and re.search(rf"\b{re.escape(term)}\b", normalized):
            return room.id
    return None


def _find_device_in_text(text: str, devices: List[Device]) -> Optional[str]:
    normalized = _normalize(text)
    if not normalized:
        return None
    candidates: List[Tuple[str, str]] = []
    for device in devices:
        for candidate in _device_candidates(device):
            candidates.append((candidate, device.id))
    for candidate, device_id in sorted(candidates, key=lambda item: len(item[0]), reverse=True):
        if re.search(rf"\b{re.escape(candidate)}\b", normalized):
            return device_id
    return None


def _grounding_vocabulary(
    text: str, rooms: List[Room], devices: List[Device]
) -> set[str]:
    vocabulary = set(_normalize(text).split())
    for room in rooms:
        vocabulary.update(_normalize(room.name).split())
    for device in devices:
        vocabulary.update(_normalize(device.device_type).split())
        vocabulary.update(_normalize(device.brand_model or "").split())
        for alias in DEVICE_ALIASES.get(device.device_type, ()):
            vocabulary.update(_normalize(alias).split())
    for preset in TASK_DEFAULTS.values():
        vocabulary.update(_normalize(preset.label).split())
    vocabulary.update(_normalize("custom reminder").split())
    return vocabulary


def _is_grounded_text(value: Any, vocabulary: set[str]) -> bool:
    text = str(value or "").strip()
    if not text:
        return True
    tokens = [token for token in _normalize(text).split() if token not in STOPWORDS]
    if not tokens:
        return False

    def grounded(token: str) -> bool:
        if token in vocabulary:
            return True
        for suffix in ("ly", "ing", "ed", "es", "s"):
            if token.endswith(suffix) and token[: -len(suffix)] in vocabulary:
                return True
        return False

    return all(grounded(token) for token in tokens)


def _is_grounded_suggestion(
    item: Dict[str, Any], text: str, rooms: List[Room], devices: List[Device]
) -> bool:
    vocabulary = _grounding_vocabulary(text, rooms, devices)
    fields = (item.get("title") or item.get("text"), item.get("notes"), item.get("reason"))
    return all(_is_grounded_text(field, vocabulary) for field in fields)


def _build_suggestion(
    item: Dict[str, Any],
    rooms: List[Room],
    devices: List[Device],
    title_override: Optional[str] = None,
    interval_override: Optional[int] = None,
    bind_text: Optional[str] = None,
    interval_text: Optional[str] = None,
) -> MaintenanceSuggestion:
    raw_type = str(item.get("task_type") or "").strip().lower().replace(" ", "_")
    allowed_types = set(TASK_DEFAULTS) | {"custom"}
    task_type = raw_type if raw_type in allowed_types else "custom"
    preset = TASK_DEFAULTS.get(task_type)

    title_source = title_override or item.get("title") or item.get("text") or ""
    title = str(title_source).strip()[:160]
    if not title:
        title = preset.label if preset else "Custom reminder"
    if title[0].islower():
        title = title[0].upper() + title[1:]

    default_interval = preset.default_interval_days if preset else 30
    if interval_override is not None:
        interval = interval_override
    else:
        interval = _infer_interval(interval_text or str(title_source), default_interval)
    notes = str(item.get("notes") or "").strip()[:500] or None
    reason = str(item.get("reason") or "").strip()[:160] or None

    room_id = _find_room(str(item.get("room_name") or ""), rooms)
    device_id = _find_device(str(item.get("device_label") or ""), devices)
    if bind_text:
        room_id = room_id or _find_room_in_text(bind_text, rooms)
        device_id = device_id or _find_device_in_text(bind_text, devices)

    return MaintenanceSuggestion(
        task_type=task_type,
        title=title,
        interval_days=interval,
        notes=notes,
        room_id=room_id,
        device_id=device_id,
        reason=reason,
    )


def _split_chunks(text: str) -> List[str]:
    chunks = [
        chunk.strip()
        for chunk in re.split(r"[\n,;]|\band\b|\balso\b", text, flags=re.IGNORECASE)
    ]
    chunks = [chunk for chunk in chunks if len(chunk) >= 2][:MAX_SUGGESTIONS]
    return chunks or [text.strip()]


def _match_source_phrase(item: Dict[str, Any], chunks: List[str]) -> Optional[str]:
    source = _normalize(str(item.get("source_phrase") or ""))
    if not source:
        return None
    for chunk in chunks:
        normalized_chunk = _normalize(chunk)
        if normalized_chunk == source or source in normalized_chunk:
            return chunk
    return None


def _fallback_suggestions(
    text: str, rooms: List[Room], devices: List[Device]
) -> List[MaintenanceSuggestion]:
    chunks = _split_chunks(text)

    suggestions: List[MaintenanceSuggestion] = []
    for chunk in chunks:
        lowered = chunk.lower()
        task_type = "custom"
        for preset_type, keywords in KEYWORD_HINTS:
            if any(keyword in lowered for keyword in keywords):
                task_type = preset_type
                break
        preset = TASK_DEFAULTS.get(task_type)
        default_interval = preset.default_interval_days if preset else 30
        suggestions.append(
            _build_suggestion(
                {
                    "task_type": task_type,
                    "room_name": "",
                    "device_label": "",
                    "notes": None,
                    "reason": "Matched a built-in maintenance preset.",
                },
                rooms,
                devices,
                title_override=chunk.strip(" .!")[:160],
                interval_override=_infer_interval(chunk, default_interval),
                bind_text=chunk,
            )
        )
    return suggestions


def _build_context(rooms: List[Room], devices: List[Device]) -> Dict[str, Any]:
    task_types = [
        {
            "key": key,
            "label": item.label,
            "default_interval_days": item.default_interval_days,
        }
        for key, item in TASK_DEFAULTS.items()
    ]
    task_types.append(
        {
            "key": "custom",
            "label": "Custom reminder",
            "default_interval_days": 30,
        }
    )
    return {
        "task_types": task_types,
        "rooms": [{"name": room.name} for room in rooms],
        "devices": [
            {
                "label": " ".join(
                    part
                    for part in (device.device_type.replace("_", " "), device.brand_model)
                    if part
                )
            }
            for device in devices
        ],
    }


def _build_prompt(text: str, context: Dict[str, Any]) -> str:
    return (
        "Turn a household reminder phrase into structured maintenance task drafts. "
        "Return ONLY a JSON object shaped as "
        '{"suggestions": [{"task_type": str, "title": str, "interval_days": int, '
        '"notes": str, "room_name": str, "device_label": str, "reason": str, '
        '"source_phrase": str}]}. '
        f"Return at most {MAX_SUGGESTIONS} drafts, one per distinct reminder. "
        "source_phrase must exactly copy the part of the user phrase for that draft. "
        "task_type must exactly match one allowed key or 'custom'. "
        "Do not set interval_days; the app derives intervals from the user phrase. "
        "room_name and device_label must exactly match one listed value or be empty. "
        "Do not invent manufacturer instructions, dates, room names, or device models. "
        "Keep title and reason short and write them in the user's language.\n"
        f"User phrase: {text}\n"
        f"Allowed task types: {json.dumps(context['task_types'])}\n"
        f"Rooms: {json.dumps(context['rooms'])}\n"
        f"Devices: {json.dumps(context['devices'])}\n"
    )


def _call_gemini(text: str, context: Dict[str, Any]) -> List[Dict[str, Any]]:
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
                    {"role": "user", "parts": [{"text": _build_prompt(text, context)}]}
                ],
                "generationConfig": {"responseMimeType": "application/json"},
            },
            timeout=12,
        )
        response.raise_for_status()
        logger.info("Gemini call succeeded")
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
    items = parsed.get("suggestions") if isinstance(parsed, dict) else parsed
    if not isinstance(items, list):
        raise ValueError("Gemini returned an unexpected payload.")
    cleaned_items: List[Dict[str, Any]] = []
    for item in items[:MAX_SUGGESTIONS]:
        if not isinstance(item, dict):
            continue
        cleaned: Dict[str, Any] = {}
        for key, value in item.items():
            cleaned[key] = value.strip() if isinstance(value, str) else value
        cleaned_items.append(cleaned)
    return cleaned_items


def suggest_maintenance_tasks(
    text: str, rooms: List[Room], devices: List[Device]
) -> MaintenanceSuggestionResponse:
    settings = get_settings()
    notice: Optional[str] = None
    no_usable_notice = (
        "Gemini returned no usable suggestions; showing built-in suggestions."
    )
    if settings.GEMINI_API_KEY.strip():
        logger.info("Attempting Gemini maintenance‑suggestion generation")
        try:
            items = _call_gemini(text, _build_context(rooms, devices))
            chunks = _split_chunks(text)
            matched: List[Tuple[Dict[str, Any], str]] = []
            for item in items:
                if not _is_grounded_suggestion(item, text, rooms, devices):
                    continue
                source_phrase = _match_source_phrase(item, chunks)
                if source_phrase:
                    matched.append((item, source_phrase))
            suggestions = [
                _build_suggestion(
                    item,
                    rooms,
                    devices,
                    bind_text=source_phrase,
                    interval_text=source_phrase,
                )
                for item, source_phrase in matched
            ]
            if suggestions:
                logger.info("Gemini maintenance‑suggestion generation succeeded")
                return MaintenanceSuggestionResponse(
                    suggestions=suggestions, provider="gemini"
                )
            logger.info("Gemini returned no usable suggestions")
            notice = no_usable_notice
        except Exception:
            logger.exception("Gemini maintenance suggestion generation failed")
            notice = "Gemini is unavailable right now; showing built-in suggestions."
    else:
        logger.info("Gemini API key not set; showing built‑in suggestions")
        notice = (
            "Add GEMINI_API_KEY in backend/.env to use Gemini; "
            "showing built-in suggestions."
        )

    return MaintenanceSuggestionResponse(
        suggestions=_fallback_suggestions(text, rooms, devices),
        provider="fallback",
        notice=notice,
    )
