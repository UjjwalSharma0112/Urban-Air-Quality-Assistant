from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

import requests
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.aqi import AqiSnapshot
from app.models.household import Household
from app.schemas.aqi import AqiOverviewResponse, BestOutdoorWindow

OPEN_METEO_AQI_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
OPEN_METEO_WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
CACHE_TTL_MINUTES = 15
MATERIAL_AQI_DELTA = 25

STANDARD_LABELS = {
    "indian_cpcb": "Indian AQI (CPCB)",
    "us_epa": "US AQI (EPA)",
}

# Contiguous concentration breakpoints (bp_lo, bp_hi, idx_lo, idx_hi) in ug/m3
INDIAN_CPCB_BREAKPOINTS: Dict[str, List[Tuple[float, float, int, int]]] = {
    "PM2.5": [
        (0.0, 30.0, 0, 50),
        (30.0, 60.0, 51, 100),
        (60.0, 90.0, 101, 200),
        (90.0, 120.0, 201, 300),
        (120.0, 250.0, 301, 400),
        (250.0, 500.0, 401, 500),
    ],
    "PM10": [
        (0.0, 50.0, 0, 50),
        (50.0, 100.0, 51, 100),
        (100.0, 250.0, 101, 200),
        (250.0, 350.0, 201, 300),
        (350.0, 430.0, 301, 400),
        (430.0, 600.0, 401, 500),
    ],
    "NO2": [
        (0.0, 40.0, 0, 50),
        (40.0, 80.0, 51, 100),
        (80.0, 180.0, 101, 200),
        (180.0, 280.0, 201, 300),
        (280.0, 400.0, 301, 400),
        (400.0, 800.0, 401, 500),
    ],
    "O3": [
        (0.0, 50.0, 0, 50),
        (50.0, 100.0, 51, 100),
        (100.0, 168.0, 101, 200),
        (168.0, 208.0, 201, 300),
        (208.0, 748.0, 301, 400),
        (748.0, 1000.0, 401, 500),
    ],
}

US_EPA_BREAKPOINTS: Dict[str, List[Tuple[float, float, int, int]]] = {
    "PM2.5": [
        (0.0, 9.0, 0, 50),
        (9.0, 35.4, 51, 100),
        (35.4, 55.4, 101, 150),
        (55.4, 125.4, 151, 200),
        (125.4, 225.4, 201, 300),
        (225.4, 500.4, 301, 500),
    ],
    "PM10": [
        (0.0, 54.0, 0, 50),
        (54.0, 154.0, 51, 100),
        (154.0, 254.0, 101, 150),
        (254.0, 354.0, 151, 200),
        (354.0, 424.0, 201, 300),
        (424.0, 604.0, 301, 500),
    ],
    "NO2": [
        (0.0, 100.0, 0, 50),
        (100.0, 188.0, 51, 100),
        (188.0, 677.0, 101, 150),
        (677.0, 1220.0, 151, 200),
        (1220.0, 2348.0, 201, 300),
        (2348.0, 3850.0, 301, 500),
    ],
    "O3": [
        (0.0, 106.0, 0, 50),
        (106.0, 137.0, 51, 100),
        (137.0, 167.0, 101, 150),
        (167.0, 206.0, 151, 200),
        (206.0, 392.0, 201, 300),
        (392.0, 784.0, 301, 500),
    ],
}

INDIAN_CATEGORIES = [
    (50, "Good", "Minimal impact. Outdoor air quality is clean for most activities."),
    (100, "Satisfactory", "Minor breathing discomfort may affect sensitive individuals."),
    (200, "Moderate", "Breathing discomfort possible for people with asthma, children, and older adults."),
    (300, "Poor", "Breathing discomfort for most people on prolonged outdoor exposure."),
    (400, "Very Poor", "Respiratory illness risk on prolonged exposure; limit strenuous outdoor activity."),
    (500, "Severe", "Affects healthy people and poses serious risk to sensitive groups; stay indoors where possible."),
]

