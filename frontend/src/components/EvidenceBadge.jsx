import { CircleHelp, Info, CircleCheck, Clock, ArrowLeftRight, Slash, Box } from "lucide-react";

// Addendum 10.3: text + glyph + fill + border; colour is never the only signal. Mint is never used here.
export const EVIDENCE_STATES = {
  UNKNOWN: { label: "Unknown", Icon: CircleHelp, cls: "bg-sa-white text-sa-ink border border-dashed border-sa-ink" },
  REPORTED: { label: "Reported (unverified)", Icon: Info, cls: "bg-sa-sky text-sa-ink border border-sa-muted-strong" },
  ACKNOWLEDGED: { label: "Acknowledged", Icon: CircleCheck, cls: "bg-sa-lavender text-sa-ink border border-sa-ink" },
  EXPIRED: { label: "Expired", Icon: Clock, cls: "bg-sa-peach text-sa-ink border border-transparent" },
  CONFLICTING: { label: "Conflicting", Icon: ArrowLeftRight, cls: "bg-sa-peach text-sa-ink border-2 border-sa-ink" },
  REVOKED: { label: "Revoked", Icon: Slash, cls: "bg-sa-ink text-sa-white border border-sa-ink" },
  CACHED: { label: "Cached", Icon: Box, cls: "bg-sa-white text-sa-ink border border-dotted border-sa-ink" },
};

export const EVIDENCE_STATE_ORDER = ["REVOKED", "CONFLICTING", "EXPIRED", "ACKNOWLEDGED", "REPORTED", "CACHED", "UNKNOWN"];

// detail: limitations summary for ACKNOWLEDGED, age for CACHED (always shown, "age unknown" if absent).
export const EvidenceBadge = ({ state, detail }) => {
  const config = EVIDENCE_STATES[state] || EVIDENCE_STATES.UNKNOWN;
  const resolved = EVIDENCE_STATES[state] ? state : "UNKNOWN";
  const suffix = resolved === "CACHED" ? detail || "age unknown" : detail;
  const { Icon } = config;
  return (
    <span
      data-testid={`evidence-badge-${resolved.toLowerCase()}`}
      data-state={resolved}
      className={`inline-flex min-h-[28px] items-center gap-1.5 rounded-sa-small px-2.5 py-1 text-sa-label font-medium ${config.cls}`}
    >
      <Icon size={15} strokeWidth={2} aria-hidden="true" />
      <span>
        {config.label}
        {suffix && <span className="font-normal"> · {suffix}</span>}
      </span>
    </span>
  );
};
