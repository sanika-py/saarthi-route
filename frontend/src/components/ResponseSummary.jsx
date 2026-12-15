import { EvidenceBadge } from "./EvidenceBadge";
import { RESPONSE_LABEL, hhmm } from "../constants/saarthi";

const SOURCE = { PORTAL: "via portal", PHONE_RECORDED: "recorded by dispatcher from a phone call" };

export const ResponseSummary = ({ response, id }) => {
  if (!response) {
    return (
      <div className="flex flex-wrap items-center gap-2" data-testid={id}>
        <EvidenceBadge state="UNKNOWN" />
        <span className="text-sa-caption text-sa-muted-strong">No response recorded</span>
      </div>
    );
  }
  const r = response;
  const label = r.status === "REVOKED" ? `${RESPONSE_LABEL[r.response_type]} — revoked at v${r.revoked_at_version}` : RESPONSE_LABEL[r.response_type];
  return (
    <div className="flex flex-col gap-1" data-testid={id} data-state={r.state}>
      <div className="flex flex-wrap items-center gap-2">
        <EvidenceBadge state={r.state} detail={r.state === "ACKNOWLEDGED" && r.limitations?.length ? "with limitations" : undefined} />
        <span className="text-sa-label">{label}</span>
      </div>
      <p className="text-sa-caption text-sa-muted-strong">
        v{r.version} · {SOURCE[r.evidence_source] || r.evidence_source} · confirmed {hhmm(r.confirmed_at)}
        {r.status === "ACTIVE" && r.response_type !== "UNABLE_TO_CONFIRM" && <> · valid until {hhmm(r.valid_until)}</>}
      </p>
      {r.limitations?.length > 0 && (
        <ul className="list-disc pl-5 text-sa-label" data-testid={`${id}-limitations`}>
          {r.limitations.map((l) => <li key={l}>{l}</li>)}
        </ul>
      )}
    </div>
  );
};
