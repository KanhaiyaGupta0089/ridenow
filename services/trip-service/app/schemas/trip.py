import uuid

from pydantic import BaseModel, ConfigDict


class CreateTripRequest(BaseModel):
    rider_id: uuid.UUID
    pickup_lat: float
    pickup_lng: float
    drop_lat: float
    drop_lng: float


class TripResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    rider_id: uuid.UUID
    driver_id: uuid.UUID | None
    pickup_lat: float
    pickup_lng: float
    drop_lat: float
    drop_lng: float
    estimated_fare: float
    estimated_distance_km: float
    status: str
    payment_status: str
    otp: str | None = None
    # otp is always returned by trip-service itself — it has no concept of
    # "who's asking". Scoping it to the rider only happens one layer up, in
    # api-gateway, which knows the authenticated caller's identity.


class StartTripRequest(BaseModel):
    otp: str
