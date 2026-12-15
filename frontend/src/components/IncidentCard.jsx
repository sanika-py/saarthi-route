import { PriorityLabel } from "./ObservationLabel";

export const IncidentCard = ({ incident, selected, onSelect }) => {
  const id = incident.incident_id;
  return (
    <button
      type="button"
      onClick={() => onSelect(id)}
      aria-pressed={selected}
      data-testid={`incident-card-${id}`}
      className={`w-full rounded-sa-card border p-4 text-left transition-colors duration-150 ${
        selected ? "border-sa-ink bg-sa-lavender" : "border-sa-line bg-sa-white hover:border-sa-ink"
      }`}
    >
      <div className="flex items-center justify-between gap-2">
        <span className="text-sa-body font-semibold" data-testid={`incident-card-id-${id}`}>{id}</span>
        <PriorityLabel priority={incident.priority} id={`incident-card-priority-${id}`} />
      </div>
      <p className="mt-1 line-clamp-2 text-sa-label">{incident.scenario}</p>
      <div className="mt-3 flex items-center gap-2" aria-label={`Information completeness ${incident.completeness_pct} percent`}>
        <span className="h-1.5 flex-1 rounded-sa-pill bg-sa-line">
          <span className="block h-1.5 rounded-sa-pill bg-sa-ink" style={{ width: `${incident.completeness_pct}%` }} />
        </span>
        <span className="text-sa-caption text-sa-muted-strong" data-testid={`incident-card-completeness-${id}`}>
          Info {incident.completeness_pct}%
        </span>
      </div>
      <p className="mt-2 text-sa-caption text-sa-muted-strong">
        {incident.location.locality} · {incident.ambulance_id} ·{" "}
        {incident.current_destination_id ? `Destination ${incident.current_destination_id}` : "No authorised destination"}
      </p>
    </button>
  );
};
