import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict


class CreateDriverRequest(BaseModel):
    user_id: uuid.UUID
    vehicle_number: str | None = None


class UpdateStatusRequest(BaseModel):
    status: Literal["offline", "available", "on_trip"]


class UpdateLocationRequest(BaseModel):
    lat: float
    lng: float


class NearbyDriver(BaseModel):
    user_id: uuid.UUID
    distance_km: float


class DriverLocation(BaseModel):
    lat: float
    lng: float


class DriverResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    vehicle_number: str | None
    rating: float
    status: str
