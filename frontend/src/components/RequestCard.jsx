import { ObservationLabel } from "./ObservationLabel";
import { ResponseSummary } from "./ResponseSummary";
import { RequestActions } from "./RequestActions";
import { OBSERVATION_KEYS, REQUEST_STATUS, capabilityLabel, hhmm } from "../constants/saarthi";

const ArrivalWindow = ({ w }) => {
  if (!w) return <span>Not provided</span>;
  if (typeof w === "string") return <span>{w}</span>;
  return (
    <span>
      {w.eta_min_low}–{w.eta_min_high} min · between {hhmm(w.earliest_at)} and {hhmm(w.latest_at)}
      <span className="block text-sa-caption font-normal text-sa-muted-strong">Stored estimate, not live traffic</span>
    </span>
  );
};

export const RequestCard = ({ request }) => {
  const r = request;
  const id = r.incident_id;
  return (
    <li className="flex flex-col gap-4 rounded-sa-card border border-sa-line bg-sa-white p-4 sm:p-5 sa-enter" data-testid={`request-card-${id}`}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <p className="text-sa-section font-semibold">Incoming · {id}</p>
          <p className="text-sa-caption text-sa-muted-strong" data-testid={`request-status-${id}`}>
            {REQUEST_STATUS[r.status] || r.status}{r.status === "SENT" && r.response_due_at && <> · please respond by {hhmm(r.response_due_at)}</>}
          </p>
        </div>
        {r.mandatory && <span className="rounded-sa-small bg-sa-ink px-2 py-0.5 text-sa-caption font-semibold text-sa-white">Mandatory pre-alert</span>}
      </div>
      <dl className="grid grid-cols-1 gap-3 text-sa-label sm:grid-cols-2">
        <div>
          <dt className="text-sa-caption text-sa-muted-strong">Expected arrival</dt>
          <dd className="font-semibold" data-testid={`request-arrival-${id}`}><ArrivalWindow w={r.arrival_window} /></dd>
        </div>
        <div>
          <dt className="text-sa-caption text-sa-muted-strong">Capability needed</dt>
          <dd data-testid={`request-capabilities-${id}`}>{r.capability_requirements.length ? r.capability_requirements.map(capabilityLabel).join(", ") : "Not specified · condition unknown"}</dd>
        </div>
      </dl>
      <div>
        <p className="mb-1 text-sa-caption text-sa-muted-strong">Observation status (values are not shared)</p>
        <ul className="flex flex-wrap gap-2">
          {OBSERVATION_KEYS.map(([k, label]) => (
            <li key={k} className="flex items-center gap-1 text-sa-caption">{label}<ObservationLabel status={r.observation_statuses[k]} id={`request-obs-${id}-${k}`} /></li>
          ))}
        </ul>
      </div>
      <div className="rounded-sa-small bg-sa-backdrop p-3">
        <p className="mb-2 text-sa-caption font-medium text-sa-muted-strong">Your latest response</p>
        <ResponseSummary response={r.latest_response} id={`request-response-${id}`} />
      </div>
      <RequestActions request={r} />
    </li>
  );
};
