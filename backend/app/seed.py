from datetime import date, datetime, timedelta, timezone

from sqlalchemy import text

from app.core.database import DEMO_LOCK_KEY, SessionLocal, database_url, init_db
from app.models.aqi import AqiSnapshot
from app.models.home import HomeScan, PlantRecord
from app.models.household import Device, FamilyMember, Household, Room
from app.models.maintenance import MaintenanceHistory, MaintenanceTask
from app.models.user import User
from app.services.aqi_service import compute_aqi_from_pollutants
from app.services.maintenance_service import compute_task_status

DEMO_EMAIL = "demo@airvana.app"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _acquire_demo_lock(db) -> None:
    if database_url.startswith("postgresql+psycopg://"):
        db.execute(
            text("SELECT pg_advisory_xact_lock(:key)"), {"key": DEMO_LOCK_KEY}
        )


def _delete_demo_user(db) -> None:
    user = db.query(User).filter(User.email == DEMO_EMAIL).first()
    if not user:
        return

    household_ids = [
        row[0]
        for row in db.query(Household.id)
        .filter(Household.owner_user_id == user.id)
        .all()
    ]
    if household_ids:
        db.query(MaintenanceHistory).filter(
            MaintenanceHistory.household_id.in_(household_ids)
        ).delete(synchronize_session=False)
        db.query(MaintenanceTask).filter(
            MaintenanceTask.household_id.in_(household_ids)
        ).delete(synchronize_session=False)
        db.query(PlantRecord).filter(
            PlantRecord.household_id.in_(household_ids)
        ).delete(synchronize_session=False)
        db.query(HomeScan).filter(HomeScan.household_id.in_(household_ids)).delete(
            synchronize_session=False
        )
        db.query(Device).filter(Device.household_id.in_(household_ids)).delete(
            synchronize_session=False
        )
        db.query(Room).filter(Room.household_id.in_(household_ids)).delete(
            synchronize_session=False
        )
        db.query(FamilyMember).filter(
            FamilyMember.household_id.in_(household_ids)
        ).delete(synchronize_session=False)
        db.query(AqiSnapshot).filter(
            AqiSnapshot.household_id.in_(household_ids)
        ).delete(synchronize_session=False)
        db.query(Household).filter(Household.id.in_(household_ids)).delete(
            synchronize_session=False
        )
    db.delete(user)
    db.flush()


def _add_task(
    db,
    household_id: str,
    task_type: str,
    title: str,
    interval_days: int,
    days_ago: int,
    now: datetime,
    room_id: str | None = None,
    device_id: str | None = None,
    notes: str | None = None,
) -> MaintenanceTask:
    last_completed = now - timedelta(days=days_ago)
    next_due = last_completed + timedelta(days=interval_days)
    task = MaintenanceTask(
        household_id=household_id,
        room_id=room_id,
        device_id=device_id,
        task_type=task_type,
        title=title,
        last_completed_at=last_completed,
        interval_days=interval_days,
        next_due_at=next_due,
        status=compute_task_status(next_due, now),
        notes=notes,
        is_active=True,
    )
    db.add(task)
    db.flush()
    db.add(
        MaintenanceHistory(
            task_id=task.id,
            household_id=household_id,
            completed_at=last_completed,
            notes=notes,
        )
    )
    return task


def _add_aqi_snapshot(db, household: Household, now: datetime) -> None:
    standard = household.aqi_standard
    pollutants = {
        "PM2.5": 78.0,
        "PM10": 112.0,
        "NO2": 46.0,
        "O3": 52.0,
    }
    aqi_value, category, main_pollutant, _ = compute_aqi_from_pollutants(
        pollutants, standard
    )

    base_hour = now.replace(minute=0, second=0, microsecond=0)
    forecast = []
    for offset in range(8):
        pm25 = max(22.0, 78.0 - offset * 7.0)
        pm10 = max(40.0, 112.0 - offset * 9.0)
        slot_aqi, slot_category, _, _ = compute_aqi_from_pollutants(
            {"PM2.5": pm25, "PM10": pm10}, standard
        )
        forecast.append(
            {
                "time": (base_hour + timedelta(hours=offset)).isoformat(),
                "aqi": slot_aqi,
                "category": slot_category,
                "pm2_5": pm25,
                "pm10": pm10,
            }
        )

    db.add(
        AqiSnapshot(
            household_id=household.id,
            aqi_value=aqi_value,
            aqi_standard=standard,
            category=category,
            main_pollutant=main_pollutant,
            pollutants_json=pollutants,
            weather_json={
                "temperature_c": 29.0,
                "humidity_pct": 68,
                "wind_kmh": 12.0,
                "precipitation_mm": 0.0,
                "weather_code": 2,
            },
            forecast_json=forecast,
            source="Demo data (sample readings)",
            observed_at=now - timedelta(minutes=20),
            fetched_at=now,
            change_from_previous=None,
            is_material_change=False,
        )
    )


