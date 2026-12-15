import { useState } from "react";
import { Route as RouteIcon, Timer, PhoneCall } from "lucide-react";
import { PageHeader } from "./ScreenPending";
import { EvidenceBadge, EVIDENCE_STATE_ORDER } from "../components/EvidenceBadge";
import { PrimaryButton } from "../components/PrimaryButton";
import { SectionHeader } from "../components/SectionHeader";
import { MetricCard } from "../components/MetricCard";
import { LoadingState, EmptyState, ErrorState } from "../components/StateViews";

const SWATCHES = [
  ["--color-ink", "#080808", "Text, primary button, Escalate / Abstain"],
  ["--color-white", "#FFFFFF", "Main surfaces"],
  ["--color-muted", "#777777", "Secondary text 18px+ only"],
  ["--color-muted-strong", "#5F5F5F", "Small secondary text (derived)"],
  ["--color-line", "#EAEAEA", "Dividers"],
  ["--color-peach", "#F1D9BB", "Expired, warnings, delayed"],
  ["--color-mint", "#BCECD2", "Route/ETA and simulation only"],
  ["--color-lavender", "#E7CCF3", "Current authorised destination"],
  ["--color-sky", "#CAE7F2", "Reported, supporting callouts"],
  ["--color-brand-backdrop", "#F7E9FC", "Login and empty-state backdrop"],
];

const BADGE_MEANING = {
  REVOKED: "Hospital withdrew its acknowledgement. Dispatcher is notified.",
  CONFLICTING: "Relevant evidence contradicts. Escalate for verification.",
  EXPIRED: "Validity window has elapsed. No longer current.",
  ACKNOWLEDGED: "Hospital responded to this incident. Limits shown.",
  REPORTED: "Availability reported by a source. Not incident-confirmed.",
  CACHED: "Connectivity unavailable. Last known evidence with its age.",
  UNKNOWN: "No current reception evidence.",
};

const BADGE_DETAIL = { ACKNOWLEDGED: "1 limitation", CACHED: "age 6 min" };

const Card = ({ children, id }) => (
  <section className="rounded-sa-card border border-sa-line bg-sa-white p-5 sm:p-6" data-testid={id}>
    {children}
  </section>
);

const Swatches = () => (
  <Card id="design-colours">
    <SectionHeader title="Colour tokens" />
    <ul className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-5">
      {SWATCHES.map(([name, hex, use]) => (
        <li key={name} className="flex items-center gap-3 xl:flex-col xl:items-start" data-testid={`swatch-${name.slice(8)}`}>
          <span className="h-12 w-12 shrink-0 rounded-sa-small border border-sa-line xl:h-14 xl:w-full" style={{ background: `var(${name})` }} />
          <span className="min-w-0">
            <span className="block text-sa-label font-medium">{name}</span>
            <span className="block text-sa-caption text-sa-muted-strong">{hex} · {use}</span>
          </span>
        </li>
      ))}
    </ul>
  </Card>
);

const TYPE = [
  ["Screen title (max 26px)", "text-sa-title font-semibold", "Operations console"],
  ["Section heading 17px", "text-sa-section font-semibold", "Verification queue"],
  ["Metric value 26px", "text-sa-metric font-semibold", "14–18 min"],
  ["Body 15px", "text-sa-body", "Missing information may affect the destination decision."],
  ["Label 13px", "text-sa-label font-medium", "Evidence age"],
  ["Caption 12px", "text-sa-caption text-sa-muted-strong", "Road-network estimate, not live traffic"],
];

const Typography = () => (
  <Card id="design-typography">
    <SectionHeader title="Typography — Lexend" />
    <ul className="flex flex-col divide-y divide-sa-line">
      {TYPE.map(([name, cls, sample]) => (
        <li key={name} className="flex flex-col gap-1 py-3 sm:flex-row sm:items-baseline sm:gap-6">
          <span className="w-48 shrink-0 text-sa-caption text-sa-muted-strong">{name}</span>
          <span className={cls}>{sample}</span>
        </li>
      ))}
    </ul>
  </Card>
);

