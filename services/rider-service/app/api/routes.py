import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from ridenow_common.exceptions import NotFoundError, ConflictError

from app.core.database import get_db
from app.repository.rider_repository import get_rider_by_user_id, create_rider
from app.schemas.rider import CreateRiderRequest, RiderResponse

router = APIRouter()


@router.post("/riders", response_model=RiderResponse, status_code=status.HTTP_201_CREATED)
async def create_rider_profile(payload: CreateRiderRequest, db: AsyncSession = Depends(get_db)):
    if await get_rider_by_user_id(db, payload.user_id):
        raise ConflictError("Rider profile already exists", error_code="rider_exists")

    rider = await create_rider(db, payload.user_id, payload.default_pickup_address)
    return rider


@router.get("/riders/{user_id}", response_model=RiderResponse)
async def get_rider_profile(user_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    rider = await get_rider_by_user_id(db, user_id)
    if not rider:
        raise NotFoundError("Rider profile not found", error_code="rider_not_found")
    return rider