US_CATEGORIES = [
    (50, "Good", "Air quality is satisfactory with little or no risk."),
    (100, "Moderate", "Acceptable air quality; unusually sensitive people should reduce prolonged outdoor exertion."),
    (150, "Unhealthy for Sensitive Groups", "Sensitive groups may experience health effects; consider shortening intense outdoor activity."),
    (200, "Unhealthy", "Everyone may begin to experience health effects; reduce prolonged or heavy outdoor exertion."),
    (300, "Very Unhealthy", "Health alert: everyone may experience more serious effects; avoid strenuous outdoor activity."),
    (500, "Hazardous", "Emergency conditions; avoid outdoor physical exertion."),
]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _compute_subindex(conc: float, breakpoints: List[Tuple[float, float, int, int]]) -> int:
    value = max(0.0, float(conc))
    for bp_lo, bp_hi, idx_lo, idx_hi in breakpoints:
        if value <= bp_hi:
            span = bp_hi - bp_lo
            if span <= 0:
                return idx_hi
            return round(((idx_hi - idx_lo) / span) * (value - bp_lo) + idx_lo)
    return 500


def classify_aqi(aqi_value: int, standard: str) -> Tuple[str, str]:
    """Return (category, explanation) strictly for the specified AQI standard."""
    table = INDIAN_CATEGORIES if standard == "indian_cpcb" else US_CATEGORIES
    for upper, category, explanation in table:
        if aqi_value <= upper:
            return category, explanation
    return table[-1][1], table[-1][2]


def compute_aqi_from_pollutants(
    pollutants: Dict[str, Optional[float]],
    standard: str,
) -> Tuple[int, str, str, str]:
    """Compute (aqi_value, category, main_pollutant, explanation) from pollutant concentrations."""
    table = INDIAN_CPCB_BREAKPOINTS if standard == "indian_cpcb" else US_EPA_BREAKPOINTS
    subindices: Dict[str, int] = {}

    for pollutant, bps in table.items():
        conc = pollutants.get(pollutant)
        if conc is not None:
            subindices[pollutant] = _compute_subindex(conc, bps)

    if not subindices:
        category, explanation = classify_aqi(0, standard)
        return 0, category, "PM2.5", explanation

    main_pollutant = max(subindices, key=lambda key: subindices[key])
    aqi_value = subindices[main_pollutant]
    category, explanation = classify_aqi(aqi_value, standard)
    return aqi_value, category, main_pollutant, explanation


def detect_material_change(
    previous: Optional[AqiSnapshot],
    new_aqi: int,
    new_category: str,
    standard: str,
) -> Tuple[Optional[int], bool]:
    """Compare a new AQI reading against the previous valid snapshot."""
    if not previous:
        return None, False
    delta = new_aqi - previous.aqi_value
    changed = (
        previous.aqi_standard != standard
        or previous.category != new_category
        or abs(delta) >= MATERIAL_AQI_DELTA
    )
    return delta, changed


def find_best_outdoor_windows(
    forecast: List[Dict[str, Any]],
    standard: str,
) -> List[BestOutdoorWindow]:
    """Identify up to 2 lowest-AQI 2-hour daylight/evening windows from hourly forecast."""
    if len(forecast) < 2:
        return []

    candidates: List[Tuple[int, int, Dict[str, Any], Dict[str, Any]]] = []
    for idx in range(len(forecast) - 1):
        slot_a = forecast[idx]
        slot_b = forecast[idx + 1]
        aqi_a = slot_a.get("aqi")
        aqi_b = slot_b.get("aqi")
        if aqi_a is None or aqi_b is None:
            continue
        avg_aqi = round((aqi_a + aqi_b) / 2)
        candidates.append((avg_aqi, idx, slot_a, slot_b))

    candidates.sort(key=lambda item: (item[0], item[1]))
    windows: List[BestOutdoorWindow] = []
    used_indices = set()
    for avg_aqi, idx, slot_a, slot_b in candidates:
        if idx in used_indices or (idx + 1) in used_indices:
            continue
        used_indices.add(idx)
        used_indices.add(idx + 1)
        category, _ = classify_aqi(avg_aqi, standard)
        windows.append(
            BestOutdoorWindow(
                start_time=str(slot_a.get("time", "")),
                end_time=str(slot_b.get("time", "")),
                estimated_aqi=avg_aqi,
                category=category,
            )
        )
        if len(windows) >= 2:
            break
    return windows


