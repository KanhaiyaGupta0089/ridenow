import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Float
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import DateTime

from app.core.database import Base


class TimeStampMixin:
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


class Driver(Base, TimeStampMixin):
    __tablename__ = "drivers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), unique=True, index=True, nullable=False)
    vehicle_number = Column(String, nullable=True)
    rating = Column(Float, default=5.0, nullable=False)
    status = Column(String, default="offline", nullable=False)  # offline | available | on_trip
