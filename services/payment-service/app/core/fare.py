import math

from app.core.config import settings

EARTH_RADIUS_KM = 6371.0


def haversine_distance_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Straight-line ("as the crow flies") distance between two points on Earth.

    Not real road distance — a deliberate simplification. Real systems use
    a routing API (e.g. Google Maps Directions) for actual driving distance.
    """
    lat1_rad, lng1_rad, lat2_rad, lng2_rad = map(math.radians, [lat1, lng1, lat2, lng2])

    delta_lat = lat2_rad - lat1_rad
    delta_lng = lng2_rad - lng1_rad

    a = math.sin(delta_lat / 2) ** 2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lng / 2) ** 2
    c = 2 * math.asin(math.sqrt(a))

    return EARTH_RADIUS_KM * c


def calculate_fare(pickup_lat: float, pickup_lng: float, drop_lat: float, drop_lng: float) -> float:
    distance_km = haversine_distance_km(pickup_lat, pickup_lng, drop_lat, drop_lng)
    fare = settings.base_fare + (distance_km * settings.per_km_rate)
    return round(fare, 2)
