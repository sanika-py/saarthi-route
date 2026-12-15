import { Wifi, WifiOff, RefreshCw } from "lucide-react";
import { EvidenceBadge, EVIDENCE_STATES } from "./EvidenceBadge";
import { PriorityLabel } from "./ObservationLabel";
import { RESPONSE_LABEL, capabilityLabel, hhmm } from "../constants/saarthi";

// Read-only by design: this component renders no inputs, buttons or forms (the crew must not need to interact while moving).
const CONNECTIVITY = {
  online: { label: "Online", Icon: Wifi, cls: "bg-sa-white border border-sa-ink" },
  reconnecting: { label: "Reconnecting", Icon: RefreshCw, cls: "bg-sa-white border border-dashed border-sa-ink" },
  offline: { label: "Offline", Icon: WifiOff, cls: "bg-sa-ink text-sa-white border border-sa-ink" },
};

export const ConnectivityBadge = ({ status }) => {
  const c = CONNECTIVITY[status] || CONNECTIVITY.reconnecting;
  return (
    <span role="status" className={`inline-flex items-center gap-2 rounded-sa-small px-3 py-1.5 text-sa-body font-semibold ${c.cls}`} data-testid="connectivity-badge" data-status={status}>
      <c.Icon size={18} aria-hidden="true" />{c.label}
    </span>
  );
};

const Block = ({ tone = "bg-sa-white border border-sa-line", children, id }) => (
  <section className={`rounded-sa-card p-5 sm:p-6 ${tone}`} data-testid={id}>{children}</section>
);

const Reception = ({ reception, cachedAge }) => {
  if (!reception) return <p className="text-sa-section">No destination yet, so no reception information.</p>;
  const last = EVIDENCE_STATES[reception.state]?.label || "Unknown";
  return (
    <div className="flex flex-col gap-2">
      {cachedAge != null ? <EvidenceBadge state="CACHED" detail={`last known ${last} · age ${cachedAge} min`} /> : <EvidenceBadge state={reception.state} />}
      <p className="text-sa-section" data-testid="amb-reception-text">
        {reception.response_type ? RESPONSE_LABEL[reception.response_type] : "No response recorded"}
        {reception.state === "REVOKED" && " — revoked"}
        {reception.state === "EXPIRED" && " — validity window has passed"}
      </p>
      {reception.limitations?.length > 0 && <ul className="list-disc pl-6 text-sa-body">{reception.limitations.map((l) => <li key={l}>{l}</li>)}</ul>}
    </div>
  );
};

const Destination = ({ d, cachedAge }) => (
  <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
    <Block tone="bg-sa-lavender" id="amb-destination">
      <p className="text-sa-label font-medium">Approved destination</p>
      {d.destination ? (
        <p className="mt-2 text-sa-title-sm font-semibold" data-testid="amb-destination-name">{d.destination.name}</p>
      ) : (
        <p className="mt-2 text-sa-title-sm font-semibold" data-testid="amb-destination-none">None recorded. Proceed under the existing protocol.</p>
      )}
    </Block>
    <Block tone="bg-sa-mint" id="amb-route">
      <p className="text-sa-label font-medium">Route and ETA</p>
      {d.route ? <p className="mt-2 text-sa-metric font-semibold" data-testid="amb-eta">{d.route.eta_min_low}–{d.route.eta_min_high} min</p> : <p className="mt-2 text-sa-section">No destination, no route.</p>}
      <p className="mt-2 text-sa-label">Stored estimate: straight-line distance × 1.35 at an assumed 20 km/h. Not a road route, not live traffic.</p>
    </Block>
    <Block id="amb-reception">
      <p className="mb-2 text-sa-label font-medium">Reception information</p>
      <Reception reception={d.reception} cachedAge={cachedAge} />
      {d.restrictions?.map((r) => <p key={r.version} className="mt-2 rounded-sa-small bg-sa-peach p-2 text-sa-body">Service restriction reported: {r.scope}</p>)}
    </Block>
    <Block id="amb-updates">
      <p className="mb-2 text-sa-label font-medium">Dispatcher updates</p>
      {d.updates?.length ? (
        <ul className="flex flex-col gap-2 text-sa-section">{d.updates.map((u) => <li key={`${u.hospital_id}-${u.version}`}>{hhmm(u.received_at)} · {u.text} ({u.hospital_id})</li>)}</ul>
      ) : <p className="text-sa-section">No updates yet.</p>}
    </Block>
  </div>
);

export const AmbulanceView = ({ ambulanceId, data, connectivity, cachedAge }) => (
  <div className="flex flex-col gap-5" data-testid="ambulance-view">
    <div className="flex flex-wrap items-center justify-between gap-3">
      <h1 className="text-sa-title-sm font-semibold sm:text-sa-title" data-testid="page-title-ambulance">{ambulanceId}</h1>
      <div className="flex flex-wrap items-center gap-2">
        {cachedAge != null && <span data-testid="amb-cached-badge"><EvidenceBadge state="CACHED" detail={`age ${cachedAge} min`} /></span>}
        <ConnectivityBadge status={connectivity} />
      </div>
    </div>
    {cachedAge != null && <p className="text-sa-section font-medium" data-testid="amb-cached-notice">Showing last known information from {cachedAge} min ago. It may be out of date.</p>}
    {!data ? <p className="text-sa-section">Waiting for the first update.</p> : !data.incident ? (
      <Block id="amb-no-incident"><p className="text-sa-section font-semibold">No active incident assigned to {ambulanceId}.</p></Block>
    ) : (
      <>
        <div className="flex flex-wrap items-center gap-3 text-sa-section">
          <span className="font-semibold" data-testid="amb-incident-id">{data.incident.incident_id}</span>
          <PriorityLabel priority={data.incident.priority} id="amb-priority" />
          <span>{data.incident.locality}</span>
        </div>
        <p className="text-sa-section">Capability needed: {data.incident.capability_requirements.length ? data.incident.capability_requirements.map(capabilityLabel).join(", ") : "not specified (condition unknown)"}</p>
        <Destination d={data} cachedAge={cachedAge} />
      </>
    )}
  </div>
);
