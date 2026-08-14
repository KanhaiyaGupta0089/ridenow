import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Float, Integer, DateTime
from sqlalchemy.dialects.postgresql import UUID

from ridenow_common.outbox import OutboxEventMixin

from app.core.database import Base


class TimeStampMixin:
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


class Trip(Base, TimeStampMixin):
    __tablename__ = "trips"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rider_id = Column(UUID(as_uuid=True), index=True, nullable=False)
    driver_id = Column(UUID(as_uuid=True), index=True, nullable=True)

    pickup_lat = Column(Float, nullable=False)
    pickup_lng = Column(Float, nullable=False)
    drop_lat = Column(Float, nullable=False)
    drop_lng = Column(Float, nullable=False)

    estimated_fare = Column(Float, nullable=False)
    estimated_distance_km = Column(Float, nullable=False)

    otp = Column(String, nullable=True)
    status = Column(String, default="requested", nullable=False)
    match_attempt_number = Column(Integer, default=1, nullable=False)
    payment_status = Column(String, default="pending", nullable=False)
    # requested -> offered (driver notified, awaiting response) -> accepted (driver said yes)
    # -> in_progress (OTP confirmed) -> completed
    # offered -> requested again on driver rejection (matching-service retries)
    # requested -> no_driver_found (matching found nobody) / cancelled
    # payment_status: pending -> paid / payment_failed (trip.status stays "completed" either way —
    # the ride itself already happened and can't be undone by a payment outcome)


class OutboxEvent(Base, OutboxEventMixin):
    __tablename__ = "outbox_events"
