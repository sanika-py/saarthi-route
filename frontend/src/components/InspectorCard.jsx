import { EvidenceBadge } from "./EvidenceBadge";
import { hhmm } from "../constants/saarthi";

const DIMENSIONS = [
  ["capability", "Capability"],
  ["reception", "Reception"],
  ["temporal", "Temporal validity"],
  ["integrity", "Integrity"],
];
const SOURCE = { PORTAL: "Hospital portal", PHONE_RECORDED: "Phone call recorded by a dispatcher" };

const Fact = ({ label, children, id }) => (
  <div>
    <dt className="text-sa-caption text-sa-muted-strong">{label}</dt>
    <dd className="text-sa-label" data-testid={id}>{children}</dd>
  </div>
);

const DimensionRow = ({ name, label, d, hid }) => (
  <li className="grid grid-cols-1 gap-2 py-3 sm:grid-cols-[150px_220px_minmax(0,1fr)]" data-testid={`dim-${name}-${hid}`} data-state={d.state}>
    <span className="text-sa-label font-semibold">{label}</span>
    <span><EvidenceBadge state={d.state} /></span>
    <span className="text-sa-label">
      {d.explanation} <span className="text-sa-caption text-sa-muted-strong">· rule {d.rule_id}</span>
    </span>
  </li>
);

const coverage = (e) => (e.arrival_window_covered == null ? "Not applicable" : e.arrival_window_covered ? "Covered" : "Not covered (treated as Reported for decisions)");

export const InspectorCard = ({ e, focused }) => {
  const hid = e.hospital_id;
  const w = e.arrival_window;
  return (
    <li className={`rounded-sa-card border bg-sa-white p-5 ${focused ? "border-sa-ink" : "border-sa-line"}`} data-testid={`inspector-card-${hid}`} id={`inspector-${hid}`}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-sa-section font-semibold">{e.name}</p>
          <p className="text-sa-caption text-sa-muted-strong">{hid} · {e.locality} · {e.participating ? "on portal" : "not on portal · phone only"}</p>
        </div>
        <div className="flex flex-col items-end gap-1">
          <span data-testid={`inspector-overall-${hid}`} data-state={e.display_state} data-decision={e.decision_state}>
            <EvidenceBadge state={e.display_state} detail={e.arrival_window_covered === false && e.display_state === "ACKNOWLEDGED" ? "arrival window not covered" : undefined} />
          </span>
          <span className="text-sa-caption text-sa-muted-strong">Used for decisions as: {e.decision_state}</span>
        </div>
      </div>
      <p className="mt-3 rounded-sa-small bg-sa-backdrop p-3 text-sa-body" data-testid={`inspector-explanation-${hid}`}>
        {e.explanation} <span className="text-sa-caption text-sa-muted-strong">· rule {e.rule_id} · from {e.basis}</span>
      </p>
      <dl className="mt-4 grid grid-cols-2 gap-x-4 gap-y-3 md:grid-cols-4">
        <Fact label="Source" id={`inspector-source-${hid}`}>{SOURCE[e.source] || "None"}{e.version ? ` · v${e.version}` : ""}</Fact>
        <Fact label="Verification time" id={`inspector-verified-${hid}`}>{e.verified_at ? `${hhmm(e.verified_at)} · ${e.age_min} min ago` : "—"}</Fact>
        <Fact label="Incident scope" id={`inspector-scope-${hid}`}>{e.incident_scope || "No incident-specific record"}</Fact>
        <Fact label="Arrival window" id={`inspector-coverage-${hid}`}>{w ? `${hhmm(w.earliest_at)}–${hhmm(w.latest_at)} · ` : ""}{coverage(e)}</Fact>
        <Fact label="Expiry" id={`inspector-expiry-${hid}`}>{e.valid_until ? `${e.expired ? "Expired at" : "Valid until"} ${hhmm(e.valid_until)}` : "—"}</Fact>
        <Fact label="Revocation" id={`inspector-revoked-${hid}`}>{e.revoked ? `Revoked at v${e.revoked.at_version}${e.revoked.reason ? ` · ${e.revoked.reason}` : ""}` : "None"}</Fact>
        <Fact label="Limitations" id={`inspector-limitations-${hid}`}>{e.limitations.length ? e.limitations.join("; ") : "None recorded"}</Fact>
        <Fact label="Conflicts" id={`inspector-conflicts-${hid}`}>{e.conflicts.length ? e.conflicts.join(" ") : "None"}</Fact>
      </dl>
      <ul className="mt-4 divide-y divide-sa-line border-t border-sa-line" aria-label="Evidence dimensions">
        {DIMENSIONS.map(([k, label]) => <DimensionRow key={k} name={k} label={label} d={e.dimensions[k]} hid={hid} />)}
      </ul>
    </li>
  );
};