def _fetch_open_meteo_payload(latitude: float, longitude: float) -> Dict[str, Any]:
    """Fetch current and hourly air quality + weather data from Open-Meteo."""
    aqi_res = requests.get(
        OPEN_METEO_AQI_URL,
        params={
            "latitude": latitude,
            "longitude": longitude,
            "current": "pm10,pm2_5,nitrogen_dioxide,ozone,us_aqi",
            "hourly": "pm10,pm2_5,nitrogen_dioxide,ozone",
            "forecast_days": 1,
            "timezone": "auto",
        },
        timeout=8,
    )
    aqi_res.raise_for_status()
    aqi_json = aqi_res.json()

    weather_res = requests.get(
        OPEN_METEO_WEATHER_URL,
        params={
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,precipitation,weather_code",
            "timezone": "auto",
        },
        timeout=8,
    )
    weather_res.raise_for_status()
    weather_json = weather_res.json()

    return {"aqi": aqi_json, "weather": weather_json}


def _parse_observed_at(raw_time: Optional[str]) -> datetime:
    if not raw_time:
        return _utcnow()
    try:
        parsed = datetime.fromisoformat(raw_time)
        return _ensure_utc(parsed)
    except ValueError:
        return _utcnow()


def _build_snapshot_fields(
    raw_payload: Dict[str, Any],
    standard: str,
) -> Dict[str, Any]:
    aqi_data = raw_payload.get("aqi") or {}
    current_aqi = aqi_data.get("current") or {}
    hourly = aqi_data.get("hourly") or {}

    pollutants = {
        "PM2.5": current_aqi.get("pm2_5"),
        "PM10": current_aqi.get("pm10"),
        "NO2": current_aqi.get("nitrogen_dioxide"),
        "O3": current_aqi.get("ozone"),
    }
    aqi_value, category, main_pollutant, _ = compute_aqi_from_pollutants(
        pollutants, standard
    )

    weather_current = (raw_payload.get("weather") or {}).get("current") or {}
    weather = {
        "temperature_c": weather_current.get("temperature_2m"),
        "humidity_pct": weather_current.get("relative_humidity_2m"),
        "wind_kmh": weather_current.get("wind_speed_10m"),
        "precipitation_mm": weather_current.get("precipitation"),
        "weather_code": weather_current.get("weather_code"),
    }

    times = hourly.get("time") or []
    pm25_list = hourly.get("pm2_5") or []
    pm10_list = hourly.get("pm10") or []
    no2_list = hourly.get("nitrogen_dioxide") or []
    o3_list = hourly.get("ozone") or []

    forecast: List[Dict[str, Any]] = []
    for idx, time_str in enumerate(times[:24]):
        slot_pollutants = {
            "PM2.5": pm25_list[idx] if idx < len(pm25_list) else None,
            "PM10": pm10_list[idx] if idx < len(pm10_list) else None,
            "NO2": no2_list[idx] if idx < len(no2_list) else None,
            "O3": o3_list[idx] if idx < len(o3_list) else None,
        }
        slot_aqi, slot_cat, _, _ = compute_aqi_from_pollutants(
            slot_pollutants, standard
        )
        forecast.append(
            {
                "time": time_str,
                "aqi": slot_aqi,
                "category": slot_cat,
                "pm2_5": slot_pollutants["PM2.5"],
                "pm10": slot_pollutants["PM10"],
                "no2": slot_pollutants["NO2"],
                "o3": slot_pollutants["O3"],
            }
        )

    observed_at = _parse_observed_at(current_aqi.get("time"))
    return {
        "aqi_value": aqi_value,
        "aqi_standard": standard,
        "category": category,
        "main_pollutant": main_pollutant,
        "pollutants_json": pollutants,
        "weather_json": weather,
        "forecast_json": forecast,
        "source": "Open-Meteo Air Quality & Weather",
        "observed_at": observed_at,
    }


def get_latest_snapshot(db: Session, household_id: str) -> Optional[AqiSnapshot]:
    return (
        db.query(AqiSnapshot)
        .filter(AqiSnapshot.household_id == household_id)
        .order_by(AqiSnapshot.fetched_at.desc())
        .first()
    )


