import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Float, Integer, DateTime, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID

from ridenow_common.outbox import OutboxEventMixin

from app.core.database import Base


class MatchAttempt(Base):
    __tablename__ = "match_attempts"
    __table_args__ = (UniqueConstraint("trip_id", "attempt_number", name="uq_trip_attempt"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    trip_id = Column(UUID(as_uuid=True), index=True, nullable=False)
    attempt_number = Column(Integer, nullable=False)
    driver_id = Column(UUID(as_uuid=True), nullable=True)
    outcome = Column(String, nullable=False)  # "matched" | "no_driver_found"
    pickup_lat = Column(Float, nullable=False)
    pickup_lng = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class OutboxEvent(Base, OutboxEventMixin):
    __tablename__ = "outbox_events"
