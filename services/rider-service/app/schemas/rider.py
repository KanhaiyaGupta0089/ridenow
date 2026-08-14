import uuid

from pydantic import BaseModel, ConfigDict


class CreateRiderRequest(BaseModel):
    user_id: uuid.UUID
    default_pickup_address: str | None = None


class RiderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    default_pickup_address: str | None
    rating: float
