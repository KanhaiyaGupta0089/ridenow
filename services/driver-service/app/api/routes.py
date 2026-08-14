import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from ridenow_common.exceptions import NotFoundError, ConflictError

from app.core.database import get_db
from app.core.redis_client import redis_client, DRIVER_LOCATIONS_KEY, ON_TRIP_LOCATIONS_KEY
from app.repository.driver_repository import get_driver_by_user_id, create_driver, update_driver_status
from app.schemas.driver import (
    CreateDriverRequest,
    UpdateStatusRequest,
    UpdateLocationRequest,
    NearbyDriver,
    DriverLocation,
    DriverResponse,
)

router = APIRouter()


@router.post("/drivers", response_model=DriverResponse, status_code=status.HTTP_201_CREATED)
async def create_driver_profile(payload: CreateDriverRequest, db: AsyncSession = Depends(get_db)):
    if await get_driver_by_user_id(db, payload.user_id):
        raise ConflictError("Driver profile already exists", error_code="driver_exists")

    driver = await create_driver(db, payload.user_id, payload.vehicle_number)
    return driver


@router.get("/drivers/nearby", response_model=list[NearbyDriver])
async def find_nearby_drivers(lat: float, lng: float, radius_km: float = 5.0):
    results = await redis_client.geosearch(
        DRIVER_LOCATIONS_KEY,
        longitude=lng,
        latitude=lat,
        radius=radius_km,
        unit="km",
        withdist=True,
        sort="ASC",
    )
    return [NearbyDriver(user_id=uuid.UUID(user_id), distance_km=float(dist)) for user_id, dist in results]


@router.get("/drivers/{user_id}", response_model=DriverResponse)
async def get_driver_profile(user_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    driver = await get_driver_by_user_id(db, user_id)
    if not driver:
        raise NotFoundError("Driver profile not found", error_code="driver_not_found")
    return driver


@router.get("/drivers/{user_id}/location", response_model=DriverLocation)
async def get_driver_location(user_id: uuid.UUID):
    """Current live position of an on-trip driver — used for live trip tracking."""
    position = await redis_client.geopos(ON_TRIP_LOCATIONS_KEY, str(user_id))
    if not position or position[0] is None:
        raise NotFoundError("No live location for this driver", error_code="location_not_found")

    lng, lat = position[0]
    return DriverLocation(lat=float(lat), lng=float(lng))


@router.patch("/drivers/{user_id}/status", response_model=DriverResponse)
async def set_driver_status(
    user_id: uuid.UUID, payload: UpdateStatusRequest, db: AsyncSession = Depends(get_db)
):
    driver = await get_driver_by_user_id(db, user_id)
    if not driver:
        raise NotFoundError("Driver profile not found", error_code="driver_not_found")

    driver = await update_driver_status(db, driver, payload.status)

    # Keep the two geo-indexes mutually exclusive: a driver is either
    # searchable-as-available OR tracked-as-on-trip, never both, never
    # left stale in the wrong one after a status change.
    if payload.status != "available":
        await redis_client.zrem(DRIVER_LOCATIONS_KEY, str(user_id))
    if payload.status != "on_trip":
        await redis_client.zrem(ON_TRIP_LOCATIONS_KEY, str(user_id))

    return driver


@router.patch("/drivers/{user_id}/location")
async def update_driver_location(user_id: uuid.UUID, payload: UpdateLocationRequest, db: AsyncSession = Depends(get_db)):
    driver = await get_driver_by_user_id(db, user_id)
    if not driver:
        raise NotFoundError("Driver profile not found", error_code="driver_not_found")

    if driver.status == "available":
        await redis_client.geoadd(DRIVER_LOCATIONS_KEY, [payload.lng, payload.lat, str(user_id)])
    elif driver.status == "on_trip":
        await redis_client.geoadd(ON_TRIP_LOCATIONS_KEY, [payload.lng, payload.lat, str(user_id)])

    return {"status": "ok"}