def build_aqi_overview(
    household: Optional[Household],
    snapshot: Optional[AqiSnapshot],
    stale_notice: Optional[str] = None,
) -> AqiOverviewResponse:
    standard = household.aqi_standard if household else "indian_cpcb"
    label = STANDARD_LABELS.get(standard, standard)
    if not household:
        return AqiOverviewResponse(
            configured=False,
            aqi_standard=standard,
            aqi_standard_label=label,
        )

    explanation = None
    windows: List[BestOutdoorWindow] = []
    if snapshot:
        _, explanation = classify_aqi(snapshot.aqi_value, snapshot.aqi_standard)
        windows = find_best_outdoor_windows(snapshot.forecast_json, snapshot.aqi_standard)

    return AqiOverviewResponse(
        configured=True,
        location=household.location,
        aqi_standard=standard,
        aqi_standard_label=label,
        explanation=explanation,
        best_outdoor_windows=windows,
        snapshot=snapshot,  # type: ignore[arg-type]
        stale_notice=stale_notice,
    )


def refresh_aqi_for_household(
    db: Session,
    household: Household,
    force: bool = False,
) -> AqiOverviewResponse:
    """Fetch fresh AQI & weather on refresh/open while respecting cache window."""
    if household.latitude is None or household.longitude is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please choose a valid city in My Home so outdoor air quality can be looked up.",
        )

    latest = get_latest_snapshot(db, household.id)
    now = _utcnow()
    if (
        not force
        and latest is not None
        and latest.aqi_standard == household.aqi_standard
        and (_ensure_utc(latest.fetched_at) + timedelta(minutes=CACHE_TTL_MINUTES)) > now
    ):
        return build_aqi_overview(household, latest)

    try:
        raw_payload = _fetch_open_meteo_payload(household.latitude, household.longitude)
    except Exception:
        if latest is not None:
            return build_aqi_overview(
                household,
                latest,
                stale_notice="Could not reach the live air-quality service right now. Showing your most recent saved reading.",
            )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Live air-quality data is temporarily unavailable. Please try again shortly.",
        )

    fields = _build_snapshot_fields(raw_payload, household.aqi_standard)
    delta, is_material = detect_material_change(
        latest,
        fields["aqi_value"],
        fields["category"],
        household.aqi_standard,
    )

    snapshot = AqiSnapshot(
        household_id=household.id,
        change_from_previous=delta,
        is_material_change=is_material,
        **fields,
    )
    db.add(snapshot)
    db.commit()
    db.refresh(snapshot)
    return build_aqi_overview(household, snapshot)


def switch_aqi_standard(
    db: Session,
    household: Household,
    new_standard: str,
) -> AqiOverviewResponse:
    """Update the household's AQI scale and recalculate latest snapshot if present."""
    household.aqi_standard = new_standard
    db.commit()
    db.refresh(household)

    latest = get_latest_snapshot(db, household.id)
    if latest and latest.aqi_standard != new_standard:
        aqi_value, category, main_pollutant, _ = compute_aqi_from_pollutants(
            latest.pollutants_json, new_standard
        )
        updated_forecast: List[Dict[str, Any]] = []
        for slot in latest.forecast_json:
            slot_aqi, slot_cat, _, _ = compute_aqi_from_pollutants(
                {
                    "PM2.5": slot.get("pm2_5"),
                    "PM10": slot.get("pm10"),
                    "NO2": slot.get("no2"),
                    "O3": slot.get("o3"),
                },
                new_standard,
            )
            updated_forecast.append({**slot, "aqi": slot_aqi, "category": slot_cat})

        converted = AqiSnapshot(
            household_id=household.id,
            aqi_value=aqi_value,
            aqi_standard=new_standard,
            category=category,
            main_pollutant=main_pollutant,
            pollutants_json=latest.pollutants_json,
            weather_json=latest.weather_json,
            forecast_json=updated_forecast,
            source=latest.source,
            observed_at=latest.observed_at,
            change_from_previous=None,
            is_material_change=True,
        )
        db.add(converted)
        db.commit()
        db.refresh(converted)
        latest = converted

    return build_aqi_overview(household, latest)
