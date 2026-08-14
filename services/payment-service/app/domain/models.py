import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Float, DateTime
from sqlalchemy.dialects.postgresql import UUID

from ridenow_common.outbox import OutboxEventMixin

from app.core.database import Base


class Payment(Base):
    __tablename__ = "payments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    trip_id = Column(UUID(as_uuid=True), unique=True, index=True, nullable=False)
    rider_id = Column(UUID(as_uuid=True), index=True, nullable=False)
    driver_id = Column(UUID(as_uuid=True), index=True, nullable=False)
    amount = Column(Float, nullable=False)
    status = Column(String, default="completed", nullable=False)  # "completed" | "failed"
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class OutboxEvent(Base, OutboxEventMixin):
    __tablename__ = "outbox_events"