const Shapes = () => (
  <Card id="design-shapes">
    <SectionHeader title="Radius and spacing" />
    <div className="flex flex-wrap gap-4">
      {[["small 12", "rounded-sa-small"], ["card 20", "rounded-sa-card"], ["large 28", "rounded-sa-large"], ["pill 999", "rounded-sa-pill"]].map(([n, c]) => (
        <div key={n} className={`flex h-16 w-28 items-center justify-center border border-sa-ink text-sa-caption ${c}`}>{n}</div>
      ))}
    </div>
    <div className="mt-5 flex items-end gap-3" aria-label="Spacing scale 4 to 48 pixels">
      {[4, 8, 12, 16, 20, 24, 32, 48].map((s) => (
        <div key={s} className="flex flex-col items-center gap-1">
          <span className="bg-sa-ink" style={{ width: s, height: s }} />
          <span className="text-sa-caption text-sa-muted-strong">{s}</span>
        </div>
      ))}
    </div>
  </Card>
);

const Badges = () => {
  const [grey, setGrey] = useState(false);
  return (
    <Card id="design-evidence-badges">
      <SectionHeader title="Evidence labels (display precedence order)" />
      <label className="mb-4 inline-flex min-h-[var(--touch-target)] cursor-pointer items-center gap-2 text-sa-label">
        <input type="checkbox" checked={grey} onChange={(e) => setGrey(e.target.checked)} className="h-4 w-4 accent-[var(--color-ink)]" data-testid="greyscale-toggle" />
        Preview in greyscale
      </label>
      <ul className="grid grid-cols-1 gap-3 md:grid-cols-2" style={grey ? { filter: "grayscale(1)" } : undefined} data-testid="badge-gallery">
        {EVIDENCE_STATE_ORDER.map((s) => (
          <li key={s} className="flex flex-col items-start gap-2 rounded-sa-small border border-sa-line p-4">
            <EvidenceBadge state={s} detail={BADGE_DETAIL[s]} />
            <span className="text-sa-caption text-sa-muted-strong"><strong className="font-medium text-sa-ink">{s}</strong> — {BADGE_MEANING[s]}</span>
          </li>
        ))}
      </ul>
    </Card>
  );
};

const Buttons = () => (
  <Card id="design-buttons">
    <SectionHeader title="Primary button" />
    <div className="flex flex-wrap gap-3">
      <PrimaryButton data-testid="sample-button-default">Send verification request</PrimaryButton>
      <PrimaryButton loading data-testid="sample-button-loading">Sending</PrimaryButton>
      <PrimaryButton disabled data-testid="sample-button-disabled">Unavailable</PrimaryButton>
    </div>
  </Card>
);

const Metrics = () => (
  <Card id="design-metrics">
    <SectionHeader title="Metric cards (sample synthetic values)" viewAllTo="/design" id="metrics" />
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
      <MetricCard id="eta" icon={RouteIcon} label="Route ETA" value="14–18" unit="min" tone="mint" sparkline={[16, 15, 15, 17, 18, 16, 15]} sparklineSummary="Sample: ETA range stayed between 15 and 18 min." />
      <MetricCard id="evidence-age" icon={Timer} label="Evidence age" value="6" unit="min" />
      <MetricCard id="verification-count" icon={PhoneCall} label="Verification requests" value="2" unit="non-mandatory" />
    </div>
  </Card>
);

const States = () => (
  <Card id="design-states">
    <SectionHeader title="State views" />
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
      <LoadingState label="Loading evidence" id="sample-loading" />
      <EmptyState title="No active incidents" message="Incidents appear here once a dispatcher creates one." id="sample-empty" />
      <ErrorState title="Evidence could not be loaded" message="The last known evidence is not shown as current." id="sample-error" action={<PrimaryButton>Retry</PrimaryButton>} />
    </div>
  </Card>
);

export default function DesignGallery() {
  return (
    <div className="flex flex-col gap-6" data-testid="screen-design">
      <PageHeader id="design" title="Design system" subtitle="Temporary review route (dev). All values shown are synthetic samples." />
      <Badges />
      <Swatches />
      <Typography />
      <Buttons />
      <Metrics />
      <States />
      <Shapes />
    </div>
  );
}
