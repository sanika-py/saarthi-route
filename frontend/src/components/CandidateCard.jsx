import { Link } from "react-router-dom";
import { EvidenceBadge } from "./EvidenceBadge";
import { SecondaryButton } from "./PrimaryButton";
import { capabilityLabel, RESPONSE_LABEL } from "../constants/saarthi";

const LatestResponse = ({ c }) => {
  const r = c.latest_response;
  return (
    <p className="mt-3 text-sa-caption" data-testid={`candidate-response-${c.hospital_id}`} data-state={r?.state || "NONE"}>
      <span className="text-sa-muted-strong">Latest hospital response: </span>
      {r ? (
        <span className="font-semibold">
          {RESPONSE_LABEL[r.response_type]} · v{r.version} · {r.evidence_source === "PHONE_RECORDED" ? "phone" : "portal"}
          {r.status === "REVOKED" && ` · REVOKED at v${r.revoked_at_version}`}
          {r.status === "ACTIVE" && r.state === "EXPIRED" && " · EXPIRED"}
        </span>
      ) : "none recorded"}
    </p>
  );
};

export const CandidateCard = ({ candidate, required = [], onRequest, requesting, incidentId }) => {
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
        <EvidenceBadge state={c.evidence.state} detail={c.evidence.state === "ACKNOWLEDGED" && c.evidence.arrival_window_covered === false ? "arrival window not covered" : undefined} />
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
      {c.evidence.explanation && (
        <p className="mt-3 text-sa-caption" data-testid={`candidate-evidence-explanation-${c.hospital_id}`}>
          {c.evidence.explanation} <span className="text-sa-muted-strong">· rule {c.evidence.rule_id}</span>{" "}
          {incidentId && <Link to={`/inspector/${incidentId}?hospital=${c.hospital_id}`} className="font-medium underline underline-offset-4" data-testid={`why-label-${c.hospital_id}`}>Why this label?</Link>}
        </p>
      )}
      {c.latest_response !== undefined && <LatestResponse c={c} />}
      {c.is_current_destination && <p className="mt-2 text-sa-caption font-semibold">Current authorised destination</p>}
      {onRequest && c.participating && (
        <SecondaryButton className="mt-3" disabled={requesting || c.open_request} onClick={() => onRequest(c.hospital_id)} data-testid={`send-request-${c.hospital_id}`}>
          {c.open_request ? "Request open · awaiting response" : "Send reception request"}
        </SecondaryButton>
      )}
    </li>
  );
};
