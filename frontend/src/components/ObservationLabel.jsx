import { CircleHelp, CircleDot, CircleCheckBig } from "lucide-react";

const STYLES = {
  UNKNOWN: { Icon: CircleHelp, text: "Unknown", cls: "border border-dashed border-sa-ink bg-sa-white" },
  SUSPECTED: { Icon: CircleDot, text: "Suspected", cls: "border border-sa-muted-strong bg-sa-white" },
  ASSESSED: { Icon: CircleCheckBig, text: "Assessed", cls: "border border-sa-ink bg-sa-white font-semibold" },
};

export const ObservationLabel = ({ status, id }) => {
  const s = STYLES[status] || STYLES.UNKNOWN;
  const { Icon } = s;
  return (
    <span data-testid={id} data-status={status} className={`inline-flex items-center gap-1 rounded-sa-small px-2 py-0.5 text-sa-caption ${s.cls}`}>
      <Icon size={13} aria-hidden="true" />
      {s.text}
    </span>
  );
};

const PRIORITY = {
  P1: "bg-sa-ink text-sa-white border border-sa-ink",
  P2: "bg-sa-white border border-sa-ink",
  P3: "bg-sa-white border border-sa-muted-strong",
  UNKNOWN: "bg-sa-white border border-dashed border-sa-ink",
};

export const PriorityLabel = ({ priority, id }) => (
  <span data-testid={id} className={`inline-flex rounded-sa-small px-2 py-0.5 text-sa-caption font-semibold ${PRIORITY[priority] || PRIORITY.UNKNOWN}`}>
    {priority === "UNKNOWN" ? "Priority unknown" : priority}
  </span>
);
