"""Stored-route fallback: straight-line distance x road factor at an assumed urban speed.
Synthetic demonstration assumptions, not a road route and not live traffic."""
from math import asin, cos, radians, sin, sqrt

ROAD_FACTOR = 1.35
ASSUMED_SPEED_KMH = 20.0
RANGE_LOW, RANGE_HIGH = 0.8, 1.25
METHOD = "STORED_STRAIGHT_LINE_ESTIMATE"
LABEL = "Stored estimate: straight-line distance x 1.35 at an assumed 20 km/h. Not a road route, not live traffic."


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    dlat, dlng = radians(lat2 - lat1), radians(lng2 - lng1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlng / 2) ** 2
    return 2 * 6371.0 * asin(sqrt(a))


def estimate(lat1: float, lng1: float, lat2: float, lng2: float) -> dict:
    km = haversine_km(lat1, lng1, lat2, lng2) * ROAD_FACTOR
    minutes = km / ASSUMED_SPEED_KMH * 60
    return {
        "distance_km": round(km, 1),
        "eta_min_low": max(1, round(minutes * RANGE_LOW)),
        "eta_min_high": max(1, round(minutes * RANGE_HIGH)),
        "method": METHOD,
        "label": LABEL,
    }