def seed_demo_data(existing_db=None) -> None:
    init_db()
    now = _utcnow()

    db = existing_db or SessionLocal()
    try:
        if existing_db is None:
            _acquire_demo_lock(db)
        _delete_demo_user(db)

        user = User(
            email=DEMO_EMAIL,
            full_name="Demo User",
            password_hash=None,
            auth_provider="demo",
        )
        db.add(user)
        db.flush()

        household = Household(
            owner_user_id=user.id,
            location="Bengaluru, Karnataka, India",
            latitude=12.9716,
            longitude=77.5946,
            aqi_standard="indian_cpcb",
            household_size=4,
            preferences_json={
                "budget": "moderate",
                "language": "en",
                "notifications_enabled": True,
                "typical_outdoor_hours": 2.5,
            },
        )
        db.add(household)
        db.flush()

        for member in [
            {
                "display_name": "Aarav",
                "age_group": "adult",
                "routine_json": {
                    "activities": ["work", "commute"],
                    "outdoor_window": "08:30-09:30",
                    "notes": "Office commute by bike on most weekdays.",
                },
                "considerations_json": {"notes": None},
            },
            {
                "display_name": "Meera",
                "age_group": "adult",
                "routine_json": {
                    "activities": ["work", "evening_walk"],
                    "outdoor_window": "18:30-19:15",
                    "notes": "Prefers walking after sunset.",
                },
                "considerations_json": {"notes": None},
            },
            {
                "display_name": "Riya",
                "age_group": "child",
                "routine_json": {
                    "activities": ["school", "play"],
                    "outdoor_window": "07:45-08:15",
                    "notes": "School run in the morning.",
                },
                "considerations_json": {"notes": None},
            },
            {
                "display_name": "Nani",
                "age_group": "senior",
                "routine_json": {
                    "activities": ["morning_walk"],
                    "outdoor_window": "06:30-07:00",
                    "notes": "Short walk near the apartment.",
                },
                "considerations_json": {"notes": "Asthma; keep rescue inhaler nearby."},
            },
        ]:
            db.add(FamilyMember(household_id=household.id, **member))

        bedroom = Room(
            household_id=household.id,
            name="Bedroom",
            room_type="bedroom",
            confirmed_details_json={
                "window_direction": "east",
                "has_purifier": True,
                "has_exhaust": False,
                "notes": "One large window; curtains fitted.",
            },
        )
        living_room = Room(
            household_id=household.id,
            name="Living room",
            room_type="living_room",
            confirmed_details_json={
                "window_direction": "north",
                "has_purifier": False,
                "has_exhaust": False,
                "notes": "Balcony door opens into the living room.",
            },
        )
        kitchen = Room(
            household_id=household.id,
            name="Kitchen",
            room_type="kitchen",
            confirmed_details_json={
                "window_direction": "west",
                "has_purifier": False,
                "has_exhaust": True,
                "notes": "Exhaust hood vents outdoors.",
            },
        )
        balcony = Room(
            household_id=household.id,
            name="Balcony",
            room_type="balcony",
            confirmed_details_json={
                "window_direction": "south",
                "has_purifier": False,
                "has_exhaust": False,
                "notes": "Partly shaded by the neighbouring building.",
            },
        )
        for room in (bedroom, living_room, kitchen, balcony):
            db.add(room)
        db.flush()

        purifier = Device(
            household_id=household.id,
            room_id=bedroom.id,
            device_type="air_purifier",
            brand_model="Coway Airmega 300",
            manufacturer_guidance_json={
                "recommended_interval_days": 180,
                "notes": "Follow the filter indicator; main filter rated for about 6 months.",
            },
        )
        chimney = Device(
            household_id=household.id,
            room_id=kitchen.id,
            device_type="kitchen_chimney",
            brand_model="Faber Hood Versa 3D",
            manufacturer_guidance_json={
                "recommended_interval_days": 30,
                "notes": "Deep clean depends on cooking frequency and grease build-up.",
            },
        )
        ac = Device(
            household_id=household.id,
            room_id=living_room.id,
            device_type="ac",
            brand_model="Voltas 1.5 Ton Inverter",
            manufacturer_guidance_json={
                "recommended_interval_days": 30,
                "notes": "Wash the removable mesh filter every few weeks in summer.",
            },
        )
        exhaust_fan = Device(
            household_id=household.id,
            room_id=kitchen.id,
            device_type="exhaust_fan",
            brand_model="Havells Ventilair",
            manufacturer_guidance_json={
                "recommended_interval_days": 30,
                "notes": "Dust blades monthly; check that the duct vents outdoors.",
            },
        )
        for device in (purifier, chimney, ac, exhaust_fan):
            db.add(device)
        db.flush()

        db.add(
            HomeScan(
                household_id=household.id,
                room_label="Bedroom",
                source="fallback",
                observations_json={
                    "observations": [
                        {
                            "label": "Likely room type",
                            "value": "bedroom",
                            "confidence": 0.92,
                        },
                        {
                            "label": "Window direction",
                            "value": "east",
                            "confidence": 0.84,
                        },
                        {
                            "label": "Air purifier",
                            "value": "visible",
                            "confidence": 0.88,
                        },
                    ],
                    "needs_confirmation": [],
                },
            )
        )
        db.add(
            PlantRecord(
                household_id=household.id,
                room_id=bedroom.id,
                name="Snake plant",
                species="Dracaena trifasciata",
                light_level="low",
                last_watered=date.today() - timedelta(days=6),
                next_review=date.today() + timedelta(days=1),
                notes="Tolerates low light; check soil before watering.",
            )
        )
        db.add(
            PlantRecord(
                household_id=household.id,
                room_id=living_room.id,
                name="Pothos",
                species="Epipremnum aureum",
                light_level="indirect",
                last_watered=date.today() - timedelta(days=3),
                next_review=date.today() + timedelta(days=4),
                notes="Bright indirect light; trim trailing vines.",
            )
        )
        db.flush()

        _add_aqi_snapshot(db, household, now)

        _add_task(
            db,
            household.id,
            "kitchen_chimney",
            "Kitchen chimney / exhaust hood",
            30,
            42,
            now,
            room_id=kitchen.id,
            device_id=chimney.id,
            notes="Deep clean is overdue; check grease build-up before heavy cooking.",
        )
        damp = _add_task(
            db,
            household.id,
            "damp_dusting",
            "Damp-cloth dusting",
            7,
            7,
            now,
            room_id=bedroom.id,
            notes="Dust bedroom and living room surfaces with a damp cloth.",
        )
        _add_task(
            db,
            household.id,
            "purifier_prefilter",
            "Air purifier pre-filter inspection",
            14,
            3,
            now,
            room_id=bedroom.id,
            device_id=purifier.id,
            notes="Inspect and vacuum the outer mesh if dusty.",
        )
        _add_task(
            db,
            household.id,
            "purifier_filter",
            "Air purifier main filter check",
            180,
            150,
            now,
            room_id=bedroom.id,
            device_id=purifier.id,
            notes="Check the filter indicator; replace per manufacturer guidance.",
        )
        _add_task(
            db,
            household.id,
            "curtains",
            "Wash curtains",
            60,
            75,
            now,
            room_id=living_room.id,
            notes="Overdue: wash living room and bedroom curtains.",
        )
        _add_task(
            db,
            household.id,
            "ac_filter",
            "Clean AC filters",
            30,
            10,
            now,
            room_id=living_room.id,
            device_id=ac.id,
            notes="Mesh filters due for a wash before the next heavy-use week.",
        )
        _add_task(
            db,
            household.id,
            "exhaust_fan",
            "Clean exhaust fan",
            30,
            18,
            now,
            room_id=kitchen.id,
            device_id=exhaust_fan.id,
            notes="Clear dust from blades and housing.",
        )
        db.add(
            MaintenanceHistory(
                task_id=damp.id,
                household_id=household.id,
                completed_at=now - timedelta(days=14),
                notes="Previous damp dusting round.",
            )
        )
        db.add(
            MaintenanceHistory(
                task_id=damp.id,
                household_id=household.id,
                completed_at=now - timedelta(days=21),
                notes="Previous damp dusting round.",
            )
        )
        db.commit()

        print("Demo data seeded (existing demo data reset).")
        print(
            "  Added: household, 4 members, 4 rooms, 4 devices, 1 room scan, "
            "2 plant records, 1 AQI snapshot, 7 maintenance tasks, 9 history entries"
        )
    finally:
        if existing_db is None:
            db.close()


if __name__ == "__main__":
    seed_demo_data()
