import random
import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from ridenow_common.exceptions import NotFoundError, ConflictError

from app.core.database import get_db
from app.repository.trip_repository import (
    get_trip_by_id,
    list_trips,
    get_active_trip_for_driver,
    create_trip,
    update_trip_status,
    accept_trip,
    reject_trip,
)
from app.schemas.trip import CreateTripRequest, TripResponse, StartTripRequest

router = APIRouter()


def generate_otp() -> str:
    return f"{random.randint(0, 9999):04d}"


@router.post("/trips", response_model=TripResponse, status_code=status.HTTP_201_CREATED)
async def request_trip(payload: CreateTripRequest, db: AsyncSession = Depends(get_db)):
    trip = await create_trip(
        db,
        rider_id=payload.rider_id,
        pickup_lat=payload.pickup_lat,
        pickup_lng=payload.pickup_lng,
        drop_lat=payload.drop_lat,
        drop_lng=payload.drop_lng,
        otp=generate_otp(),
    )
    return trip


@router.get("/trips", response_model=list[TripResponse])
async def get_trips(
    rider_id: uuid.UUID | None = None,
    driver_id: uuid.UUID | None = None,
    db: AsyncSession = Depends(get_db),
):
    return await list_trips(db, rider_id=rider_id, driver_id=driver_id)


@router.get("/trips/active-for-driver/{driver_id}", response_model=TripResponse)
async def get_active_trip(driver_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    trip = await get_active_trip_for_driver(db, driver_id)
    if not trip:
        raise NotFoundError("No active trip for this driver", error_code="no_active_trip")
    return trip


@router.get("/trips/{trip_id}", response_model=TripResponse)
async def get_trip(trip_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    trip = await get_trip_by_id(db, trip_id)
    if not trip:
        raise NotFoundError("Trip not found", error_code="trip_not_found")
    return trip


@router.post("/trips/{trip_id}/accept", response_model=TripResponse)
async def driver_accept_trip(trip_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    trip = await get_trip_by_id(db, trip_id)
    if not trip:
        raise NotFoundError("Trip not found", error_code="trip_not_found")
    if trip.status != "offered":
        raise ConflictError("Trip is not awaiting a driver response", error_code="invalid_trip_state")

    return await accept_trip(db, trip)


@router.post("/trips/{trip_id}/reject", response_model=TripResponse)
async def driver_reject_trip(trip_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    trip = await get_trip_by_id(db, trip_id)
    if not trip:
        raise NotFoundError("Trip not found", error_code="trip_not_found")
    if trip.status != "offered":
        raise ConflictError("Trip is not awaiting a driver response", error_code="invalid_trip_state")

    return await reject_trip(db, trip)


@router.post("/trips/{trip_id}/start", response_model=TripResponse)
async def start_trip(trip_id: uuid.UUID, payload: StartTripRequest, db: AsyncSession = Depends(get_db)):
    trip = await get_trip_by_id(db, trip_id)
    if not trip:
        raise NotFoundError("Trip not found", error_code="trip_not_found")
    if trip.status != "accepted":
        raise ConflictError("Trip is not ready to start", error_code="invalid_trip_state")
    if trip.otp != payload.otp:
        raise ConflictError("Incorrect OTP", error_code="invalid_otp")

    return await update_trip_status(db, trip, "in_progress")


@router.post("/trips/{trip_id}/complete", response_model=TripResponse)
async def complete_trip(trip_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    trip = await get_trip_by_id(db, trip_id)
    if not trip:
        raise NotFoundError("Trip not found", error_code="trip_not_found")
    if trip.status != "in_progress":
        raise ConflictError("Trip is not in progress", error_code="invalid_trip_state")

    return await update_trip_status(db, trip, "completed")
