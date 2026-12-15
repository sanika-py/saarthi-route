import { useMemo, useRef, useState } from "react";
import { MapContainer, TileLayer, CircleMarker, Tooltip, useMap } from "react-leaflet";
import { useEffect } from "react";
import { ErrorState } from "./StateViews";

const FitBounds = ({ points }) => {
  const map = useMap();
  useEffect(() => {
    if (points.length) map.fitBounds(points, { padding: [32, 32], maxZoom: 13 });
  }, [map, points]);
  return null;
};

const CoordinateList = ({ incident, candidates }) => (
  <ul className="mt-3 flex flex-col gap-1 text-sa-caption" data-testid="map-coordinate-fallback">
    <li>{incident.incident_id}: {incident.location.lat.toFixed(4)}, {incident.location.lng.toFixed(4)} ({incident.location.locality})</li>
    {candidates.map((c) => (
      <li key={c.hospital_id}>{c.hospital_id} {c.name}: {c.lat.toFixed(4)}, {c.lng.toFixed(4)}</li>
    ))}
  </ul>
);

export const MapView = ({ incident, candidates }) => {
  const [tileError, setTileError] = useState(false);
  const tiles = useRef({ ok: 0, failed: 0 });
  const onTileError = () => {
    tiles.current.failed += 1;
    if (tiles.current.ok === 0 && tiles.current.failed >= 6) setTileError(true);
  };
  const points = useMemo(
    () => [[incident.location.lat, incident.location.lng], ...candidates.map((c) => [c.lat, c.lng])],
    [incident, candidates],
  );
  if (tileError) {
    return (
      <div data-testid="map-error">
        <ErrorState title="Map tiles could not load" message="Showing coordinates instead. Nothing else is affected." />
        <CoordinateList incident={incident} candidates={candidates} />
      </div>
    );
  }
  return (
    <div className="overflow-hidden rounded-sa-card border border-sa-line" data-testid="map-view">
      <MapContainer center={points[0]} zoom={12} scrollWheelZoom={false} className="h-[340px] w-full" aria-label="Map of incident and candidate hospitals">
        <TileLayer
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          eventHandlers={{ tileerror: onTileError, tileload: () => { tiles.current.ok += 1; } }}
        />
        <FitBounds points={points} />
        <CircleMarker center={points[0]} radius={9} pathOptions={{ color: "#080808", fillColor: "#080808", fillOpacity: 1 }}>
          <Tooltip>{incident.incident_id} · incident location ({incident.location.locality})</Tooltip>
        </CircleMarker>
        {candidates.map((c) => (
          <CircleMarker key={c.hospital_id} center={[c.lat, c.lng]} radius={7}
            pathOptions={{ color: "#080808", weight: 2, fillColor: c.is_current_destination ? "#E7CCF3" : "#FFFFFF", fillOpacity: 1, dashArray: c.participating ? null : "3 3" }}>
            <Tooltip>{c.hospital_id} {c.name} · {c.route.eta_min_low}–{c.route.eta_min_high} min (stored estimate){c.participating ? "" : " · not on portal"}</Tooltip>
          </CircleMarker>
        ))}
      </MapContainer>
      <p className="border-t border-sa-line bg-sa-white px-3 py-2 text-sa-caption text-sa-muted-strong">
        Black dot: incident. White circles: permitted hospitals (dashed = not on portal). Lavender: current destination.
      </p>
    </div>
  );
};
