import uuid

import httpx

from app.core.config import settings


async def find_nearest_available_driver(
    pickup_lat: float, pickup_lng: float, exclude_driver_id: uuid.UUID | None = None
) -> uuid.UUID | None:
    """Call driver-service's geo-search endpoint; return the closest driver's user_id, or None.

    exclude_driver_id skips a driver who already rejected this trip, so a
    rejection doesn't just re-offer the exact same driver again.
    """
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{settings.driver_service_url}/drivers/nearby",
            params={"lat": pickup_lat, "lng": pickup_lng, "radius_km": settings.search_radius_km},
        )
        response.raise_for_status()
        candidates = response.json()

    for candidate in candidates:
        candidate_id = uuid.UUID(candidate["user_id"])
        if candidate_id != exclude_driver_id:
            return candidate_id

    return None
