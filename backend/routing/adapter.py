"""RoutingAdapter interface and fallback factory (Step 09).
ROUTING_MODE selects OSRM or STORED (default STORED). Any OSRM failure falls back automatically
to StoredAdapter with a visible 'Route source: stored estimate' label."""
import os
from abc import ABC, abstractmethod


class RoutingError(Exception):
    """Raised when an upstream routing provider (e.g. OSRM) fails or times out."""


class RoutingAdapter(ABC):
    @abstractmethod
    def route(
        self,
        origin: dict,
        destination: dict,
        disruptions: list[dict] | None = None,
    ) -> dict:
        """Return {polyline, eta_min, eta_min_low, eta_min_high, distance_km, source, source_label, ...}."""


def route_with_fallback(
    origin: dict,
    destination: dict,
    disruptions: list[dict] | None = None,
    *,
    mode: str | None = None,
    osrm_url: str | None = None,
) -> dict:
    from routing.osrm_adapter import OsrmAdapter
    from routing.stored_adapter import StoredAdapter

    chosen = (mode or os.environ.get("ROUTING_MODE") or "STORED").strip().upper()
    stored = StoredAdapter()
    if chosen == "OSRM":
        url = osrm_url if osrm_url is not None else os.environ.get("OSRM_URL", "")
        try:
            return OsrmAdapter(url).route(origin, destination, disruptions)
        except RoutingError:
            res = stored.route(origin, destination, disruptions)
            res["source"] = "STORED_FALLBACK"
            res["source_label"] = "Route source: stored estimate (OSRM fallback)"
            return res
    return stored.route(origin, destination, disruptions)
