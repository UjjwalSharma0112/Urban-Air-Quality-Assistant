import os
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./data/test_airvana.db"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-pytest-only-123456"
os.environ["GOOGLE_CLIENT_ID"] = "test-google-client-id.apps.googleusercontent.com"

from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.maintenance_service import (  # noqa: E402
    compute_task_status,
    run_due_checks,
)


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def test_compute_task_status_boundaries():
    now = datetime(2026, 11, 27, 10, 0, tzinfo=timezone.utc)
    assert compute_task_status(datetime(2026, 11, 26, 10, 0, tzinfo=timezone.utc), now) == "overdue"
    assert compute_task_status(datetime(2026, 11, 27, 23, 0, tzinfo=timezone.utc), now) == "due"
    assert compute_task_status(datetime(2026, 11, 28, 8, 0, tzinfo=timezone.utc), now) == "upcoming"


def test_maintenance_custom_interval_completion_history_and_idempotent_polling():
    with TestClient(app) as client:
        signup = client.post(
            "/api/auth/signup",
            json={"email": "maint@example.com", "password": "StrongPassword123"},
        )
        headers = {"Authorization": f"Bearer {signup.json()['access_token']}"}

        client.put(
            "/api/onboarding/profile",
            headers=headers,
            json={
                "location": "Delhi, India",
                "latitude": 28.61,
                "longitude": 77.20,
            },
        )

        old_completed = (datetime.now(timezone.utc) - timedelta(days=50)).isoformat()
        created = client.post(
            "/api/maintenance",
            headers=headers,
            json={
                "task_type": "kitchen_chimney",
                "interval_days": 45,
                "last_completed_at": old_completed,
                "notes": "Follow manufacturer manual",
            },
        )
        assert created.status_code == 201
        task = created.json()
        assert task["interval_days"] == 45
        assert task["status"] == "overdue"

        # Verify polling check idempotency
        db = SessionLocal()
        try:
            first_pass = run_due_checks(db)
            second_pass = run_due_checks(db)
            assert first_pass == 0
            assert second_pass == 0
        finally:
            db.close()

        # Complete task -> becomes upcoming and writes history row
        completed = client.post(
            f"/api/maintenance/{task['id']}/complete",
            headers=headers,
            json={"notes": "Cleaned baffle filters"},
        )
        assert completed.status_code == 200
        assert completed.json()["status"] == "upcoming"
        assert completed.json()["interval_days"] == 45

        history = client.get("/api/maintenance/history", headers=headers)
        assert history.status_code == 200
        items = history.json()
        assert len(items) == 1
        assert items[0]["task_id"] == task["id"]
        assert items[0]["notes"] == "Cleaned baffle filters"
