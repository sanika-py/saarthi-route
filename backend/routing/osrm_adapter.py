"""OSRM routing adapter with strict timeout and graceful failure (Step 09).
Never hammers public OSRM; raises RoutingError so route_with_fallback drops to StoredAdapter."""
import requests

from routing.adapter import RoutingAdapter, RoutingError
from routing.stored_adapter import RANGE_HIGH, RANGE_LOW, apply_disruptions

OSRM_TIMEOUT_SEC = 3.0


class OsrmAdapter(RoutingAdapter):
    def __init__(self, base_url: str, timeout: float = OSRM_TIMEOUT_SEC):
        self.base_url = (base_url or "").rstrip("/")
        self.timeout = timeout

    def route(
        self,
        origin: dict,
        destination: dict,
        disruptions: list[dict] | None = None,
    ) -> dict:
        if not self.base_url:
            raise RoutingError("OSRM_URL is not configured")
        lat1, lng1 = float(origin["lat"]), float(origin["lng"])
        lat2, lng2 = float(destination["lat"]), float(destination["lng"])
        url = (
            f"{self.base_url}/route/v1/driving/"
            f"{lng1},{lat1};{lng2},{lat2}?overview=simplified&geometries=geojson"
        )
        try:
            resp = requests.get(url, timeout=self.timeout, headers={"User-Agent": "saarthi-demo/1.0"})
            resp.raise_for_status()
            payload = resp.json()
        except Exception as exc:
            raise RoutingError(f"OSRM request failed: {exc}") from exc

        routes = payload.get("routes") or []
        if payload.get("code") != "Ok" or not routes:
            raise RoutingError("OSRM returned no route")

        r0 = routes[0]
        base_min = float(r0["duration"]) / 60.0
        km = float(r0["distance"]) / 1000.0
        coords = (r0.get("geometry") or {}).get("coordinates") or []
        polyline = [[round(c[1], 6), round(c[0], 6)] for c in coords] or [[lat1, lng1], [lat2, lng2]]

        adj_min, disrupted, disruption_label = apply_disruptions(
            base_min, disruptions, destination.get("hospital_id")
        )
        eta_min = max(1, round(adj_min))
        source_label = "Route source: OSRM"
        if disrupted:
            source_label = f"{source_label} · {disruption_label}"
        return {
            "polyline": polyline,
            "eta_min": eta_min,
            "eta_min_low": max(1, round(adj_min * RANGE_LOW)),
            "eta_min_high": max(eta_min, round(adj_min * RANGE_HIGH)),
            "base_eta_min": max(1, round(base_min)),
            "distance_km": round(km, 1),
            "source": "OSRM",
            "source_label": source_label,
            "method": "OSRM_ROUTE",
            "label": source_label,
            "disruption_applied": disrupted,
            "disruption_label": disruption_label,
        }
