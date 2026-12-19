"""Stored-route fallback: straight-line distance x road factor at an assumed urban speed,
plus synthetic disruption delay multiplier labelled 'simulated disruption'.
Synthetic demonstration assumptions, not a road route and not live traffic."""
from math import asin, cos, radians, sin, sqrt

from routing.adapter import RoutingAdapter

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


def _precomputed_polyline(lat1: float, lng1: float, lat2: float, lng2: float, steps: int = 4) -> list[list[float]]:
    """Deterministic multi-point polyline between origin and destination (synthetic stored fallback)."""
    pts = []
    for i in range(steps + 1):
        t = i / steps
        pts.append([round(lat1 + (lat2 - lat1) * t, 6), round(lng1 + (lng2 - lng1) * t, 6)])
    return pts


def apply_disruptions(base_minutes: float, disruptions: list[dict] | None, hospital_id: str | None = None) -> tuple[float, bool, str | None]:
    """Apply synthetic delay multiplier / extra minutes from active disruptions targeting this route."""
    if not disruptions:
        return base_minutes, False, None
    multiplier = 1.0
    extra = 0.0
    reasons = []
    for d in disruptions:
        target = d.get("hospital_id")
        if target and hospital_id and target != hospital_id:
            continue
        m = float(d.get("delay_multiplier", 1.0))
        add = float(d.get("delay_minutes", 0.0))
        if m > 1.0 or add > 0.0:
            multiplier *= max(1.0, m)
            extra += max(0.0, add)
            reasons.append(d.get("reason") or "simulated disruption")
    if not reasons:
        return base_minutes, False, None
    adjusted = base_minutes * multiplier + extra
    return adjusted, True, f"simulated disruption ({'; '.join(reasons)})"


class StoredAdapter(RoutingAdapter):
    def route(
        self,
        origin: dict,
        destination: dict,
        disruptions: list[dict] | None = None,
    ) -> dict:
        lat1, lng1 = float(origin["lat"]), float(origin["lng"])
        lat2, lng2 = float(destination["lat"]), float(destination["lng"])
        km = haversine_km(lat1, lng1, lat2, lng2) * ROAD_FACTOR
        base_min = km / ASSUMED_SPEED_KMH * 60
        adj_min, disrupted, disruption_label = apply_disruptions(
            base_min, disruptions, destination.get("hospital_id")
        )
        eta_min = max(1, round(adj_min))
        eta_low = max(1, round(adj_min * RANGE_LOW))
        eta_high = max(eta_low, round(adj_min * RANGE_HIGH))
        source_label = "Route source: stored estimate"
        if disrupted:
            source_label = f"{source_label} · {disruption_label}"
        return {
            "polyline": _precomputed_polyline(lat1, lng1, lat2, lng2),
            "eta_min": eta_min,
            "eta_min_low": eta_low,
            "eta_min_high": eta_high,
            "base_eta_min": max(1, round(base_min)),
            "distance_km": round(km, 1),
            "source": "STORED",
            "source_label": source_label,
            "method": METHOD,
            "label": LABEL,
            "disruption_applied": disrupted,
            "disruption_label": disruption_label,
        }
