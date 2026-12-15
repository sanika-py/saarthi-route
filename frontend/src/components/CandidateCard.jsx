import { EvidenceBadge } from "./EvidenceBadge";
import { capabilityLabel } from "../constants/saarthi";

export const CandidateCard = ({ candidate, required = [] }) => {
  const c = candidate;
  const r = c.route;
  return (
    <li className="rounded-sa-card border border-sa-line bg-sa-white p-4" data-testid={`candidate-card-${c.hospital_id}`}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="text-sa-body font-semibold">{c.name}</p>
          <p className="text-sa-caption text-sa-muted-strong">
            {c.hospital_id} · {c.locality} · location {c.data_source === "PUBLIC" ? "public locality point" : "synthetic"}
          </p>
        </div>
        <EvidenceBadge state={c.evidence.state} />
      </div>
      <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-2 text-sa-label sm:grid-cols-3">
        <div>
          <dt className="text-sa-caption text-sa-muted-strong">ETA (stored estimate)</dt>
          <dd className="font-semibold" data-testid={`candidate-eta-${c.hospital_id}`}>{r.eta_min_low}–{r.eta_min_high} min</dd>
        </div>
        <div>
          <dt className="text-sa-caption text-sa-muted-strong">Evidence age</dt>
          <dd data-testid={`candidate-evidence-age-${c.hospital_id}`}>{c.evidence.age_min == null ? "Not evaluated" : `${c.evidence.age_min} min`}</dd>
        </div>
        <div>
          <dt className="text-sa-caption text-sa-muted-strong">Portal</dt>
          <dd data-testid={`candidate-participation-${c.hospital_id}`}>{c.participating ? "Participating" : "Not on portal · phone only"}</dd>
        </div>
      </dl>
      <p className="mt-3 text-sa-caption text-sa-muted-strong">Declared capability (synthetic registry, not current availability)</p>
      <ul className="mt-1 flex flex-wrap gap-1" data-testid={`candidate-capabilities-${c.hospital_id}`}>
        {c.declared_capabilities.map((cap) => (
          <li key={cap} className={`rounded-sa-small border px-2 py-0.5 text-sa-caption ${required.includes(cap) ? "border-sa-ink font-semibold" : "border-sa-line"}`}>
            {capabilityLabel(cap)}
          </li>
        ))}
      </ul>
      {c.is_current_destination && <p className="mt-2 text-sa-caption font-semibold">Current authorised destination</p>}
    </li>
  );
};
