import uuid
from datetime import date, datetime, timezone
from typing import Any, Dict

from sqlalchemy import Date, DateTime, ForeignKey, JSON, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class DailyPlan(Base):
    __tablename__ = "daily_plans"
    __table_args__ = (
        UniqueConstraint(
            "household_id", "plan_date", name="uq_daily_plan_household_date"
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    household_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("households.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    plan_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    context_snapshot_json: Mapped[Dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
    )
    plan_json: Mapped[Dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
    )
    provider: Mapped[str] = mapped_column(String(16), default="fallback", nullable=False)
    notice: Mapped[str | None] = mapped_column(String(300), nullable=True)
    stale_notice: Mapped[str | None] = mapped_column(String(300), nullable=True)
    context_version: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    trigger_reason: Mapped[str] = mapped_column(
        String(64), default="manual_generate", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utcnow,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utcnow,
        onupdate=_utcnow,
        nullable=False,
    )
