from typing import List, Optional

from app.models.aqi import AqiSnapshot
from app.schemas.mask import MaskAdviceResponse, MaskChecklistItem
from app.services.aqi_service import STANDARD_LABELS

PARTICULATE_POLLUTANTS = {"PM2.5", "PM10"}
GAS_POLLUTANTS = {"O3", "NO2"}

BASE_FIT_CHECKLIST = [
    MaskChecklistItem(
        title="Check the perimeter seal",
        detail="Press the nose clip gently over the bridge of your nose and verify air does not leak around your cheeks or chin when exhaling.",
    ),
    MaskChecklistItem(
        title="Choose the right size and strap tension",
        detail="A snug, well-fitting headband mask seals more reliably than a loose ear-loop mask. Replace it if straps stretch or the mask becomes damp.",
    ),
    MaskChecklistItem(
        title="Match breathing comfort to your activity",
        detail="During brisk walking or exercise, breathing resistance rises; lowering exertion or moving indoors is often safer than relying on a mask alone.",
    ),
]

SAFETY_LIMITATIONS = [
    "No mask makes every outdoor condition safe—avoiding peak pollution hours and reducing heavy outdoor exertion remains important.",
    "A higher filtration label does not make up for gaps or poor facial fit.",
    "Standard cloth or loose surgical masks allow fine particles to bypass around the edges.",
]

MEDICAL_DISCLAIMER = (
    "If you have asthma, heart or lung conditions, or feel dizzy, short of breath, or unwell while wearing a mask, "
    "stop strenuous activity and seek guidance from a qualified healthcare professional."
)


def build_mask_guidance(
    snapshot: Optional[AqiSnapshot],
    activity: str = "commute",
    has_facial_hair: bool = False,
) -> MaskAdviceResponse:
    """Build deterministic, standards-based mask advice without mapping AQI to N95/N99/N100."""
    checklist: List[MaskChecklistItem] = list(BASE_FIT_CHECKLIST)
    if has_facial_hair:
        checklist.append(
            MaskChecklistItem(
                title="Facial hair reduces tight-fitting seal",
                detail="Beards or stubble crossing the respirator sealing surface prevent a reliable tight seal and let unfiltered air leak in.",
            )
        )

    if not snapshot:
        return MaskAdviceResponse(
            activity=activity,
            has_facial_hair=has_facial_hair,
            primary_concern_type="unknown",
            headline="General outdoor particulate guidance",
            summary="No outdoor air-quality reading has been saved yet. Refresh your city air-quality reading first for pollutant-specific guidance.",
            recommended_options=[
                "For fine dust or smoke (particulate pollution), a properly fitted NIOSH-approved N95 or FFP2 particulate respirator helps reduce inhaled particles.",
            ],
            fit_and_use_checklist=checklist,
            limitations_and_safety=SAFETY_LIMITATIONS,
            medical_disclaimer=MEDICAL_DISCLAIMER,
        )

    standard_label = STANDARD_LABELS.get(snapshot.aqi_standard, snapshot.aqi_standard)
    main_pollutant = snapshot.main_pollutant
    is_gas = main_pollutant in GAS_POLLUTANTS
    is_clean = snapshot.aqi_value <= 50

    if is_gas:
        concern_type = "gas_or_vapour"
        headline = f"Primary pollutant is {main_pollutant} (gas/vapour)"
        summary = (
            f"Your latest reading ({snapshot.aqi_value} {standard_label} — {snapshot.category}) is driven primarily by {main_pollutant}. "
            "Particulate-only respirators such as N95 or FFP2 do not filter gases or vapours like ozone or nitrogen dioxide."
        )
        options = [
            "Prefer shifting prolonged outdoor exertion indoors or to lower-pollution hours rather than relying on a particulate mask for gas pollutants.",
            "If fine particles (PM2.5/PM10) are also elevated during your trip, a well-fitting N95 or FFP2 respirator can reduce the particulate portion.",
        ]
    elif is_clean:
        concern_type = "particulate"
        headline = "Outdoor air quality is currently good"
        summary = (
            f"Your latest reading is {snapshot.aqi_value} ({standard_label} — {snapshot.category}), with {main_pollutant} as the main pollutant. "
            "A respirator is generally not needed for routine outdoor trips unless you are unusually sensitive or near local dust or smoke."
        )
        options = [
            "Keep a well-fitting NIOSH-approved N95 or FFP2 particulate respirator on hand if passing busy roads, construction dust, or local smoke.",
        ]
    else:
        concern_type = "particulate"
        headline = f"Particulate pollution ({main_pollutant}) is elevated"
        summary = (
            f"Your latest reading is {snapshot.aqi_value} ({standard_label} — {snapshot.category}), driven by {main_pollutant}. "
            "For particulate pollution during outdoor travel, a properly fitted NIOSH-approved N95 or FFP2 respirator can reduce inhaled fine particles."
        )
        options = [
            "NIOSH-approved N95 or certified FFP2 particulate respirator with a snug nose-bridge and cheek seal.",
            "For strenuous outdoor exercise, consider moving the workout indoors or choosing a lower-AQI window instead of exercising intensely in a tight mask.",
        ]

    limitations = list(SAFETY_LIMITATIONS)
    if is_gas:
        limitations.insert(
            0,
            "Particulate respirators (N95 / FFP2) trap airborne particles, not gases such as ozone (O3) or nitrogen dioxide (NO2).",
        )

    return MaskAdviceResponse(
        activity=activity,
        has_facial_hair=has_facial_hair,
        primary_concern_type=concern_type,
        main_pollutant=main_pollutant,
        aqi_value=snapshot.aqi_value,
        aqi_standard=snapshot.aqi_standard,
        aqi_standard_label=standard_label,
        category=snapshot.category,
        source=snapshot.source,
        observed_at=snapshot.observed_at,
        headline=headline,
        summary=summary,
        recommended_options=options,
        fit_and_use_checklist=checklist,
        limitations_and_safety=limitations,
        medical_disclaimer=MEDICAL_DISCLAIMER,
    )
