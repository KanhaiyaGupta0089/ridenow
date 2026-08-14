import math

EARTH_RADIUS_KM = 6371.0
BASE_FARE = 40.0
PER_KM_RATE = 12.0


def haversine_distance_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Straight-line distance — same formula payment-service uses for the
    real post-trip fare. This is only an ESTIMATE shown to the driver/rider
    before the trip starts; payment-service still computes the actual
    charge independently after completion (source of truth for billing).
    """
    lat1_rad, lng1_rad, lat2_rad, lng2_rad = map(math.radians, [lat1, lng1, lat2, lng2])

    delta_lat = lat2_rad - lat1_rad
    delta_lng = lng2_rad - lng1_rad

    a = math.sin(delta_lat / 2) ** 2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lng / 2) ** 2
    c = 2 * math.asin(math.sqrt(a))

    return EARTH_RADIUS_KM * c


def estimate_fare(pickup_lat: float, pickup_lng: float, drop_lat: float, drop_lng: float) -> tuple[float, float]:
    """Returns (estimated_fare, distance_km)."""
    distance_km = haversine_distance_km(pickup_lat, pickup_lng, drop_lat, drop_lng)
    fare = round(BASE_FARE + (distance_km * PER_KM_RATE), 2)
    return fare, round(distance_km, 2)
