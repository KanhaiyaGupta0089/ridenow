import redis.asyncio as redis

from app.core.config import settings

redis_client = redis.from_url(settings.redis_url, decode_responses=True)

DRIVER_LOCATIONS_KEY = "driver_locations"  # geo-index of AVAILABLE drivers, used for matching search
ON_TRIP_LOCATIONS_KEY = "on_trip_driver_locations"  # geo-index of drivers currently ON A TRIP, used for live tracking
